"""Resize the actual card, not the browser viewport; regression for AURA v0.7.0."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path('/mnt/data/media_player_cloud')
WIDTHS=[280,310,345,370,425,500,540,640,760,920,960,1080,1200]
THEMES=['gold','sapphire','aurora','amethyst','rose','pearl']

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=await browser.new_page(viewport={'width':1500,'height':1060},device_scale_factor=1)
        errors=[]; page.on('pageerror',lambda exc:errors.append(str(exc)))
        html=(ROOT/'preview.html').read_text()
        js=(ROOT/'custom_components/media_player_cloud/frontend/aura-player-card.js').read_text()
        html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>','<script>'+js+'</script>')
        await page.set_content(html,wait_until='load')
        await page.wait_for_timeout(220)
        card=page.locator('#player')
        await page.evaluate("""()=>window.__originalAudio=document.getElementById('player').shadowRoot.getElementById('audio')""")
        # Use a large window (desktop) while forcing a small Lovelace column.
        for width in WIDTHS:
            await page.evaluate('(w)=>{const m=document.querySelector("main");m.style.width=w+"px";m.style.maxWidth="none";m.style.margin="0";m.style.padding="0";}',width)
            await page.wait_for_timeout(100)
            state=await card.evaluate('''(el)=>{
                const q=x=>el.shadowRoot.querySelector(x),box=x=>{const r=q(x).getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}},
                selectors=['.aura','.grid','.stage','.cover-stage','.vinyl','.songinfo','.visual','.progress','.transport','.soundbar','.sidebar','.tabs','.bar','#tracklist','.songrow','.songactions','.bottomline'];
                return {layout:q('.aura').dataset.layout,hostW:el.getBoundingClientRect().width,rects:Object.fromEntries(selectors.map(s=>[s,box(s)])),scrollWidth:q('.aura').scrollWidth,clientWidth:q('.aura').clientWidth,
                    overlap: (()=>{const a=box('.stage'),b=box('.sidebar');return Math.max(0,Math.min(a.right,b.right)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.y,b.y))})(),
                    childOverflow:[...q('.grid').children].filter(e=>e.getBoundingClientRect().right>q('.aura').getBoundingClientRect().right+2).length,
                    trackScroll:q('#tracklist').scrollHeight>q('#tracklist').clientHeight};
              }''')
            expected='micro' if width<350 else 'compact' if width<510 else 'stacked' if width<950 else 'wide'
            assert state['layout']==expected,(width,'wrong layout',state['layout'])
            assert state['overlap']<1,(width,'stage/sidebar overlap',state)
            assert state['childOverflow']==0,(width,'grid overflow',state)
            assert state['rects']['.cover-stage']['right']<=state['rects']['.stage']['right']+1,(width,'cover escapes stage',state)
            assert state['rects']['.transport']['right']<=state['rects']['.stage']['right']+1,(width,'transport escapes stage',state)
            assert state['rects']['.bar']['right']<=state['rects']['.sidebar']['right']+1,(width,'search bar escapes sidebar',state)
            assert state['trackScroll'],(width,'no internal scroll',state)
            assert await card.evaluate('el=>el.shadowRoot.getElementById("audio")===window.__originalAudio'),(width,'audio DOM reconstructed on resize')
            if width in [280,370,500,760,1200]:
                await card.screenshot(path=str(ROOT/f'preview-responsive-{width}.png'),animations='disabled')
            print('WIDTH',width,'layout',state['layout'],'host',round(state['hostW']),'scroll',state['trackScroll'])
        # The specific photo shows around a 500px card in a wider screen.
        for popup_width in [280,500]:
          await page.evaluate('(w)=>{document.querySelector("main").style.width=w+"px";}',popup_width)
          await page.wait_for_timeout(100)
          for type_ in ['theme','output']:
            if type_=='theme': await card.evaluate('el=>el.shadowRoot.querySelector("[data-action=toggle-themes]").click()')
            else: await card.evaluate('el=>el.shadowRoot.querySelector("[data-action=toggle-outputs]").click()')
            d=await card.evaluate('''(el,type)=>{const r=el.shadowRoot.querySelector(type==='theme'?'.theme-menu':'.output-menu').getBoundingClientRect(),a=el.shadowRoot.querySelector('.aura').getBoundingClientRect();return {l:r.left,r:r.right,t:r.top,a:a.left,b:a.right}}''',type_)
            assert d['l']>=d['a']-2 and d['r']<=d['b']+2,('popup overflow',type_,d)
            if type_=='theme':await card.evaluate('el=>el.shadowRoot.querySelector("[data-action=toggle-themes]").click()')
            else:await card.evaluate('el=>el.shadowRoot.querySelector("[data-action=toggle-outputs]").click()')
        # Switch theme while resizing without rerendering or losing track listing.
        orig=await card.evaluate('el=>el.shadowRoot.querySelectorAll(".songrow").length')
        for theme in THEMES:
            await card.evaluate('(el,t)=>el._setTheme(t)',theme)
            await page.evaluate('(w)=>document.querySelector("main").style.width=w+"px"',280 if theme in ('gold','aurora','pearl') else 1080)
            await page.wait_for_timeout(80)
            assert await card.evaluate('el=>el.shadowRoot.querySelectorAll(".songrow").length')==orig
            assert await card.evaluate('el=>el.shadowRoot.querySelector(".aura").dataset.theme')==theme
        assert not errors,errors
        print('PASS: container resize, no overlapping panels, popup containment, scroll, 6 themes, no errors')
        await browser.close()

if __name__=='__main__': asyncio.run(main())
