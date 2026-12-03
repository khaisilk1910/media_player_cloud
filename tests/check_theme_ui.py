"""Chromium smoke tests: palette switching, preference persistence and card editor."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path('/mnt/data/media_player_cloud')
HTML='https://aura-player.local.test/preview.html'
THEMES=['gold','sapphire','aurora','amethyst','rose','pearl']

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=await browser.new_page(viewport={'width':1440,'height':1060},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        await page.evaluate("""() => {window.__stored=new Map();Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>window.__stored.get(k)??null,setItem:(k,v)=>window.__stored.set(k,String(v)),removeItem:k=>window.__stored.delete(k)}});}""")
        html=(ROOT/'preview.html').read_text()
        js=(ROOT/'custom_components/media_player_cloud/frontend/aura-player-card.js').read_text()
        html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>', '<script>'+js+'</script>')
        await page.set_content(html,wait_until='load')
        await page.wait_for_timeout(180)
        card=page.locator('aura-player-card#player')
        assert await card.count()==1
        assert (await card.evaluate('(el)=>el.shadowRoot.querySelectorAll("[data-theme-option]").length'))==6
        initial=await card.evaluate('(el)=>({theme:el.shadowRoot.getElementById("card").dataset.theme,trackCount:el.shadowRoot.querySelectorAll(".songrow").length,cardH:el.shadowRoot.querySelector(".sidebar").clientHeight})')
        assert initial['theme']=='gold',initial
        assert initial['trackCount']==16,initial
        assert 700<=initial["cardH"]<=711,initial
        # More than one card, as in multi-dashboard/multi-card HA use.
        await page.evaluate('''()=>{const one=document.getElementById("player");const two=document.createElement("aura-player-card");two.id="second";document.querySelector("main").appendChild(two);two.setConfig({type:"custom:aura-player-card",show_visualizer:true});two.hass=one.hass;}''')
        await page.wait_for_timeout(120)
        for tid in THEMES:
            await card.evaluate('''(el)=>el.shadowRoot.querySelector('[data-action="toggle-themes"]').click()''')
            await card.evaluate('''(el,id)=>el.shadowRoot.querySelector(`[data-theme-option="${id}"]`).click()''',tid)
            await page.wait_for_timeout(350)
            await card.evaluate('(el)=>el.shadowRoot.getElementById("toast").textContent=""')
            applied=await card.evaluate('''(el)=>{const a=el.shadowRoot.getElementById("card"),style=getComputedStyle(a);return {theme:a.dataset.theme,bg:style.backgroundColor,text:style.color,vars:style.getPropertyValue('--au-gold'),menuHidden:el.shadowRoot.getElementById('thememenu').hidden}}''')
            assert applied['theme']==tid,(tid,applied)
            assert applied['menuHidden'],(tid,applied)
            assert applied['vars'].strip(),(tid,applied)
            assert applied['text'] != 'rgb(246, 242, 233)' or tid=='gold',('text should follow theme',tid,applied)
            assert (await page.locator('aura-player-card#second').evaluate('(el)=>el.shadowRoot.getElementById("card").dataset.theme'))==tid,'Other card same-browser not synced'
            screenshot=ROOT/f'preview-theme-{tid}.png'
            await card.screenshot(path=str(screenshot))
            print('THEME',tid,applied['bg'],applied['text'],'FILE',screenshot.name)
        # Simulate a dashboard card being unmounted and remounted: persist from localStorage.
        await page.evaluate('''()=>{const old=document.getElementById('player'),h=old.hass;old.remove();const n=document.createElement('aura-player-card');n.id='player';document.querySelector('main').prepend(n);n.setConfig({type:'custom:aura-player-card',show_visualizer:true});n.hass=h;}''')
        await page.wait_for_timeout(70)
        persisted=await page.locator('#player').evaluate('(el)=>el.shadowRoot.getElementById("card").dataset.theme')
        assert persisted=='pearl',('persistence',persisted)
        print('PERSISTED',persisted)
        # Editor selection works and overrides user per-card choice when config default changes.
        editor=await page.evaluate('''()=>{const e=document.createElement('aura-player-card-editor');document.body.append(e);e.setConfig({type:'custom:aura-player-card',theme:'gold'});return e.shadowRoot.querySelectorAll('select option').length;}''')
        assert editor==6,editor
        await page.evaluate('''()=>{const el=document.querySelector('aura-player-card-editor');const s=el.shadowRoot.querySelector('select[name=theme]');s.value='sapphire';s.dispatchEvent(new Event('change',{bubbles:true}));}''')
        cfg=await page.evaluate('''()=>document.querySelector('aura-player-card-editor')._config.theme''')
        assert cfg=='sapphire',cfg
        await page.evaluate('''()=>document.getElementById('player').setConfig({type:'custom:aura-player-card',show_visualizer:true,theme:'sapphire'})''')
        theme=await page.locator('#player').evaluate('(el)=>el.shadowRoot.getElementById("card").dataset.theme')
        assert theme=='sapphire',('editor default',theme)
        # Check mobile popup geometry and scroll bounds.
        await page.set_viewport_size({'width':430,'height':960})
        await page.locator('#player').evaluate('(el)=>el.shadowRoot.querySelector("[data-action=toggle-themes]").click()')
        await page.wait_for_timeout(60)
        bounds=await page.locator('#player').evaluate('''(el)=>{const menu=el.shadowRoot.querySelector('.theme-menu'),a=el.shadowRoot.querySelector('.aura'),side=el.shadowRoot.querySelector('.sidebar');const r=menu.getBoundingClientRect(),ar=a.getBoundingClientRect();return {menuLeft:r.left,menuRight:r.right,viewportWidth:window.innerWidth,sidebarHeight:side.clientHeight,scrollHeight:side.scrollHeight,cardRight:ar.right, picker:el.shadowRoot.getElementById('themepicker').getBoundingClientRect().toJSON(),trigger:el.shadowRoot.getElementById('themetrigger').getBoundingClientRect().toJSON(),topright:el.shadowRoot.querySelector('.topright').getBoundingClientRect().toJSON()}}''')
        print('MENU_COORD',bounds)
        await page.locator('#player').screenshot(path=str(ROOT/'preview-theme-mobile.png'))
        assert bounds['menuLeft']>=-1 and bounds['menuRight']<=bounds['viewportWidth']+1,bounds
        assert 565<=bounds["sidebarHeight"]<=578,bounds
        await page.locator('#player').screenshot(path=str(ROOT/'preview-theme-mobile.png'))
        print('MOBILE',bounds)
        assert not errors,errors
        print('PASS: all themes, same-browser sync, persistence, editor, mobile, no page errors')
        await browser.close()

if __name__=='__main__':asyncio.run(main())
