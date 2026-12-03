"""Browser regression: play first; local placeholder; verified asynchronous cover swap.

This preview injects tiny local image assets as data URLs because the Chromium test
container blocks HTTP; the shipped integration uses HA's static URL path instead.
"""
import asyncio
import base64
import json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/'custom_components/media_player_cloud/frontend'
PREVIEW=ROOT/'tests/fixtures/preview.html'


def data_image(name):
    return 'data:image/webp;base64,'+base64.b64encode((STATIC/'covers'/f'{name}.webp').read_bytes()).decode('ascii')


async def main():
    names=['vinyl-gold','piano-teal','sunset-lofi','cosmic-headphones','aurora-wave','midnight-melody']
    defaults=[data_image(x) for x in names]
    real=data_image('piano-teal')
    old_real=data_image('midnight-melody')
    script=(STATIC/'aura-player-card.js').read_text()
    start=script.index('const AURA_DEFAULT_COVERS = Object.freeze(')
    end=script.index('\nfunction auraDefaultCover',start)
    script=script[:start]+'const AURA_DEFAULT_COVERS = Object.freeze('+json.dumps(defaults)+');'+script[end:]
    html=PREVIEW.read_text().replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>','<script>'+script+'</script>')
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=await browser.new_page(viewport={'width':1250,'height':950})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        await page.set_content(html,wait_until='domcontentloaded')
        card=page.locator('#player')
        await page.wait_for_function("()=>document.getElementById('player')?.tracks?.length>0")
        # Keep the real image in Image() preloader pending even though its URL is local data.
        await page.evaluate('''({real,oldReal})=>{
          window._delayedCoverURLs=[real,oldReal];
          const NativeImage=window.Image;
          window.Image=class extends NativeImage{
            set src(url){if(window._delayedCoverURLs.includes(url))setTimeout(()=>{super.src=url;},950);else super.src=url;}
            get src(){return super.src;}
          };
          tracks[0].cover_url=real;
          tracks[2].cover_url=oldReal;
        }''',{'real':real,'oldReal':old_real})
        # Clicking play must produce fallback first, without waiting on slow cover.
        await card.evaluate('el=>el._playTrack(el.tracks[0])')
        await page.wait_for_timeout(115)
        early=await card.evaluate('''el=>({playing:el.isPlaying,src:el.$('art').getAttribute('src'),kind:el.$('art').dataset.kind,
          bg:el.$('artworkBackdrop').style.backgroundImage,loaded:el.$('art').naturalWidth>0})''')
        assert early['playing'] and early['kind']=='default' and early['src'].startswith('data:image/webp;'),{k:v[:120] if isinstance(v,str) else v for k,v in early.items()}
        assert early['loaded'] and 'data:image/webp' in early['bg']
        await page.wait_for_function("()=>document.getElementById('player').$('art').dataset.kind==='verified'",timeout=4500)
        done=await card.evaluate('''el=>({kind:el.$('art').dataset.kind,src:el.$('art').getAttribute('src'),
          bg:el.$('artworkBackdrop').style.backgroundImage})''')
        assert done['kind']=='verified' and done['src']==real and real[:35] in done['bg']
        # Missing cover on next song must use a new local default with blurred background.
        await card.evaluate('el=>el._playTrack(el.tracks[1])')
        await page.wait_for_timeout(135)
        fallback=await card.evaluate('''el=>({kind:el.$('art').dataset.kind,src:el.$('art').getAttribute('src'),
          bg:el.$('artworkBackdrop').style.backgroundImage,playing:el.isPlaying,
          hole:!!el.shadowRoot.querySelector('.vinyl .spindle'),filter:getComputedStyle(el.$('art')).filter,
          backdropFilter:getComputedStyle(el.$('artworkBackdrop')).filter})''')
        assert fallback['playing'] and fallback['kind']=='default' and fallback['src'] in defaults
        assert 'data:image/webp' in fallback['bg'] and fallback['hole']
        assert fallback['filter']=='none' and 'blur(' in fallback['backdropFilter']
        # Rapid switch: pending image belonging to last song may not appear on this one.
        await card.evaluate('el=>el._playTrack(el.tracks[2])')
        await page.wait_for_timeout(55)
        await card.evaluate('el=>el._playTrack(el.tracks[3])')
        await page.wait_for_timeout(1160)
        stale=await card.evaluate('''el=>({track:el.current.id,kind:el.$('art').dataset.kind,src:el.$('art').getAttribute('src')})''')
        assert stale['track'].endswith('file-3') and stale['kind']=='default' and stale['src'] in defaults
        # Corrupted external artwork must not replace the bundled placeholder.
        await page.evaluate("()=>{tracks[4].cover_url='data:image/png;base64,bm90X2FuX2ltYWdl';}")
        await card.evaluate('el=>el._playTrack(el.tracks[4])')
        await page.wait_for_timeout(240)
        bad=await card.evaluate("""el=>({kind:el.$('art').dataset.kind,src:el.$('art').getAttribute('src'),
          bg:el.$('artworkBackdrop').style.backgroundImage})""")
        assert bad['kind']=='default' and bad['src'] in defaults and 'data:image/webp' in bad['bg']
        for width in (280,370,500,760,1200):
            await page.evaluate('''w=>{let m=document.querySelector('main');m.style.width=w+'px';m.style.maxWidth='none';m.style.padding='0';}''',width)
            await page.wait_for_timeout(90)
            value=await card.evaluate('''el=>{const z=el.shadowRoot.querySelector('.artwork-zone').getBoundingClientRect();const c=el.getBoundingClientRect();
              return {zoneRight:z.right,cardRight:c.right,kind:el.$('art').dataset.kind};}''')
            assert value['zoneRight']<=value['cardRight']+2 and value['kind']=='default',value
        await page.evaluate('''()=>{document.querySelector('main').style.width='960px';}''')
        await page.wait_for_timeout(150)
        await card.screenshot(path=str(ROOT/'docs/assets/default-cover-player.png'),animations='disabled')
        assert not errors,errors
        print('PASS: playback before slow artwork, local default, verified swap, stale ignored, sharp vinyl, blurred backdrop, 5 widths')
        await browser.close()

if __name__=='__main__':asyncio.run(main())
