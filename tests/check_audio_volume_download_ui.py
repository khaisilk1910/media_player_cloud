"""E2E local-browser regression for real FFT audio, volume, mute and download."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import math
import struct
import tempfile
from threading import Thread
import wave
import base64
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/api/media_player_cloud/download/'):
            data=(ROOT/'tests'/'test_tone.wav').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','audio/wav')
            self.send_header('Content-Disposition', 'attachment; filename="test_tone.wav"')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()
    def log_message(self,fmt,*args):
        pass

def generate_tone(path):
    # A real PCM sine wave should produce a strong FFT peak (not decorative motion).
    with wave.open(str(path),'wb') as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(44100)
        frames=bytearray()
        for i in range(44100*5):
            sample=int(25000*math.sin(2*math.pi*440*i/44100))
            frames.extend(struct.pack('<h',sample))
        out.writeframes(frames)

async def main():
    tone=ROOT/'tests'/'test_tone.wav'
    generate_tone(tone)
    errors=[]
    try:
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True, executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
            page=await browser.new_page(viewport={'width':1280,'height':950},accept_downloads=True)
            page.on('pageerror',lambda error: errors.append(str(error)))
            html=(ROOT/'preview.html').read_text()
            script=(ROOT/'custom_components/media_player_cloud/frontend/aura-player-card.js').read_text()
            html=html.replace('<script src="./custom_components/media_player_cloud/frontend/aura-player-card.js"></script>','<script>'+script+'</script>')
            await page.set_content(html,wait_until='domcontentloaded')
            stream='data:audio/wav;base64,'+base64.b64encode(tone.read_bytes()).decode('ascii')
            await page.evaluate('window.__testStream = '+repr(stream))
            await page.wait_for_timeout(250)
            await page.evaluate('''() => {
              const old=mockHass.callWS;
              mockHass.callWS=async(msg)=>{
                if(msg.action==='track_url')return {url:msg.data.download ? '/api/media_player_cloud/download/test_tone' : window.__testStream};
                return old(msg);
              };
            }''')
            root='#player'
            # A browser playback user gesture creates a running Web Audio graph.
            await page.evaluate('document.getElementById("player").shadowRoot.querySelector("[data-track]").click()')
            await page.wait_for_timeout(700)
            result=await page.evaluate('''() => {
              const c=document.getElementById('player');const f=new Uint8Array(c.analyser?.frequencyBinCount||0);
              c.analyser?.getByteFrequencyData(f);
              return {mode:c._sessionMode,state:c.audioCtx?.state,paused:c.$('audio').paused,max:Math.max(0,...f)};
            }''')
            if result['paused']:
                await page.evaluate('document.getElementById("player").shadowRoot.getElementById("unlock").click()')
                await page.wait_for_timeout(400)
                result=await page.evaluate('''() => {
                  const c=document.getElementById('player');const f=new Uint8Array(c.analyser.frequencyBinCount);
                  c.analyser.getByteFrequencyData(f);
                  return {mode:c._sessionMode,state:c.audioCtx.state,paused:c.$('audio').paused,max:Math.max(...f)};
                }''')
            assert result['state']=='running' and not result['paused'] and result['max']>30, result
            print('BROWSER FFT PASS',result)
            # Browser volume is written to the central state and audible element.
            await page.evaluate('''() => {const c=document.getElementById('player'),s=c.$('volume');
              s.value='23';s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}));}''')
            await page.wait_for_timeout(170)
            result=await page.evaluate('''() => ({server:browser_volume,local:document.getElementById('player').$('audio').volume})''')
            assert abs(result['server']-.23)<1e-6 and abs(result['local']-.23)<1e-6,result
            await page.evaluate('document.getElementById("player").shadowRoot.getElementById("mute").click()')
            await page.wait_for_timeout(150)
            assert await page.evaluate('browser_muted && document.getElementById("player").$("audio").muted')
            # Use two speakers including before pressing play on that output.
            await page.evaluate('document.getElementById("player").shadowRoot.getElementById("outputtrigger").click()')
            await page.evaluate('''() => {const c=document.getElementById('player');
               for(const id of ['media_player.living_room','media_player.lg_tv'])c.shadowRoot.querySelector(`[data-speaker="${id}"]`).click();}''')
            await page.evaluate('''() => {const c=document.getElementById('player'),s=c.$('volume');
              s.value='37';s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}));}''')
            await page.wait_for_timeout(150)
            result=await page.evaluate('''() => [mockHass.states['media_player.living_room'].attributes.volume_level,mockHass.states['media_player.lg_tv'].attributes.volume_level]''')
            assert result==[.37,.37],result
            # Speaker session starts a silent parallel stream analyzer.
            await page.evaluate('document.getElementById("player").shadowRoot.querySelector("[data-track]").click()')
            await page.wait_for_timeout(950)
            result=await page.evaluate('''() => {const c=document.getElementById('player'),a=c.monitorAnalyser;
              const f=new Uint8Array(a?.frequencyBinCount||0);a?.getByteFrequencyData(f);
              return {mode:c._sessionMode,ctx:c.monitorCtx?.state,paused:c.$('monitorAudio').paused,
               max:Math.max(0,...f),monitorId:c.monitorTrackId,realText:c.$('vizcaption').textContent};}''')
            if result['paused']:
                await page.evaluate('document.getElementById("player").shadowRoot.querySelector("[data-action=viz-live]").click()')
                await page.wait_for_timeout(450)
                result=await page.evaluate('''() => {const c=document.getElementById('player'),f=new Uint8Array(c.monitorAnalyser.frequencyBinCount);
                  c.monitorAnalyser.getByteFrequencyData(f);return {mode:c._sessionMode,ctx:c.monitorCtx?.state,
                   paused:c.$('monitorAudio').paused,max:Math.max(...f),monitorId:c.monitorTrackId};}''')
            assert result['mode']=='speakers' and result['ctx']=='running' and not result['paused'] and result['max']>30,result
            print('SPEAKER MONITOR FFT PASS',result)
            # Button must not select or play the song: it downloads via a signed route.
            previous=await page.evaluate('document.getElementById("player").current.id')
            # In a sandboxed about:blank preview, spy on the anchor click (no
            # actual network download); backend HTTP file bytes are unit-tested.
            await page.evaluate('''() => {
              const NativeURL=window.URL;
              window.URL=class extends NativeURL {constructor(url,base){super(url,base==='null'?'https://aura.test':base);}get origin(){return window.location.origin;}};
              HTMLAnchorElement.prototype.click=function(){window.__testDownloadHref=this.href;};
            }''')
            await page.evaluate('document.getElementById("player").shadowRoot.querySelector("[data-download]").click()')
            await page.wait_for_timeout(70)
            href=await page.evaluate('window.__testDownloadHref')
            assert href and '/api/media_player_cloud/download/' in href, (href,await page.evaluate("document.getElementById('player').$('toast').textContent"),errors)
            assert await page.evaluate('document.getElementById("player").current.id')==previous
            print('DOWNLOAD CLICK PASS',href[:80])
            assert not errors,errors
            await browser.close()
    finally:
        tone.unlink(missing_ok=True)

if __name__=='__main__':
    asyncio.run(main())
