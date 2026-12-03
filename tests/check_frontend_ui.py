"""Browser-based AURA visual and cross-tab interaction smoke test (run directly)."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox', '--disable-dev-shm-usage'])
        page = await browser.new_page(viewport={'width': 1365, 'height': 930}, device_scale_factor=1)
        errors=[]
        page.on('pageerror', lambda error: errors.append(str(error)))
        html=(ROOT/'preview.html').read_text()
        script=(ROOT/'custom_components/media_player_cloud/frontend/aura-player-card.js').read_text()
        html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>','<script>'+script+'</script>')
        await page.set_content(html, wait_until='domcontentloaded')
        await page.wait_for_timeout(200)
        await page.evaluate('document.getElementById("player").shadowRoot.getElementById("outputtrigger").click()')
        await page.evaluate('''() => {
            const root=document.getElementById('player').shadowRoot;
            for(const id of ['media_player.living_room','media_player.lg_tv']){
              const checkbox=root.querySelector(`[data-speaker="${id}"]`);
              checkbox.click();
            }
            root.getElementById('grouped-output').click();
        }''')
        await page.wait_for_timeout(100)
        selected=await page.evaluate('document.getElementById("player").selectedOutputs')
        assert selected==['media_player.living_room','media_player.lg_tv'], selected
        assert await page.evaluate('document.getElementById("player").grouped')
        assert not await page.evaluate('document.getElementById("player").shadowRoot.getElementById("outputmenu").hidden')
        await page.screenshot(path=str(ROOT/'preview-multiroom.png'),full_page=True)
        await page.evaluate('document.getElementById("player").shadowRoot.querySelector("[data-track]").click()')
        await page.wait_for_timeout(150)
        assert await page.evaluate('document.getElementById("player").isPlaying')
        assert await page.evaluate('document.getElementById("player").backend.selected_outputs.length')==2
        # Every newly opened dashboard gets the current shared playback without a refresh interval.
        await page.evaluate('''() => {
           const other=document.createElement('aura-player-card');other.id='player2';
           document.querySelector('main').appendChild(other);
           other.setConfig({type:'custom:aura-player-card'});other.hass=mockHass;
        }''')
        await page.wait_for_timeout(150)
        assert await page.evaluate('document.getElementById("player2").isPlaying')
        assert await page.evaluate('document.getElementById("player2").backend.selected_outputs.length')==2
        # A command on the second display must immediately change the first display.
        await page.evaluate('document.getElementById("player2").shadowRoot.querySelector("[data-action=toggle]").click()')
        await page.wait_for_timeout(150)
        assert not await page.evaluate('document.getElementById("player").isPlaying')
        await page.evaluate('document.getElementById("player2").shadowRoot.querySelector("[data-action=toggle]").click()')
        await page.wait_for_timeout(150)
        assert await page.evaluate('document.getElementById("player").isPlaying')
        await page.evaluate('document.getElementById("player2").shadowRoot.querySelector("[data-action=stop]").click()')
        await page.wait_for_timeout(150)
        assert not await page.evaluate('document.getElementById("player").isPlaying')
        # Simulate a long library: the list scrolls but card height stays bounded.
        await page.evaluate('''() => {
          for(let i=0;i<500;i++)tracks.push({id:'more'+i,title:'Bài hát số '+i,artist:'Test',folder:'Thư viện dài',source_id:sid1,favorite:false,mime:'audio/mpeg',name:'Song.mp3'});
          document.getElementById('player').loadLibrary(true);
        }''')
        await page.wait_for_timeout(200)
        dimensions=await page.evaluate('''() => {
          const root=document.getElementById('player').shadowRoot;
          const list=root.getElementById('tracklist'),sidebar=root.querySelector('.sidebar');
          return {scrollHeight:list.scrollHeight,clientHeight:list.clientHeight,sidebarHeight:sidebar.getBoundingClientRect().height,rowCount:list.querySelectorAll('.songrow').length};
        }''')
        assert dimensions['scrollHeight']>dimensions['clientHeight']>0, dimensions
        assert dimensions['sidebarHeight']<=715, dimensions
        assert dimensions['rowCount']==120, dimensions
        # Switch to phone: still bounded with scrollable list.
        await page.set_viewport_size({'width':430,'height':900})
        await page.wait_for_timeout(150)
        dimensions_mobile=await page.evaluate('''() => {
          const root=document.getElementById('player').shadowRoot;
          const list=root.getElementById('tracklist'),sidebar=root.querySelector('.sidebar');
          return {scrollHeight:list.scrollHeight,clientHeight:list.clientHeight,sidebarHeight:sidebar.getBoundingClientRect().height};
        }''')
        assert dimensions_mobile['scrollHeight']>dimensions_mobile['clientHeight'],dimensions_mobile
        assert dimensions_mobile['sidebarHeight']<=580,dimensions_mobile
        assert not errors, errors
        print('MULTIROOM + CROSS-DASHBOARD + SCROLL PASS',dimensions,dimensions_mobile)
        await browser.close()

if __name__=='__main__':
    asyncio.run(main())
