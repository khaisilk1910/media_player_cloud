"""Smoke-test local/NAS source forms and scrolling with a Chromium browser."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox','--disable-dev-shm-usage'])
        page = await browser.new_page(viewport={'width': 1330, 'height': 960}, device_scale_factor=1)
        errors=[]
        page.on('pageerror', lambda ex: errors.append(str(ex)))
        html=(ROOT/'preview.html').read_text()
        js=(ROOT/'custom_components/media_player_cloud/frontend/aura-player-card.js').read_text()
        html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>', '<script>'+js+'</script>')
        await page.set_content(html, wait_until='domcontentloaded')
        await page.wait_for_timeout(400)
        card=page.locator('aura-player-card')
        await card.evaluate('(el)=>el.shadowRoot.querySelector("[data-tab=sources]").click()')
        await page.wait_for_timeout(120)
        assert await card.evaluate('(el)=>el.shadowRoot.querySelectorAll(".sourcebox").length') == 4
        await page.screenshot(path=str(ROOT/'preview-nas-sources.png'), full_page=True)
        await card.evaluate('(el)=>el.shadowRoot.querySelector("[data-action=add]").click()')
        await card.evaluate('(el)=>{const p=el.shadowRoot.getElementById("provider");p.value="nas";p.dispatchEvent(new Event("change",{bubbles:true}));}')
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("sourceLocation").type') == 'text'
        assert not await card.evaluate('(el)=>el.shadowRoot.getElementById("mediaRootField").hidden')
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("tokenField").hidden')
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("keyField").hidden')
        await card.evaluate('(el)=>{const s=el.shadowRoot.getElementById("mediaRootSelect");s.value="/media/NAS_Music";s.dispatchEvent(new Event("change",{bubbles:true}));}')
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("sourceLocation").value') == '/media/NAS_Music'
        await page.screenshot(path=str(ROOT/'preview-nas-add.png'), full_page=True)
        await card.evaluate('(el)=>{const p=el.shadowRoot.getElementById("provider");p.value="local";p.dispatchEvent(new Event("change",{bubbles:true}));}')
        assert not await card.evaluate('(el)=>el.shadowRoot.getElementById("mediaRootField").hidden')
        await card.evaluate('(el)=>{const p=el.shadowRoot.getElementById("provider");p.value="google_drive";p.dispatchEvent(new Event("change",{bubbles:true}));}')
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("sourceLocation").type') == 'url'
        assert await card.evaluate('(el)=>el.shadowRoot.getElementById("mediaRootField").hidden')
        assert not await card.evaluate('(el)=>el.shadowRoot.getElementById("keyField").hidden')
        assert not errors, errors
        print('LOCAL + NAS source modal PASS; no JS errors')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
