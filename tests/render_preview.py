import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox', '--disable-dev-shm-usage'])
        page = await browser.new_page(viewport={'width':1365,'height':930}, device_scale_factor=1)
        errors=[]
        page.on('pageerror', lambda err: errors.append(str(err)))
        html=Path('/mnt/data/media_player_cloud/preview.html').read_text(); script=Path('/mnt/data/media_player_cloud/custom_components/media_player_cloud/frontend/aura-player-card.js').read_text(); html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>','<script>'+script+'</script>'); await page.set_content(html, wait_until='domcontentloaded')
        await page.wait_for_timeout(1250)
        print('card count', await page.locator('aura-player-card').count())
        print('sources', await page.locator('aura-player-card').evaluate('(el) => el.shadowRoot.getElementById("connection").textContent'))
        print('tracks', await page.locator('aura-player-card').evaluate('(el) => el.shadowRoot.querySelectorAll(".songrow").length'))
        print('errors', errors)
        await page.screenshot(path='/mnt/data/media_player_cloud/preview-desktop.png', full_page=True)
        await page.set_viewport_size({'width':430,'height':950})
        await page.wait_for_timeout(200)
        await page.screenshot(path='/mnt/data/media_player_cloud/preview-mobile.png', full_page=True)
        # Test tabs, selectors, modal, filters
        await page.locator('aura-player-card').evaluate('(el)=>el.shadowRoot.querySelector("[data-tab=sources]").click()')
        print('source cards',await page.locator('aura-player-card').evaluate('(el)=>el.shadowRoot.querySelectorAll(".sourcebox").length'))
        await page.locator('aura-player-card').evaluate('(el)=>el.shadowRoot.querySelector("[data-action=add]").click()')
        print('modal visible',await page.locator('aura-player-card').evaluate('(el)=>!el.shadowRoot.getElementById("modalback").hidden'))
        print('errors after interactions',errors)
        await browser.close()

asyncio.run(main())
