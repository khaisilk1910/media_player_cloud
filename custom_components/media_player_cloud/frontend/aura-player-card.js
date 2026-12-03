/* AURA Player — native Lovelace Custom Card. No CDN, no external JS dependencies. */
const AURA_VERSION = "0.14.0";
const AURA_EQ_FREQS = [60, 230, 910, 3600, 14000];
const AURA_PRESETS = {
  flat: [0,0,0,0,0], bass: [7,4,0,-1,1], vocal: [-2,1,5,4,1],
  warm: [3,2,-1,-4,-6], cinema: [6,3,-2,3,5], rock: [4,1,-2,2,4], jazz: [2,1,0,2,3]
};
const AURA_THEMES = Object.freeze({"gold":{"name":"Obsidian Gold","desc":"Cổ điển · Champagne","accent":"#d4af37","secondary":"#f59e0b","bright":"#f6dda1","bg":"#09090e","border":"#302b31","text":"#f6f2e9","muted":"#aaa4b0","panel1":"#1b1b24","panel2":"#0e0e16","control":"#1d1a20","control2":"#17161c","accentText":"#17120b","button1":"#f4d874","button2":"#c29a2e","glow1":"rgba(212,175,55,.14)","glow2":"rgba(153,93,32,.13)","highlight":"rgba(212,175,55,.15)","outline":"rgba(212,175,55,.35)","interact":"rgba(255,255,255,.06)","softText":"#d0cbd5","canvas":"#080a10","canvas2":"#0d0c12","modal":"#18181f","vinyl":"#202027","volumeInactive":"#ada9b7","favorite":"#f2a7b8"},"sapphire":{"name":"Sapphire Night","desc":"Xanh đại dương · Hi-Fi","accent":"#79bdff","secondary":"#426af7","bright":"#d3e9ff","bg":"#071324","border":"#223a5e","text":"#eff6ff","muted":"#9eafcb","panel1":"#17263d","panel2":"#0b182e","control":"#17243a","control2":"#111c32","accentText":"#07172b","button1":"#a9d8ff","button2":"#538be7","glow1":"rgba(35,122,241,.20)","glow2":"rgba(77,177,245,.15)","highlight":"rgba(121,189,255,.18)","outline":"rgba(121,189,255,.38)","interact":"rgba(173,203,255,.08)","softText":"#c5d6f0","canvas":"#061222","canvas2":"#122b4a","modal":"#14233b","vinyl":"#233852","volumeInactive":"#b9c5d5","favorite":"#ff9eae"},"aurora":{"name":"Arctic Aurora","desc":"Ngọc lam · Cực quang","accent":"#5ee9cf","secondary":"#42b7f4","bright":"#c3fff4","bg":"#061b1e","border":"#254947","text":"#e9fffa","muted":"#98c2bb","panel1":"#153231","panel2":"#0b2227","control":"#142e2e","control2":"#0d262a","accentText":"#06201c","button1":"#9fffe1","button2":"#39bea9","glow1":"rgba(55,205,168,.19)","glow2":"rgba(49,145,227,.17)","highlight":"rgba(94,233,207,.17)","outline":"rgba(94,233,207,.39)","interact":"rgba(165,245,224,.08)","softText":"#c1ebe2","canvas":"#051a1e","canvas2":"#10363c","modal":"#102b2a","vinyl":"#22504b","volumeInactive":"#b0d3cc","favorite":"#ffa4b8"},"amethyst":{"name":"Amethyst Velvet","desc":"Thạch anh tím · Lounge","accent":"#c59bff","secondary":"#f28bc1","bright":"#f3e0ff","bg":"#160e25","border":"#493255","text":"#fbf2ff","muted":"#bdaecc","panel1":"#2a1c3c","panel2":"#190f2b","control":"#291d3c","control2":"#20172f","accentText":"#190c29","button1":"#e0bdff","button2":"#9c76ea","glow1":"rgba(164,101,236,.19)","glow2":"rgba(237,109,190,.16)","highlight":"rgba(197,155,255,.17)","outline":"rgba(197,155,255,.38)","interact":"rgba(215,182,255,.08)","softText":"#e3d4ed","canvas":"#150c23","canvas2":"#2b1846","modal":"#241731","vinyl":"#463158","volumeInactive":"#cbbdd3","favorite":"#ff9cc0"},"rose":{"name":"Rose Noir","desc":"Hồng cổ điển · Jazz","accent":"#ffa1b9","secondary":"#f2bf87","bright":"#ffe2ea","bg":"#1c1019","border":"#563043","text":"#fff3f5","muted":"#cfabb9","panel1":"#35202c","panel2":"#21121f","control":"#30202b","control2":"#281925","accentText":"#2a0f1d","button1":"#ffd0d9","button2":"#f292ac","glow1":"rgba(236,105,154,.17)","glow2":"rgba(242,174,118,.14)","highlight":"rgba(255,161,185,.18)","outline":"rgba(255,161,185,.40)","interact":"rgba(255,194,208,.09)","softText":"#f1d4df","canvas":"#170c16","canvas2":"#352131","modal":"#2e1b29","vinyl":"#513343","volumeInactive":"#d8b9c3","favorite":"#ff6c94"},"pearl":{"name":"Pearl Studio","desc":"Ngà sáng · Tối giản","accent":"#986342","secondary":"#ad7862","bright":"#704b39","bg":"#f1eee7","border":"#dfd5c7","text":"#29252b","muted":"#777079","panel1":"#fffefa","panel2":"#f6f1e9","control":"#ebe4db","control2":"#f1e9e0","accentText":"#ffffff","button1":"#b98661","button2":"#82533d","glow1":"rgba(180,140,102,.15)","glow2":"rgba(212,168,160,.13)","highlight":"rgba(152,99,66,.14)","outline":"rgba(152,99,66,.35)","interact":"rgba(77,55,52,.07)","softText":"#514a51","canvas":"#e7e4dd","canvas2":"#f6ede6","modal":"#fffdfa","vinyl":"#55515a","volumeInactive":"#706875","favorite":"#cf577a"}});
const AURA_THEME_VARS = Object.entries(AURA_THEMES).map(([id,p])=>`.aura[data-theme="${id}"]{
  --au-gold:${p.accent};--au-amber:${p.secondary};--au-bright:${p.bright};--au-bg:${p.bg};--au-card-border:${p.border};
  --au-text:${p.text};--au-muted:${p.muted};--au-glass-a:${p.panel1};--au-glass-b:${p.panel2};
  --au-control:${p.control};--au-control2:${p.control2};--au-on-accent:${p.accentText};
  --au-button1:${p.button1};--au-button2:${p.button2};--au-glow1:${p.glow1};--au-glow2:${p.glow2};
  --au-highlight:${p.highlight};--au-outline:${p.outline};--au-interact:${p.interact};--au-soft-text:${p.softText};
  --au-canvas1:${p.canvas};--au-canvas2:${p.canvas2};--au-modal:${p.modal};--au-vinyl-ridge:${p.vinyl};
  --au-volume-inactive:${p.volumeInactive};--au-favorite:${p.favorite};
  --au-border:${id==="pearl"?"rgba(72,57,52,.17)":"rgba(255,255,255,.105)"};
  --au-overlay:${id==="pearl"?"rgba(54,38,41,.45)":"rgba(3,3,5,.86)"};
  --au-inset:${id==="pearl"?"rgba(255,255,255,.75)":"rgba(255,255,255,.055)"};
}`).join("\n");
const auraHexAlpha=(hex,alpha)=>`${hex}${Math.round(Math.max(0,Math.min(1,alpha))*255).toString(16).padStart(2,"0")}`;
// Bundled cover images are served from HA's own static route and never need cloud access.
const AURA_DEFAULT_COVERS = Object.freeze(["vinyl-gold", "piano-teal", "sunset-lofi", "cosmic-headphones", "aurora-wave", "midnight-melody"]
  .map(name => `/media_player_cloud_static/covers/${name}.webp`));
function auraDefaultCover(track) {
  if (!track) return AURA_DEFAULT_COVERS[0];
  const key = String(track.id || track.title || "aura");
  let hash = 0;
  for (let i = 0; i < key.length; i++) hash = (Math.imul(hash, 31) + key.charCodeAt(i)) >>> 0;
  return AURA_DEFAULT_COVERS[hash % AURA_DEFAULT_COVERS.length];
}
const AURA_VIZ = [
  "Dải tần đối xứng", "Sóng lụa", "Vòng năng lượng", "Ma trận LED", "Dao động kế",
  "Tinh vân", "Núi Synthwave", "Plasma", "Cánh hoa", "Thanh phổ tối giản",
  "Lăng kính ánh sáng", "Xoắn kép Harmonic", "Quỹ đạo lượng tử", "Thành phố Neon",
  "Cực quang lỏng", "Đường hầm Photon", "Vũ trụ bụi sao", "Mưa Laser",
  "Pha lê sắc màu", "Sóng vô cực"
];
const escapeHTML = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
const durationText = (n) => Number.isFinite(n) && n >= 0 ? `${Math.floor(n/60)}:${String(Math.floor(n%60)).padStart(2,"0")}` : "--:--";
const dateText = (n) => n ? new Date(n*1000).toLocaleString("vi-VN") : "Chưa quét";

// Browser-local download dispatcher: one active transfer per integration, shared
// among cards on the same page. Jobs do not consume Home Assistant startup time.
// Browser navigation within the HA SPA is supported; closing this tab cancels transfers.
const AURA_DOWNLOAD_QUEUES = new Map();
class AuraDownloadQueue {
  constructor() {
    this.items=[];this.listeners=new Set();this.running=false;this.folder=null;this.serial=0;
    this.maxMemoryBytes=384*1024*1024;
  }
  subscribe(cb){this.listeners.add(cb);cb();return ()=>this.listeners.delete(cb);}
  emit(event=null){for(const cb of [...this.listeners])try{cb(event);}catch(e){console.warn("AURA download listener",e);}}
  enqueue(track,sign) {
    if(!track?.id)return null;
    const existing=this.items.find(i=>i.trackId===track.id&&["queued","connecting","downloading"].includes(i.state));
    if(existing)return existing;
    if(this.items.filter(i=>["queued","connecting","downloading"].includes(i.state)).length>=100)throw new Error("Hàng chờ tối đa 100 bài.");
    const fileName=this.safeName(track.name||`${track.title||"aura"}.mp3`);
    const item={id:++this.serial,trackId:track.id,title:track.title||fileName,fileName,
      state:"queued",loaded:0,total:0,rate:0,error:"",controller:null,sign};
    this.items.push(item);this.emit();void this.pump();return item;
  }
  safeName(name){return String(name).replace(/[\\/\u0000-\u001f\u007f:*?"<>|]/g,"_").trim().slice(0,180)||"aura-music.mp3";}
  cancel(id){const item=this.items.find(x=>x.id===id);if(!item||!["queued","connecting","downloading"].includes(item.state))return;
    item.state="cancelled";item.controller?.abort();this.emit();}
  clear(){this.items=this.items.filter(i=>!["complete","failed","cancelled","browser"].includes(i.state));this.emit();}
  async selectFolder(){
    if(typeof window.showDirectoryPicker!=="function")throw new Error("Trình duyệt chưa hỗ trợ chọn thư mục. AURA sẽ lưu qua Downloads của trình duyệt.");
    this.folder=await window.showDirectoryPicker({mode:"readwrite",id:"aura-music"});this.emit();
  }
  _progress(item){const now=performance.now();const elapsed=Math.max(.2,(now-(item._lastSampleTime||now))/1000);
    if(!item._lastSampleTime||elapsed>=.35){item.rate=Math.max(0,(item.loaded-(item._lastSampleBytes||0))/elapsed);
      item._lastSampleTime=now;item._lastSampleBytes=item.loaded;this.emit();}}
  _nativeDownload(url){const link=document.createElement("a");link.href=url;link.download="";link.hidden=true;
    document.body.appendChild(link);link.click();link.remove();}
  async _uniqueFile(name){
    if(!this.folder)return null;
    const dot=name.lastIndexOf(".");const base=dot>0?name.slice(0,dot):name;const ext=dot>0?name.slice(dot):"";
    let candidate=name;
    for(let index=1;index<=100;index++){
      try{await this.folder.getFileHandle(candidate);candidate=`${base} (${index+1})${ext}`;}
      catch(e){if(e.name!=="NotFoundError")throw e;return this.folder.getFileHandle(candidate,{create:true});}
    }
    throw new Error("Không thể tạo tên file mới trong thư mục đích.");
  }
  async _download(item){
    item.state="connecting";item.controller=new AbortController();this.emit();
    const signed=await item.sign(item.trackId);
    if(item.state==="cancelled")return;
    const url=new URL(signed.url,window.location.origin);
    if(url.origin!==window.location.origin||!url.pathname.startsWith("/api/media_player_cloud/download/"))throw new Error("URL tải về không hợp lệ.");
    const response=await fetch(url.href,{signal:item.controller.signal,credentials:"same-origin",cache:"no-store"});
    if(!response.ok)throw new Error(`Máy chủ trả về HTTP ${response.status}`);
    const mime=response.headers.get("content-type")||"";
    if(mime.startsWith("text/html"))throw new Error("Nguồn trả về HTML thay vì âm thanh.");
    const contentLength=Number(response.headers.get("content-length"));
    item.total=Number.isFinite(contentLength)&&contentLength>0?contentLength:0;
    if(!response.body)throw new Error("Trình duyệt không hỗ trợ nhận dữ liệu theo luồng.");
    // On supporting desktop browsers, write straight to the chosen directory,
    // so even huge FLAC files do not occupy browser RAM.
    let writer=null,reader=null,chunks=[];
    try {
      if(this.folder){const handle=await this._uniqueFile(item.fileName);writer=await handle.createWritable();}
      if(!writer&&item.total>this.maxMemoryBytes){
        await response.body.cancel();this._nativeDownload(url.href);item.state="browser";
        item.error="File lớn: trình duyệt quản lý tiến trình tải. Chọn thư mục để xem tiến trình trong AURA.";return;
      }
      reader=response.body.getReader();item.state="downloading";this.emit();
      while(true){
        if(item.state==="cancelled")throw new DOMException("Cancelled","AbortError");
        const {done,value}=await reader.read();if(done)break;
        item.loaded+=value.byteLength;
        if(writer)await writer.write(value);
        else{
          if(item.loaded>this.maxMemoryBytes){
            await reader.cancel();reader=null;chunks=[];this._nativeDownload(url.href);item.state="browser";
            item.error="File vượt 384 MB: tiến trình tiếp tục trong trình duyệt.";return;
          }
          chunks.push(value);
        }
        this._progress(item);
      }
      if(writer){await writer.close();writer=null;item.state="complete";}
      else{
        const blob=new Blob(chunks,{type:mime||"application/octet-stream"});chunks=[];
        const objectURL=URL.createObjectURL(blob);
        const link=document.createElement("a");link.href=objectURL;link.download=item.fileName;link.hidden=true;
        document.body.appendChild(link);link.click();link.remove();
        setTimeout(()=>URL.revokeObjectURL(objectURL),60000);
        // Browsers do not expose a reliable "saved to disk" completion event.
        item.state="complete";item.error="Đã chuyển file cho trình duyệt lưu.";
      }
    } finally {
      if(reader){try{await reader.cancel();}catch{}}
      if(writer){try{await writer.abort();}catch{}}
    }
  }
  async pump(){
    if(this.running)return;this.running=true;
    try{let item;while((item=this.items.find(x=>x.state==="queued"))){
      try{await this._download(item);}
      catch(e){if(item.state!=="cancelled"){
        item.state="failed";item.error=String(e.message||e);
      }}
      finally{item.controller=null;item.sign=null;this.emit({finished:item});}
    }}finally{this.running=false;this.emit();}
  }
}
function auraDownloadsFor(entryId){const id=entryId||"default";
  if(!AURA_DOWNLOAD_QUEUES.has(id))AURA_DOWNLOAD_QUEUES.set(id,new AuraDownloadQueue());
  return AURA_DOWNLOAD_QUEUES.get(id);
}
const auraBytes = (n)=> n>=1048576?`${(n/1048576).toFixed(1)} MB`:`${Math.round(n/1024)} KB`;


const AURA_STYLES = `
[hidden]{display:none!important}

 :host{display:block;--au-gold:#d4af37;--au-amber:#f59e0b;--au-text:#f6f2e9;--au-muted:#9b9ba8;--au-border:rgba(255,255,255,.105);--au-surface:#121218; color:var(--au-text);font-family:'Be Vietnam Pro',Inter,system-ui,sans-serif}
*{box-sizing:border-box}button,input,select{font:inherit}button{cursor:pointer}button:disabled{opacity:.45;cursor:not-allowed}button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--au-gold);outline-offset:2px}
.aura{position:relative;overflow:hidden;isolation:isolate;background:var(--au-bg);border:1px solid var(--au-card-border);border-radius:26px;padding:clamp(13px,2.3vw,27px); min-height:530px; box-shadow:0 32px 80px #0005}
.aura:before{content:"";position:absolute;z-index:-1;left:-160px;top:-200px;width:580px;height:580px;background:radial-gradient(circle,var(--au-glow1),transparent 67%);pointer-events:none}
.aura:after{content:"";position:absolute;z-index:-1;bottom:-190px;right:-220px;width:620px;height:600px;background:radial-gradient(circle,var(--au-glow2),transparent 69%);pointer-events:none}
.topbar,.brand,.topright,.flex,.line,.trackmain,.topactions,.soundbar,.transport,.tabs,.source-head,.srow,.bottomline{display:flex;align-items:center}
.topbar{justify-content:space-between;gap:14px;margin-bottom:19px;flex-wrap:wrap}.brand{gap:11px}.logo{display:grid;place-items:center;width:43px;height:43px;border-radius:15px;background:var(--au-control);color:var(--au-gold);border:1px solid var(--au-outline);box-shadow:0 0 22px var(--au-highlight);font-size:23px}
.brand-name{font-family:Georgia,serif;letter-spacing:3px;font-size:23px;font-weight:700}.brand-tag{letter-spacing:2px;color:var(--au-gold);font-size:10px;font-weight:800;margin-left:7px}.subtitle{color:var(--au-muted);font-size:11px;margin-top:3px}.topright{gap:8px;flex-wrap:wrap}
.pill,.btn,.smallbtn,.select,.field,.filter{border:1px solid var(--au-border);background:var(--au-interact);color:var(--au-text);border-radius:12px}
.pill{display:flex;align-items:center;gap:6px;padding:9px 11px;font-size:11px;color:var(--au-soft-text)}.statusdot{width:7px;height:7px;background:#40cc93;border-radius:50%;box-shadow:0 0 10px #40cc9388}
.select{padding:9px 12px;font-size:12px;max-width:270px;min-width:150px;background-color:var(--au-control)}.select option{background:var(--au-control2);color:var(--au-text)}.smallbtn{width:37px;height:37px;display:grid;place-items:center;font-size:16px;transition:background .2s,transform .2s}.smallbtn:hover,.btn:hover,.filter:hover{background:var(--au-highlight)}.smallbtn:active,.btn:active{transform:scale(.96)}
.grid{display:grid;grid-template-columns:minmax(0,1.48fr) minmax(310px,1fr);gap:15px}.glass{background:linear-gradient(145deg,var(--au-glass-a),var(--au-glass-b));border:1px solid var(--au-border);border-radius:23px;box-shadow:inset 0 1px var(--au-inset),0 12px 35px #0002}
.stage{padding:clamp(17px,2.3vw,31px);min-width:0;display:flex;flex-direction:column;align-items:center}.cover-stage{position:relative;display:grid;place-items:center;margin:17px auto 24px;width:clamp(174px,22vw,250px);height:clamp(174px,22vw,250px)}
.halo{position:absolute;inset:2px;border-radius:50%;background:var(--au-gold);opacity:.18;filter:blur(30px)}.vinyl{position:relative;width:100%;height:100%;border-radius:50%;border:7px solid var(--au-control2);background:repeating-radial-gradient(circle,#080911 0 4px,var(--au-vinyl-ridge) 5px 5.8px,#0a0a10 6px 7px);box-shadow:0 22px 45px #000a,inset 0 0 0 2px #69605b4c,0 0 0 1px #ffffff11;padding:13px;animation:au-spin 21s linear infinite;animation-play-state:paused}
.vinyl.playing{animation-play-state:running}.vinyl img,.fallback-cover{width:100%;height:100%;border-radius:50%;object-fit:cover;border:1px solid #ffffff1b}.fallback-cover{background:radial-gradient(circle at 35% 32%,var(--au-gold),var(--au-control) 45%,var(--au-bg) 85%);display:grid;place-items:center;font-size:64px;color:var(--au-bright);text-shadow:0 0 18px #0007}.spindle{position:absolute;left:50%;top:50%;width:20px;height:20px;border:3px solid #77737b;transform:translate(-50%,-50%);border-radius:50%;background:#111017}
@keyframes au-spin{to{transform:rotate(360deg)}}.songinfo{display:flex;align-items:center;justify-content:space-between;width:100%;gap:15px}.songtitle{font-size:clamp(17px,2.2vw,25px);line-height:1.4;font-weight:750;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.artist{color:var(--au-muted);font-size:12px;margin-top:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.eyebrow{font-size:10px;letter-spacing:2px;color:var(--au-gold);font-weight:750;margin-bottom:7px}
.visual{width:100%;padding:12px 13px;background:#ffffff06;border:1px solid var(--au-border);border-radius:17px;margin-top:20px}.vhead{justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:10px;color:var(--au-muted);letter-spacing:.6px}.vhead .select{font-size:10px;padding:5px 8px;min-width:0;max-width:190px}canvas{display:block;width:100%;height:112px;margin-top:9px;border-radius:11px;background:linear-gradient(180deg,var(--au-canvas1),var(--au-canvas2))}
.progress{width:100%;margin:18px 0 10px}.seek{width:100%;accent-color:var(--au-gold);height:5px;cursor:pointer}.time{display:flex;justify-content:space-between;color:var(--au-muted);font-size:11px;font-variant-numeric:tabular-nums;margin-top:7px}
.transport{justify-content:center;gap:clamp(5px,1.2vw,17px);margin:10px 0 20px;width:100%}.iconbtn{border:0;background:none;color:var(--au-volume-inactive);display:grid;place-items:center;min-width:31px;height:39px;border-radius:12px;font-size:19px;transition:color .2s,background .2s}.iconbtn:hover{color:var(--au-text);background:var(--au-interact)}.iconbtn.active{color:var(--au-gold)}.primary{width:64px;height:64px;border:0;border-radius:50%;background:linear-gradient(145deg,var(--au-button1),var(--au-button2));color:var(--au-on-accent);font-size:27px;box-shadow:0 0 32px var(--au-outline);display:grid;place-items:center;transition:transform .2s}.primary:hover{transform:scale(1.06)}.primary:disabled{opacity:.4}
.soundbar{width:100%;border-top:1px solid var(--au-border);padding-top:17px;justify-content:space-between;gap:12px;flex-wrap:wrap}.volume{display:flex;align-items:center;gap:10px;min-width:130px;flex:1}.volume input{width:100%;accent-color:var(--au-gold)}.speed{display:flex;align-items:center;gap:7px;color:var(--au-muted);font-size:11px}.speed select{min-width:0;padding:7px}
.sidebar{display:flex;flex-direction:column;padding:17px;height:710px;min-height:0;min-width:0;overflow:hidden}.tabs{background:var(--au-interact);padding:5px;border-radius:14px;gap:4px}.tab{flex:1;min-width:0;background:transparent;color:var(--au-muted);font-size:12px;border:0;padding:10px 5px;border-radius:10px}.tab.on{background:var(--au-highlight);color:var(--au-text);font-weight:700;box-shadow:0 4px 12px #0003}.panel{padding:15px 1px 0;min-width:0;min-height:0;flex:1;display:flex;flex-direction:column;overflow:hidden}#panel-eq,#panel-lyrics{overflow-y:auto;scrollbar-width:thin}.panel[hidden]{display:none!important}.bar{display:flex;gap:8px;align-items:center;margin-bottom:10px}.field{width:100%;padding:11px 12px;min-width:0;color:var(--au-text);background:var(--au-interact);font-size:12px}.field::placeholder{color:var(--au-muted)}.btn{padding:10px 13px;white-space:nowrap;font-size:12px;font-weight:700}.gold{color:var(--au-on-accent);background:linear-gradient(145deg,var(--au-button1),var(--au-button2));border-color:var(--au-outline)}.gold:hover{filter:brightness(1.08)}.filter{font-size:11px;padding:7px 10px;border-radius:22px;white-space:nowrap}.filter.active{background:var(--au-highlight);border-color:var(--au-outline);color:var(--au-gold)}
.tracklist,.sourcelist{flex:1;min-height:0;height:0;overflow-y:auto;overscroll-behavior:contain;scrollbar-color:var(--au-outline) transparent;scrollbar-width:thin;padding-right:4px}.songrow{display:flex;align-items:center;gap:10px;width:100%;padding:9px;border:1px solid transparent;border-radius:13px;margin:3px 0;text-align:left;background:transparent;color:var(--au-text)}.songrow:hover{background:#ffffff09}.songrow.now{background:var(--au-highlight);border-color:var(--au-outline)}.songrow:focus-visible{outline:1px solid var(--au-gold)}.thumbnail{width:42px;height:42px;border-radius:9px;flex:none;object-fit:cover;background:var(--au-control);display:grid;place-items:center;color:var(--au-gold);font-size:20px}.trackmain{min-width:0;gap:10px;flex:1}.tracktext{min-width:0;flex:1}.trackname,.trackartist{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.trackname{font-size:12px;font-weight:700}.trackartist{color:var(--au-muted);font-size:10px;margin-top:4px}.favorite{color:#9795a0;background:transparent;border:0;font-size:20px;padding:5px}.favorite.on{color:var(--au-favorite)}.download{color:var(--au-gold);background:transparent;border:0;font-size:20px;padding:5px;border-radius:8px}.download:hover{background:var(--au-highlight);color:var(--au-bright)}.songactions{display:flex;align-items:center;gap:2px;flex:none}.volume-btn{background:transparent;border:0;color:var(--au-soft-text);padding:5px 7px;border-radius:7px;min-width:30px}.volume-btn.on{color:#eea7a7}.viz-live-toggle{font-size:10px;color:var(--au-gold);border:1px solid var(--au-outline);background:var(--au-highlight);border-radius:8px;padding:6px 9px}.viz-live-toggle:hover{filter:brightness(1.14)}.smallmeta{font-size:10px;color:var(--au-muted)}.summary{margin-top:10px;text-align:center;font-size:10px;color:var(--au-muted)}.source-head{justify-content:space-between;gap:7px;margin:5px 0 12px}.sourcebox{border:1px solid var(--au-border);padding:12px;border-radius:14px;background:#ffffff07;margin:0 0 10px}.srow{gap:10px;justify-content:space-between}.sname{font-size:12px;font-weight:750;white-space:nowrap;text-overflow:ellipsis;overflow:hidden}.source-kind{font-size:10px;color:var(--au-muted);margin:3px 0}.source-note{font-size:11px;color:var(--au-muted);line-height:1.55;overflow-wrap:anywhere;margin-top:6px}.warn{color:#fa9e9e}.ok{color:#70d7ab}.spinning{color:#e9c76d}.mini{font-size:11px;padding:6px 8px;border:1px solid var(--au-border);border-radius:8px;background:var(--au-interact);color:var(--au-text)}.mini:hover{background:#ffffff16}.sactions{display:flex;gap:5px;flex-wrap:wrap;margin-top:11px}.panel-label{font-size:12px;font-weight:700;margin:7px 0 11px}.eq-presets{display:flex;gap:6px;flex-wrap:wrap}.eq-presets button{font-size:11px;padding:7px 9px;border-radius:9px;border:1px solid var(--au-border);background:#ffffff0a;color:var(--au-soft-text)}.eq-presets button:hover{background:var(--au-highlight)}
.eq-presets button.active,.eq-presets button[aria-pressed="true"]{border-color:var(--au-gold);background:var(--au-highlight);color:var(--au-bright);font-weight:800;box-shadow:0 0 0 1px var(--au-outline),0 0 15px var(--au-highlight)}
.eq-presets button:focus-visible{outline:2px solid var(--au-gold);outline-offset:2px}
.eq-mode{display:flex;align-items:center;justify-content:space-between;gap:7px;font-size:10px;margin-top:9px;color:var(--au-muted)}
.eq-mode strong{color:var(--au-gold);font-size:11px}.eq-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;padding:15px 5px;background:#ffffff07;border:1px solid var(--au-border);border-radius:16px;margin-top:18px}.eq-band{display:flex;flex-direction:column;align-items:center;gap:8px}.eq-val{font-size:10px;color:var(--au-gold);font-variant-numeric:tabular-nums}.eq-band input{writing-mode:vertical-lr;direction:rtl;appearance:slider-vertical;width:20px;height:125px;accent-color:var(--au-gold);cursor:pointer}.eq-freq{font-size:10px;color:var(--au-muted)}.studio{margin-top:16px;padding:11px;background:#ffffff06;border:1px solid var(--au-border);border-radius:12px}.studioitem{display:flex;align-items:center;gap:10px;margin:8px 0;color:var(--au-soft-text);font-size:11px}.studioitem span:first-child{width:91px;flex:none}.studioitem input[type="range"]{flex:1;min-width:0;accent-color:var(--au-gold)}.studioitem output{min-width:40px;text-align:right;color:var(--au-gold);font-size:11px}.notice{background:var(--au-highlight);border:1px solid var(--au-outline);color:var(--au-soft-text);padding:11px;border-radius:11px;font-size:11px;line-height:1.65;margin-top:18px}.lyric-empty{text-align:center;padding:55px 12px;color:var(--au-muted);font-size:12px;line-height:1.8}.bottomline{justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:15px;font-size:10px;color:var(--au-muted)}.empty{text-align:center;color:var(--au-muted);font-size:12px;line-height:1.8;padding:30px 12px}.footererror{color:#ffabab;font-size:11px;margin-top:7px}
.modal-back{position:absolute;inset:0;background:var(--au-overlay);z-index:5;display:grid;place-items:center;padding:18px;backdrop-filter:blur(8px)}.modal-back[hidden]{display:none}.modal{max-width:490px;width:100%;max-height:90%;overflow:auto;padding:24px;border-radius:23px;background:var(--au-modal);border:1px solid var(--au-border);box-shadow:0 28px 80px #0009}.modal h3{font-family:Georgia,serif;font-size:21px;margin:0 0 6px}.modal p{font-size:11px;color:var(--au-muted);line-height:1.6}.formitem{display:block;font-size:11px;color:var(--au-soft-text);margin-top:13px}.formitem input,.formitem select{display:block;margin-top:7px;width:100%;border:1px solid var(--au-border);border-radius:10px;background:var(--au-control);color:var(--au-text);padding:12px;outline:0}.formitem select option{background:var(--au-control2)}.modal-actions{display:flex;justify-content:flex-end;gap:9px;margin-top:18px}.modal-help{font-size:10px;color:var(--au-muted);margin-top:6px}.divider{height:1px;background:var(--au-border);margin:13px 0}
@media(max-width:880px){.grid{grid-template-columns:1fr}.sidebar{height:575px;min-height:0}.stage{padding:18px 22px}.cover-stage{width:214px;height:214px}.aura{border-radius:19px}}
@media(max-width:520px){.aura{padding:12px}.topbar{gap:10px}.topright{width:100%}.topright .select{flex:1;max-width:none}.subtitle{display:none}.stage{padding:16px 14px}.cover-stage{width:185px;height:185px;margin:12px auto 23px}.sidebar{padding:12px}.tabs .tab{font-size:11px}.transport{gap:5px}.iconbtn{min-width:29px}.brand-name{font-size:21px}.visual{padding:9px}}
/* Multiple-speaker selection with its own scrolling popup */
.output-picker{position:relative;min-width:188px;max-width:min(100%,320px)}
.output-trigger{width:100%;text-align:left;display:flex;align-items:center;justify-content:space-between;gap:10px;max-width:320px}
.output-trigger span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.output-menu{position:absolute;right:0;top:calc(100% + 8px);z-index:4;width:min(340px,85vw);padding:13px;background:var(--au-modal);border:1px solid var(--au-outline);box-shadow:0 18px 55px #000b;border-radius:17px}
.output-menu[hidden]{display:none}.output-menu h4{margin:0 0 8px;font-size:12px;color:var(--au-bright)}
.output-list{max-height:185px;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin}
.output-item{display:flex;align-items:center;gap:10px;padding:9px 6px;border-bottom:1px solid #ffffff0b;font-size:12px;cursor:pointer}
.output-item input{accent-color:var(--au-gold);width:15px;height:15px;flex:none}.output-item span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.output-state{margin-left:auto;color:var(--au-muted);font-size:10px;flex:none}.output-hint{margin:9px 0 0;color:var(--au-muted);line-height:1.5;font-size:10px}
.output-menu .group-opt{border-top:1px solid #ffffff15;margin-top:7px;padding-top:9px}.unlock-audio{margin:10px auto 0;background:var(--au-highlight);border:1px solid var(--au-outline);color:var(--au-bright);border-radius:10px;padding:9px 13px;font-size:11px}
@media(max-width:520px){.output-picker{flex:1;max-width:none}.output-trigger{max-width:none}.output-menu{left:0;right:auto;width:min(340px,88vw)}}
@media(prefers-reduced-motion:reduce){.vinyl{animation:none!important}*{transition:none!important}}

/* Speaker reservation and download queue – scroll within fixed-size Lovelace cards. */
.speaker-wait{width:100%;margin:5px 0 13px;padding:12px 13px;border:1px solid var(--au-outline);border-radius:12px;background:var(--au-highlight);font-size:11px;line-height:1.5;display:flex;align-items:center;gap:12px;justify-content:space-between}
.speaker-wait strong{color:var(--au-bright)}.speaker-wait .mini{flex:none}
.download-head{display:flex;align-items:center;gap:6px;margin:0 0 6px;flex-wrap:wrap}
.download-head span{font-size:11px;font-weight:700;color:var(--au-gold);margin-right:auto}
.download-head button{font-size:10px;padding:5px 7px}
.download-panel{flex:none;min-height:0;max-height:192px;overflow-y:auto;border:1px solid var(--au-outline);border-radius:12px;background:var(--au-interact);padding:9px;margin:0 0 8px;scrollbar-width:thin}
.download-entry{padding:7px 2px;border-bottom:1px solid var(--au-border)}.download-entry:last-child{border-bottom:0}
.download-label{display:flex;align-items:center;gap:8px;justify-content:space-between;font-size:10px}
.download-label strong{white-space:nowrap;text-overflow:ellipsis;overflow:hidden;min-width:0;flex:1}
.download-label .mini{font-size:11px;padding:2px 6px;flex:none}
.download-status{font-size:10px;color:var(--au-muted);margin-top:4px;overflow-wrap:anywhere}
.download-meter{height:5px;overflow:hidden;background:var(--au-control2);border-radius:9px;margin-top:6px}
.download-meter > span{height:100%;display:block;background:var(--au-gold);border-radius:9px;transition:width .12s linear}
.download-meter.indeterminate > span{width:32%;animation:aura-dl-indeterminate 1.3s infinite ease-in-out}
@keyframes aura-dl-indeterminate{0%{transform:translateX(-100%)}100%{transform:translateX(320%)}}
@media(prefers-reduced-motion:reduce){.download-meter.indeterminate > span{animation:none}}

${AURA_THEME_VARS}
.aura{color:var(--au-text);transition:background-color .28s ease,border-color .28s ease,color .28s ease}
.theme-picker{position:relative;display:flex;align-items:center;flex:none}
.theme-trigger{position:relative;width:39px;height:37px;background:var(--au-control)}
.theme-trigger::after{content:"";position:absolute;bottom:5px;right:5px;width:8px;height:8px;border-radius:50%;background:var(--au-gold);border:1px solid var(--au-bg)}
.theme-menu{position:absolute;top:calc(100% + 9px);right:0;z-index:5;width:min(336px,85vw);padding:15px;border-radius:18px;background:var(--au-modal);border:1px solid var(--au-outline);box-shadow:0 24px 65px rgba(0,0,0,.42)}
.theme-menu[hidden]{display:none!important}
.theme-menu h4{font-size:12px;letter-spacing:.7px;margin:0 0 5px;color:var(--au-text)}
.theme-menu p{font-size:10px;line-height:1.5;margin:0 0 12px;color:var(--au-muted)}
.theme-options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.theme-option{display:flex;flex-direction:column;gap:7px;align-items:stretch;min-width:0;padding:9px;border:1px solid var(--au-border);background:var(--au-interact);color:var(--au-text);border-radius:12px;text-align:left;transition:border-color .15s,transform .15s,background .15s}
.theme-option:hover{border-color:var(--au-outline);transform:translateY(-1px)}
.theme-option[aria-pressed="true"]{border-color:var(--au-gold);background:var(--au-highlight);box-shadow:0 0 0 1px var(--au-outline)}
.theme-sample{display:flex;align-items:center;justify-content:center;height:39px;gap:7px;border-radius:8px;background:linear-gradient(130deg,var(--swatch-bg),var(--swatch-bg2));border:1px solid var(--swatch-line)}
.theme-sample i{height:21px;width:21px;border-radius:50%;background:var(--swatch-accent);border:4px solid var(--swatch-ring);box-shadow:0 0 14px var(--swatch-accent)}
.theme-sample b{display:block;height:5px;width:34px;border-radius:8px;background:linear-gradient(90deg,var(--swatch-accent),var(--swatch-second));box-shadow:0 0 7px var(--swatch-second)}
.theme-name{font-size:11px;font-weight:750;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.theme-description{font-size:9px;color:var(--au-muted);line-height:1.4}
.theme-option[aria-pressed="true"] .theme-name::after{content:" ✓";color:var(--au-gold)}
.aura[data-theme="pearl"] .favorite{color:#8b7580}
.aura[data-theme="pearl"] .songrow:hover{background:rgba(74,54,53,.055)}
.aura[data-theme="pearl"] .pill,.aura[data-theme="pearl"] .tab.on{color:var(--au-text)}
.aura[data-theme="pearl"] .modal-back{color:var(--au-text)}
.aura[data-theme="pearl"] .source-note{color:var(--au-muted)}
.aura[data-theme="pearl"] .output-menu{box-shadow:0 18px 40px rgba(54,35,32,.14)}
.aura[data-theme="pearl"] .gold,.aura[data-theme="pearl"] .primary{color:#fff}
.aura[data-theme="pearl"] .glass{box-shadow:inset 0 1px rgba(255,255,255,.9),0 8px 23px rgba(81,58,47,.08)}
@media(max-width:520px){.theme-menu{right:-1px;width:min(320px,88vw)}.theme-option{padding:7px}.theme-sample{height:35px}}
@media(max-width:520px){.topright{flex-wrap:nowrap;gap:6px}.topright .pill{display:none}.topright .output-picker{min-width:0;flex:1;max-width:none}.topright .output-trigger{min-width:0}.topright .smallbtn{width:35px;height:35px}}
@media(prefers-reduced-motion:reduce){.aura,.theme-option{transition:none!important}}
/* v0.10: Bundled placeholder art is visible immediately and is replaced only by verified artwork. */
/* v0.8: Real cover art: softly diffused player backdrop, unblurred vinyl label. */
.stage{position:relative;overflow:hidden}
.artwork-zone{position:relative;isolation:isolate;width:100%;min-width:0;border-radius:17px;overflow:hidden;padding:1px 3px 13px}
.artwork-zone > .artwork-backdrop{position:absolute;inset:-35px;z-index:0;pointer-events:none;
  background-size:cover;background-position:50% 45%;background-repeat:no-repeat;
  filter:blur(30px) saturate(1.13);transform:scale(1.045);
  opacity:0;transition:opacity .5s ease,background-image .35s ease}
.artwork-zone > .artwork-backdrop.visible{opacity:.45}
.artwork-zone > .artwork-shade{position:absolute;inset:0;z-index:1;pointer-events:none;
  background:linear-gradient(180deg,rgba(4,8,17,.31) 0%,rgba(7,10,19,.50) 56%,rgba(7,9,17,.86) 100%);
  opacity:0;transition:opacity .5s ease}
.artwork-zone > .artwork-shade.visible{opacity:1}
.artwork-zone > :not(.artwork-backdrop):not(.artwork-shade){position:relative;z-index:2}
.aura[data-theme="pearl"] .artwork-zone > .artwork-shade{background:linear-gradient(180deg,rgba(246,241,236,.32),rgba(238,229,218,.64) 65%,rgba(247,242,236,.91))}
.aura[data-theme="pearl"] .artwork-zone > .artwork-backdrop.visible{opacity:.36}
.vinyl img{display:block;object-fit:cover;object-position:center;filter:none!important;backdrop-filter:none!important;image-rendering:auto}
.vinyl .spindle{z-index:4;width:24px;height:24px;border:2px solid #e8edf0;
 background:radial-gradient(circle,#050508 0 36%,#b4b5bb 39% 58%,#14151b 61%);box-shadow:0 0 0 3px rgba(0,0,0,.56),inset 0 0 1px #000}
@media(prefers-reduced-motion:reduce){.artwork-zone > .artwork-backdrop,.artwork-zone > .artwork-shade{transition:none}}

/* v0.7: Actual Lovelace card width, not browser viewport, controls the layout. */
:host{display:block;width:100%;max-width:100%;min-width:0;container-type:inline-size}
.aura{width:100%;max-width:100%;min-width:0}
.grid,.grid > *, .topbar,.topright,.brand,.stage,.sidebar,.tabs,.panel,.bar,.tracklist,.songrow,.trackmain,.transport,.soundbar,.volume{min-width:0}
.grid > *{max-width:100%}
.songinfo > div:first-child{min-width:0;flex:1}
.trackmain{flex:1 1 auto}
.volume input{min-width:0}
.pill,.output-picker,.theme-picker{flex-shrink:0}
/* At widths below 950px a dashboard column MUST become a vertical player. */
.aura[data-layout="stacked"] .grid,
.aura[data-layout="compact"] .grid,
.aura[data-layout="micro"] .grid{grid-template-columns:minmax(0,1fr);gap:14px}
.aura[data-layout="stacked"] .sidebar,
.aura[data-layout="compact"] .sidebar,
.aura[data-layout="micro"] .sidebar{height:575px;min-height:0;max-width:100%}
.aura[data-layout="stacked"] .cover-stage,
.aura[data-layout="compact"] .cover-stage,
.aura[data-layout="micro"] .cover-stage{width:min(220px,70%);height:auto;aspect-ratio:1}
.aura[data-layout="stacked"] .stage,
.aura[data-layout="compact"] .stage,
.aura[data-layout="micro"] .stage{padding:18px 20px}
.aura[data-layout="compact"],.aura[data-layout="micro"]{padding:12px;border-radius:19px}
.aura[data-layout="compact"] .topbar,
.aura[data-layout="micro"] .topbar{gap:10px}
.aura[data-layout="compact"] .topright,
.aura[data-layout="micro"] .topright{width:100%;gap:6px;display:flex;flex-wrap:nowrap;position:relative;z-index:12}
.aura[data-layout="compact"] .topright .pill,
.aura[data-layout="micro"] .topright .pill{display:none}
.aura[data-layout="compact"] .topright .output-picker,
.aura[data-layout="micro"] .topright .output-picker{min-width:0;max-width:none;flex:1;position:static}
.aura[data-layout="compact"] .topright .output-trigger,
.aura[data-layout="micro"] .topright .output-trigger{min-width:0;max-width:none;width:100%}
.aura[data-layout="compact"] .topright .theme-picker,
.aura[data-layout="micro"] .topright .theme-picker{position:static}
.aura[data-layout="compact"] .topright .smallbtn,
.aura[data-layout="micro"] .topright .smallbtn{width:35px;height:35px;flex:none}
.aura[data-layout="compact"] .topright .output-menu,
.aura[data-layout="micro"] .topright .output-menu,
.aura[data-layout="compact"] .topright .theme-menu,
.aura[data-layout="micro"] .topright .theme-menu{position:absolute;left:auto;right:0;top:calc(100% + 8px);width:min(325px,100%);max-width:100%;box-sizing:border-box}
.aura[data-layout="compact"] .topright .output-menu,
.aura[data-layout="micro"] .topright .output-menu{left:0;right:auto}
.aura[data-layout="compact"] .stage,
.aura[data-layout="micro"] .stage{padding:15px 13px}
.aura[data-layout="compact"] .sidebar,
.aura[data-layout="micro"] .sidebar{padding:12px}
.aura[data-layout="compact"] .cover-stage,
.aura[data-layout="micro"] .cover-stage{width:min(190px,67%);margin:12px auto 19px}
.aura[data-layout="compact"] .tabs,
.aura[data-layout="micro"] .tabs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px}
.aura[data-layout="compact"] .tab,
.aura[data-layout="micro"] .tab{width:100%;min-width:0;font-size:11px;padding:10px 3px;white-space:normal;overflow-wrap:anywhere;line-height:1.28}
.aura[data-layout="compact"] .brand-name,
.aura[data-layout="micro"] .brand-name{font-size:21px}
.aura[data-layout="compact"] .subtitle,
.aura[data-layout="micro"] .subtitle{display:none}
.aura[data-layout="compact"] .visual,
.aura[data-layout="micro"] .visual{padding:9px}
.aura[data-layout="compact"] .bar,
.aura[data-layout="micro"] .bar{min-width:0}
.aura[data-layout="compact"] #folder,
.aura[data-layout="micro"] #folder,
.aura[data-layout="compact"] #source,
.aura[data-layout="micro"] #source{width:0;flex:1 1 0!important;min-width:0;max-width:none}
.aura[data-layout="compact"] .songrow,
.aura[data-layout="micro"] .songrow{gap:5px;padding:8px 5px}
.aura[data-layout="compact"] .songactions,
.aura[data-layout="micro"] .songactions{gap:0}
.aura[data-layout="compact"] .songactions button,
.aura[data-layout="micro"] .songactions button{padding:4px}
.aura[data-layout="micro"] .sidebar{height:525px}
.aura[data-layout="micro"] .brand-tag{letter-spacing:1px;margin-left:2px}
.aura[data-layout="micro"] .logo{width:36px;height:36px;font-size:20px}
.aura[data-layout="micro"] .transport{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:3px;justify-items:center}
.aura[data-layout="micro"] .transport .iconbtn{min-width:26px;width:28px;height:30px;font-size:17px}
.aura[data-layout="micro"] .transport .primary{width:44px;height:44px;font-size:23px}
.aura[data-layout="micro"] .transport [data-action="shuffle"]{grid-area:2/2}
.aura[data-layout="micro"] .transport [data-action="previous"]{grid-area:1/2}
.aura[data-layout="micro"] .transport [data-action="rewind"]{grid-area:2/1}
.aura[data-layout="micro"] .transport [data-action="toggle"]{grid-area:1/3}
.aura[data-layout="micro"] .transport [data-action="stop"]{grid-area:1/5}
.aura[data-layout="micro"] .transport [data-action="forward"]{grid-area:2/5}
.aura[data-layout="micro"] .transport [data-action="next"]{grid-area:1/4}
.aura[data-layout="micro"] .transport [data-action="repeat"]{grid-area:2/4}
.aura[data-layout="micro"] .soundbar{gap:8px}
.aura[data-layout="micro"] .volume{flex-basis:100%}
.aura[data-layout="micro"] .speed{margin-left:auto}
.aura[data-layout="micro"] .thumbnail{width:33px;height:33px;font-size:17px}
.aura[data-layout="micro"] .trackmain{gap:6px}
.aura[data-layout="micro"] .trackname{font-size:11px}
.aura[data-layout="micro"] .trackartist{font-size:9px}
.aura[data-layout="micro"] .theme-options{grid-template-columns:repeat(2,minmax(0,1fr))}
.aura[data-layout="micro"] .tab[data-tab="eq"]{font-size:0}
.aura[data-layout="micro"] .tab[data-tab="eq"]::after{content:"EQ";font-size:11px}
.aura[data-layout="micro"] .tab[data-tab="sources"]{font-size:0}
.aura[data-layout="micro"] .tab[data-tab="sources"]::after{content:"Nguồn";font-size:11px}
/* Container query fallback when a ResizeObserver has not run yet. */
@container (max-width:950px){.aura:not([data-layout]) .grid{grid-template-columns:minmax(0,1fr)}.aura:not([data-layout]) .sidebar{height:575px}}
@container (max-width:480px){.aura:not([data-layout]) .topright{width:100%}}
`;

class AuraPlayerCard extends HTMLElement {
  static getStubConfig() { return { type: "custom:aura-player-card", title: "AURA Player", show_visualizer: true }; }
  static getConfigElement() { return document.createElement("aura-player-card-editor"); }
  getCardSize() { const height=this.$("card")?.getBoundingClientRect().height; return height ? Math.max(9,Math.ceil(height/50)) : 23; }
  getGridOptions() { return {columns:12,min_columns:9}; }
  constructor(){
    super(); this.attachShadow({mode:"open"}); this._config = {}; this._hass = null; this._mounted = false;
    this.sources=[]; this.outputs=[]; this.folders=[]; this.tracks=[]; this.total=0; this.source=""; this.folder="";
    this.q=""; this.favorites=false; this.offset=0; this.pageStart=0; this.limit=120; this._pendingFocusTrackId=""; this.tab="library"; this.output="browser";
    this.selectedOutputs=[];this.grouped=false;this._selectionDirty=false;
    this._sessionMode="browser";this._sessionRevision=-1;this._catalogRevision=-1;
    this._subscribePending=false;this._unsubscribe=null;this._loadedBrowserTrackId="";
    this._needsAudioUnlock=false;this._browserSerial=0;this._lastRemoteStatus=null;
    this._coverIdentity="";this._coverToken=0;this._failedCoverUrls=new Set();
    this._volumeTimer=null;this._volumePendingUntil=0;this._volumeSentKey="";
    this.monitorCtx=null;this.monitorSource=null;this.monitorAnalyser=null;this.monitorGain=null;
    this.monitorTrackId="";this._monitorLoading="";this._monitorSerial=0;this._monitorBlocked=false;this._fftSignalDetected=false;
    this._downloadQueue=null;this._downloadUnsubscribe=null;this._pendingPlay=null;this._pendingShownToken="";this.current=null; this.lastPlayed=null; this.isPlaying=false; this.shuffle=false; this.repeat="off";
    this.eq=[0,0,0,0,0]; this.eqPreset="flat"; this.preamp=0; this.balance=0; this.compression=false; this.speed=1; this.viz=0; this.modal=null;
    this._eqEditPending=false;this._eqSaveTimer=null;this._eqRemoteSignature="";
    try {const savedViz=Number(window.localStorage.getItem("aura-player-viz"));
      if(Number.isInteger(savedViz)&&savedViz>=0&&savedViz<AURA_VIZ.length)this.viz=savedViz;
    }catch{/* Local storage may be disabled in privacy mode. */} this.loading=false; this.err="";
    this.audioCtx=null; this.filters=[]; this.analyser=null; this.audioSource=null; this._timer=null; this._raf=0; this._eventsBound=false;
  }
  setConfig(config){
    const oldTheme=this._config?.theme;
    const newTheme=config?.theme;
    if(this._mounted&&oldTheme!==newTheme){
      try{window.localStorage.removeItem(this._themeStorageKey());}catch{/* Optional preference storage. */}
    }
    this._config=config||{};
    if(this._mounted){this._teardownSubscription();
      this._browserSerial++;this._loadedBrowserTrackId="";this._coverIdentity="";this._coverToken++;
      this._disposeAudioGraphs();
      this._renderStatic();this._applyResponsiveLayout(this.getBoundingClientRect().width);this._sessionRevision=-1;this._catalogRevision=-1;this._subscribe();this.refresh();}
  }
  set hass(hass){
    const oldConnection=this._hass?.connection;
    this._hass=hass;
    if(!this._mounted||!hass)return;
    if(oldConnection && oldConnection!==hass.connection){this._teardownSubscription();this._subscribe();this.refresh();}
    else {
      this._subscribe();
      if(!this.backend && !this._statusRequested)this.refresh();
    }
    this._updatePlaybackTime();this._updateOutputVolume();
  }
  get hass(){return this._hass;}
  _applyResponsiveLayout(width){
    if(!Number.isFinite(width)||width<=0)return;
    const layout=width<350?"micro":width<510?"compact":width<950?"stacked":"wide";
    this._layout=layout;
    const card=this.$("card");
    if(card && card.dataset.layout!==layout)card.dataset.layout=layout;
  }
  _startResizeTracking(){
    if(this._resizeObserver)this._resizeObserver.disconnect();
    if(typeof ResizeObserver==="function"){
      this._resizeObserver=new ResizeObserver(entries=>{
        const measured=entries[0]?.contentRect.width;
        this._applyResponsiveLayout(measured);
      });
      this._resizeObserver.observe(this);
    }
    this._applyResponsiveLayout(this.getBoundingClientRect().width);
  }
  connectedCallback(){
    if(this._mounted)return;this._mounted=true;this._renderStatic();this._startResizeTracking();
    this._downloadQueue=auraDownloadsFor(this._config?.entry_id);
    this._downloadUnsubscribe=this._downloadQueue.subscribe(event=>this._renderDownloadQueue(event));
    this._timer=setInterval(()=>{if(this.isConnected && !document.hidden)this.refresh(false);},30000);
    this._pendingTimer=setInterval(()=>{if(this.isConnected)this._renderPendingPlay();},1000);
    // The analyser streams a separate silent copy only while this dashboard is visible.
    this._visibilityHandler=()=>{
      if(document.hidden){this.$("monitorAudio")?.pause();}
      else{
        this.refresh(false);
        if(this._lastRemoteStatus?.playback_mode==="speakers"&&this.isPlaying)
          this._syncMonitorAudio(this._lastRemoteStatus);
        this._focusCurrentTrack();
      }
    };
    document.addEventListener("visibilitychange",this._visibilityHandler);
    this._storageThemeHandler=(e)=>{if(e.key===this._themeStorageKey())this._setTheme(this._themeChoice());};
    this._localThemeHandler=(e)=>{if(e.detail?.key===this._themeStorageKey()&&e.detail.theme!==this.theme)this._setTheme(e.detail.theme);};
    window.addEventListener("storage",this._storageThemeHandler);
    window.addEventListener("aura-theme-preference",this._localThemeHandler);
    if(this._hass){this._subscribe();this.refresh();}this._animate();
  }
  disconnectedCallback(){
    this._mounted=false;clearInterval(this._timer);clearInterval(this._pendingTimer);cancelAnimationFrame(this._raf);
    if(this._downloadUnsubscribe){this._downloadUnsubscribe();this._downloadUnsubscribe=null;}
    if(this._resizeObserver){this._resizeObserver.disconnect();this._resizeObserver=null;}
    if(this._visibilityHandler)document.removeEventListener("visibilitychange",this._visibilityHandler);
    if(this._storageThemeHandler)window.removeEventListener("storage",this._storageThemeHandler);
    if(this._localThemeHandler)window.removeEventListener("aura-theme-preference",this._localThemeHandler);
    this._teardownSubscription();this._browserSerial++;this._monitorSerial++;this._coverToken++;
    clearTimeout(this._volumeTimer);clearTimeout(this._eqSaveTimer);
    if(this._eqEditPending)this._saveAudioSettings();
    const audio=this.$("audio");if(audio){audio.pause();audio.removeAttribute("src");}
    this._disposeAudioGraphs();
  }
  _disposeAudioGraphs(){
    const monitor=this.$("monitorAudio");if(monitor){monitor.pause();monitor.removeAttribute("src");monitor.load();}
    for(const ctx of [this.audioCtx,this.monitorCtx])if(ctx)ctx.close().catch(()=>{});
    this.audioCtx=null;this.audioSource=null;this.analyser=null;this.filters=[];
    this.monitorCtx=null;this.monitorSource=null;this.monitorAnalyser=null;this.monitorGain=null;
    this.monitorTrackId="";this._monitorLoading="";this._monitorBlocked=false;this._monitorSerial++;
  }
  $(id){return this.shadowRoot.getElementById(id);}
  async api(type, data={}){
    if(!this._hass)throw new Error("Chưa kết nối Home Assistant");
    return this._hass.callWS({type:`media_player_cloud/${type}`,...(this._config.entry_id?{entry_id:this._config.entry_id}:{}),...data});
  }
  async command(action,data={}){return this.api("command",{action,data});}
  _teardownSubscription(){
    this._subscriptionGeneration=(this._subscriptionGeneration||0)+1;
    const unsub=this._unsubscribe;this._unsubscribe=null;this._subscribePending=false;
    if(typeof unsub==="function")unsub();
  }
  async _subscribe(){
    if(!this._hass?.connection||this._subscribePending||this._unsubscribe)return;
    this._subscribePending=true;
    const conn=this._hass.connection;
    const generation=this._subscriptionGeneration||0;
    try{
      const unsubscribe=await conn.subscribeMessage(
        status=>{if(this._mounted && conn===this._hass?.connection)this._receiveStatus(status);},
        {type:"media_player_cloud/subscribe",...(this._config.entry_id?{entry_id:this._config.entry_id}:{})});
      if(!this._mounted||conn!==this._hass?.connection||generation!==this._subscriptionGeneration){unsubscribe();return;}
      this._unsubscribe=unsubscribe;
    }catch(e){this._toast(`Không đăng ký được cập nhật thời gian thực: ${this.message(e)}`,true);}
    finally{this._subscribePending=false;}
  }
  async refresh(includeList=true){
    if(!this._hass || this._statusRequested)return;
    this._statusRequested=true;
    try{
      const status=await this.api("status");
      this._receiveStatus(status,includeList);
      this.err="";
    }catch(e){this.err=this.message(e);this._showError(this.err);}
    finally{this._statusRequested=false;}
  }
  _receiveStatus(s, forceList=false){
    if(!s||!this._mounted)return;
    const first=!this.backend;
    if(!first&&Number(s.revision)<Number(this._sessionRevision))return;
    const catalogChanged=first||s.catalog_revision!==this._catalogRevision;
    this.backend=s;this.sources=s.sources||[];this.outputs=s.outputs||[];this.folders=s.folders||[];
    this._catalogRevision=s.catalog_revision;
    if(!this._selectionDirty){
      this.selectedOutputs=[...(s.requested_outputs||s.selected_outputs||[])];
      this.output=this.selectedOutputs.length?"speakers":"browser";
      this.grouped=!!(s.requested_grouped??s.grouped);
    }
    const oldTrack=this.current?.id;
    const oldCover=this.current?.cover_url||"";
    this.current=s.current_track||null;
    this.lastPlayed=s.last_played_track||null;
    if(this.current?.id&&(first||oldTrack!==this.current.id))this._pendingFocusTrackId=this.current.id;
    const coverChanged=oldCover!==(this.current?.cover_url||"");
    if(coverChanged&&this.current){
      // Status push can deliver artwork before the next library-page fetch.
      const item=this.tracks.find(t=>t.id===this.current.id);
      if(item){item.cover_url=this.current.cover_url;item.cover_source=this.current.cover_source;}
    }
    this._pendingPlay=s.pending_play||null;
    this._renderPendingPlay();
    this._receiveAudioSettings(s.audio_settings);
    this.isPlaying=!!s.playing;this.shuffle=!!s.shuffle;this.repeat=s.repeat||"off";
    this._sessionMode=s.playback_mode||"browser";
    const sessionChanged=first||this._sessionRevision!==s.revision;
    this._sessionRevision=s.revision;
    this._drawStatus(catalogChanged);
    if(oldTrack!==this.current?.id||coverChanged)this._drawTracks();
    if(oldTrack!==this.current?.id||coverChanged||sessionChanged)this._updatePlayback();
    if(this._pendingFocusTrackId)this._focusCurrentTrack();
    this._updatePlaybackTime();
    if(catalogChanged||forceList)this.loadLibrary(true);
    // A browser session is a shared transport; each browser streams its own copy.
    this._syncBrowserAudio(s);
    this._syncMonitorAudio(s);
    this._updateOutputVolume();
    if(s.playback_error&&!this._lastPlaybackErrorShown){this._lastPlaybackErrorShown=s.playback_error;this._toast("Một số loa gặp lỗi: "+s.playback_error,true);}
    if(!s.playback_error)this._lastPlaybackErrorShown="";
  }
  async loadLibrary(reset=false,direction="next"){
    if(this.loading)return;
    const focusId=reset?(this._pendingFocusTrackId||this.current?.id||this.lastPlayed?.id||""):"";
    if(reset){this.offset=0;this.pageStart=0;this.tracks=[];}
    if(direction==="previous"&&this.pageStart===0)return;
    const requestOffset=direction==="previous"?Math.max(0,this.pageStart-this.limit):this.offset;
    this.loading=true;this._drawTracks();
    try{
      const result=await this.api("library",{source_id:this.source,folder:this.folder,q:this.q,
        favorites:this.favorites,offset:requestOffset,limit:this.limit,focus_track_id:focusId});
      this.total=result.total||0;
      const actualOffset=Number(result.offset??requestOffset);
      if(reset){this.tracks=result.items;this.pageStart=actualOffset;this.offset=actualOffset+result.items.length;}
      else if(direction==="previous"){
        this._scrollRestoreHeight=this.$("tracklist").scrollHeight;
        this.tracks=[...result.items,...this.tracks];this.pageStart=actualOffset;
      }else{this.tracks=[...this.tracks,...result.items];this.offset=actualOffset+result.items.length;}
    }catch(e){this._toast(this.message(e),true);}
    finally{
      this.loading=false;this._drawTracks();
      if(focusId)this._focusCurrentTrack();
    }
  }
  _focusCurrentTrack(){
    if(this.tab!=="library")return false;
    const id=this._pendingFocusTrackId||this.current?.id;
    if(!id)return false;
    const list=this.$("tracklist");
    const item=Array.from(list?.querySelectorAll(".songrow")||[]).find(el=>el.dataset.track===id);
    if(!item||!list?.clientHeight)return false;
    const listRect=list.getBoundingClientRect(),rowRect=item.getBoundingClientRect();
    list.scrollTop+=rowRect.top-listRect.top-list.clientHeight*.32+rowRect.height*.5;
    this._pendingFocusTrackId="";
    return true;
  }
  message(e){return String(e?.message||e||"Không rõ lỗi").replace(/^.*?\[.*?\]:\s*/,"");}
  _toast(msg,bad=false){const el=this.$("toast");if(!el)return;el.textContent=msg;el.style.color=bad?"#ffaaaa":"#f8d67b";clearTimeout(this._toastTimeout);this._toastTimeout=setTimeout(()=>{if(el)el.textContent="";},6000);}
  _showError(msg){this._toast(msg,true);}
  _themeStorageKey(){return `aura-player-cloud:theme:${this._config.entry_id||"default"}`;}
  _savedTheme(){try{const value=window.localStorage.getItem(this._themeStorageKey());return AURA_THEMES[value]?value:null;}catch{return null;}}
  _themeChoice(){return this._savedTheme()||(AURA_THEMES[this._config.theme]?this._config.theme:"gold");}
  _setTheme(theme,save=false){
    if(!AURA_THEMES[theme])theme="gold";
    this.theme=theme;this._vizPalette=AURA_THEMES[theme];
    const card=this.$("card");if(card)card.dataset.theme=theme;
    const menu=this.$("thememenu");
    if(menu){menu.querySelectorAll("[data-theme-option]").forEach(el=>el.setAttribute("aria-pressed",String(el.dataset.themeOption===theme)));}
    const trigger=this.$("themetrigger");if(trigger)trigger.title=`Chủ đề: ${AURA_THEMES[theme].name}`;
    if(save){try{window.localStorage.setItem(this._themeStorageKey(),theme);}catch{/* Preferences work in restricted storage too. */}
      window.dispatchEvent(new CustomEvent("aura-theme-preference",{detail:{key:this._themeStorageKey(),theme}}));
      this._toast(`Đã chọn theme ${AURA_THEMES[theme].name}`);
    }
  }
  _drawThemes(){return Object.entries(AURA_THEMES).map(([id,p])=>`<button type="button" class="theme-option" data-theme-option="${id}" aria-pressed="false" title="${escapeHTML(p.name)}"><span class="theme-sample" style="--swatch-bg:${p.bg};--swatch-bg2:${p.panel1};--swatch-accent:${p.accent};--swatch-second:${p.secondary};--swatch-ring:${p.panel2};--swatch-line:${p.border}"><i></i><b></b></span><span class="theme-name">${escapeHTML(p.name)}</span><span class="theme-description">${escapeHTML(p.desc)}</span></button>`).join("");}
  _renderStatic(){
    this.shadowRoot.innerHTML=`<style>${AURA_STYLES}</style>
      <div class="aura" id="card">
        <header class="topbar"><div class="brand"><div class="logo" aria-hidden="true">♫</div><div><div><span class="brand-name">AURA</span><span class="brand-tag">PLAYER</span></div><div class="subtitle">CLOUD + NAS · HI-FI EXPERIENCE</div></div></div>
        <div class="topright"><span class="pill" id="connection"><i class="statusdot"></i><span>Cloud Library</span></span>
          <div class="output-picker" id="outputpicker"><button type="button" class="select output-trigger" id="outputtrigger" data-action="toggle-outputs" aria-expanded="false" aria-label="Chọn một hoặc nhiều loa"><span id="output-label">◉ Trình duyệt · EQ</span><span>⌄</span></button>
          <div class="output-menu" id="outputmenu" hidden><h4>CHỌN THIẾT BỊ PHÁT</h4><label class="output-item"><input id="browser-output" type="checkbox" checked><span>◉ Phát trên trình duyệt</span></label><div id="outputlist" class="output-list"></div><label class="output-item group-opt"><input id="grouped-output" type="checkbox"><span>Đồng bộ nhóm multiroom (nếu hỗ trợ)</span></label><p class="output-hint">Chọn loa, rồi nhấn ▶ để chuyển nguồn phát. Cast/DLNA khác hãng không bảo đảm đồng bộ từng nhịp.</p></div></div>
          <div class="theme-picker" id="themepicker"><button type="button" class="smallbtn theme-trigger" id="themetrigger" data-action="toggle-themes" aria-label="Chọn theme giao diện" title="Đổi theme" aria-expanded="false"><svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r="1"/><circle cx="17.5" cy="10.5" r="1"/><circle cx="8.5" cy="7.5" r="1"/><circle cx="6.5" cy="12.5" r="1"/><path d="M12 22a10 10 0 1 1 10-10c0 1.3-1 2.5-2.4 2.5h-2.1a2 2 0 0 0-2 2 2 2 0 0 1-2 2h-1.4A2.2 2.2 0 0 0 10 21a2.1 2.1 0 0 0 2 1Z"/></svg></button><div class="theme-menu" id="thememenu" hidden><h4>GIAO DIỆN AURA PLAYER</h4><p>Chọn màu sắc yêu thích. Lựa chọn được lưu trên trình duyệt này.</p><div class="theme-options">${this._drawThemes()}</div></div></div>
          <button class="smallbtn" data-action="refresh" title="Làm mới dữ liệu">⟳</button></div></header>
        <div class="grid"><section class="glass stage">
          <div class="artwork-zone">
          <div class="artwork-backdrop" id="artworkBackdrop" aria-hidden="true"></div>
          <div class="artwork-shade" id="artworkShade" aria-hidden="true"></div>
          <div class="cover-stage"><div class="halo"></div><div id="vinyl" class="vinyl"><div id="art" class="fallback-cover">♫</div><div class="spindle"></div></div></div>
          <div class="songinfo"><div style="min-width:0"><div class="eyebrow" id="badge">AURA CLOUD MUSIC</div><div id="songtitle" class="songtitle">Không có bài hát</div><div id="artist" class="artist">Thêm nguồn nhạc để bắt đầu</div></div><button class="iconbtn" data-action="favorite" id="favorite" title="Yêu thích">♡</button></div>
          </div>
          <div class="visual" id="visualWrap"><div class="flex vhead"><span id="vizcaption">✦ SÓNG ÂM THỜI GIAN THỰC</span><button type="button" class="viz-live-toggle" id="vizunlock" data-action="viz-live" hidden>Bật sóng realtime</button><select class="select" id="viz" title="Chọn trong 20 hiệu ứng sóng âm"><optgroup label="10 mẫu AURA cổ điển">${AURA_VIZ.slice(0,10).map((n,i)=>`<option value="${i}">${String(i+1).padStart(2,"0")}. ${escapeHTML(n)}</option>`).join("")}</optgroup><optgroup label="10 mẫu AURA mới · Modern">${AURA_VIZ.slice(10).map((n,i)=>`<option value="${i+10}">${String(i+11).padStart(2,"0")}. ${escapeHTML(n)}</option>`).join("")}</optgroup></select></div><canvas id="canvas" aria-label="Hiệu ứng âm nhạc"></canvas></div>
          <div class="speaker-wait" id="speakerWait" hidden role="status"><span id="speakerWaitText"></span><button type="button" class="mini" data-action="cancel-speaker-wait">Hủy chờ</button></div>
          <div class="progress"><input id="seek" class="seek" type="range" min="0" max="100" step="0.1" value="0" aria-label="Tua bài hát"><div class="time"><span id="time">0:00</span><span id="duration">--:--</span></div></div>
          <div class="transport"><button class="iconbtn" id="shuffle" data-action="shuffle" title="Trộn bài">⤨</button><button class="iconbtn" data-action="previous" title="Bài trước">⏮</button><button class="iconbtn" data-action="rewind" title="Lùi 10 giây">↶</button><button id="play" class="primary" data-action="toggle" title="Phát / tạm dừng">▶</button><button class="iconbtn" data-action="stop" title="Dừng phát trên tất cả loa đã chọn">■</button><button class="iconbtn" data-action="forward" title="Tới 10 giây">↷</button><button class="iconbtn" data-action="next" title="Bài tiếp">⏭</button><button class="iconbtn" id="repeat" data-action="repeat" title="Lặp lại">⇄</button></div>
          <div class="soundbar"><div class="volume"><button type="button" class="volume-btn" id="mute" data-action="mute" title="Tắt / bật âm thanh" aria-label="Mute">◖))</button><input id="volume" type="range" min="0" max="100" value="85" aria-label="Âm lượng"><span class="smallmeta" id="volumeValue">85%</span></div><div class="speed">Tốc độ <select class="select" id="speed"><option value="0.5">0.5x</option><option value="0.75">0.75x</option><option value="1" selected>1.0x</option><option value="1.25">1.25x</option><option value="1.5">1.5x</option><option value="2">2.0x</option></select></div></div>
          <button id="unlock" class="unlock-audio" data-action="unlock" hidden>▶ Bật âm thanh trên thiết bị này</button><audio id="audio" preload="none" crossorigin="anonymous"></audio><audio id="monitorAudio" preload="none" crossorigin="anonymous"></audio>
        </section><aside class="glass sidebar"><nav class="tabs" aria-label="Bảng điều khiển"><button class="tab on" data-tab="library">Danh sách</button><button class="tab" data-tab="sources">Nguồn nhạc</button><button class="tab" data-tab="lyrics">Lời nhạc</button><button class="tab" data-tab="eq">Equalizer</button></nav>
        <section class="panel" id="panel-library"><div class="bar"><input id="search" class="field" placeholder="Tìm bài hát, nghệ sĩ..." aria-label="Tìm nhạc"><button class="btn gold" data-action="add">＋ Nguồn</button></div>
          <div class="bar"><select id="source" class="select" style="flex:1;min-width:0"><option value="">Tất cả nguồn</option></select><select id="folder" class="select" style="flex:1;min-width:0"><option value="">Tất cả thư mục</option></select></div>
          <div class="bar"><button class="filter active" data-action="all">Tất cả</button><button class="filter" data-action="favorites">♡ Yêu thích</button><span class="smallmeta" id="count" style="margin-left:auto">0 bài hát</span></div>
          <div class="download-head"><span id="downloadCount">Tải xuống · 0</span><button type="button" class="mini" data-action="toggle-downloads" id="toggleDownloads">Hàng chờ ⌄</button></div>
          <section class="download-panel" id="downloadPanel" hidden aria-label="Tiến trình tải bài hát"><div class="download-head"><span>HÀNG CHỜ TẢI NHẠC</span><button type="button" class="mini" data-action="download-folder">Chọn thư mục</button><button type="button" class="mini" data-action="clear-downloads">Dọn lịch sử</button></div><div id="downloadItems"></div></section>
          <button id="loadprevious" class="mini" data-action="previous-page" style="width:100%;margin-bottom:6px" hidden>↑ Hiển thị các bài trước</button><div id="tracklist" class="tracklist" role="list"><div class="empty">Đang tải thư viện…</div></div><button id="loadmore" class="btn" data-action="more" style="width:100%;margin-top:9px" hidden>Hiển thị thêm</button></section>
        <section class="panel" id="panel-sources" hidden><div class="source-head"><b class="panel-label">QUẢN LÝ NGUỒN NHẠC</b><button class="btn gold" data-action="add">＋ Thêm</button></div><div id="sourcelist" class="sourcelist"></div></section>
        <section class="panel" id="panel-lyrics" hidden><div class="lyric-empty">♪<div style="font-size:14px;color:#eee;margin:12px 0 6px">Lời bài hát</div>Thư viện cloud hiện đọc tên tệp và thư mục.<br>Đồng bộ lời LRC chưa được hỗ trợ trong bản này.</div></section>
        <section class="panel" id="panel-eq" hidden><div class="source-head"><b class="panel-label">EQUALIZER · 5 BAND</b><button class="mini" data-action="reset-eq">Đặt lại 0 dB</button></div>
          <div class="eq-presets">${Object.entries({flat:"Chuẩn",bass:"Bass",vocal:"Giọng hát",warm:"Ấm áp",cinema:"Rạp phim",rock:"Rock",jazz:"Jazz"}).map(([id,text])=>`<button type="button" data-preset="${id}" aria-pressed="false">${text}</button>`).join("")}</div>
          <div class="eq-mode"><span>Đang sử dụng</span><strong id="eq-active-name" aria-live="polite">Chuẩn</strong></div>
          <div class="eq-grid">${AURA_EQ_FREQS.map((f,i)=>`<div class="eq-band"><span id="gain-${i}" class="eq-val">0 dB</span><input type="range" min="-12" max="12" step="1" value="0" data-eq="${i}" aria-label="EQ ${f} Hz"><span class="eq-freq">${f>=1000?`${f/1000}k`:f}Hz</span></div>`).join("")}</div>
          <div class="studio"><div class="studioitem"><span>Tiền khuếch đại</span><input type="range" min="-12" max="6" step="1" value="0" id="preamp" aria-label="Preamp"><output id="preamp-value">0 dB</output></div><div class="studioitem"><span>Cân bằng L/R</span><input type="range" min="-100" max="100" step="5" value="0" id="balance" aria-label="Stereo balance"><output id="balance-value">C</output></div><div class="studioitem"><span>Nén âm thanh</span><input id="compressor" type="checkbox" aria-label="Dynamic compressor"><span style="width:auto;color:var(--au-muted)">Dynamics compressor</span></div></div>
          <p class="notice"><strong>EQ thực:</strong> áp dụng khi phát trên trình duyệt qua Web Audio API. Khi chọn Cast, DLNA hoặc TV, âm thanh được chuyển trực tiếp sang loa, không xử lý EQ trong trình duyệt.</p>
        </section></aside></div>
        <div class="bottomline"><span>♫ AURA PLAYER · v${AURA_VERSION} · CLOUD + LOCAL / NAS</span><span id="toast" role="status"></span></div>
        <div id="modalback" class="modal-back" hidden><div class="modal" role="dialog" aria-modal="true" aria-labelledby="modaltitle"><h3 id="modaltitle">Thêm nguồn nhạc</h3><p>Thư mục con sẽ tự tạo playlist. Nguồn NAS và Home Assistant phát tại chỗ mà không sao chép nhạc.</p>
          <form id="sourceform"><label class="formitem">Tên nguồn<input required maxlength="100" name="name" placeholder="Ví dụ: Nhạc Lossless"></label>
          <label class="formitem">Dịch vụ<select name="kind" id="provider"><option value="google_drive">Google Drive · Thư mục công khai</option><option value="onedrive">OneDrive · Microsoft Graph</option><option value="local">Thư mục Home Assistant (/media)</option><option value="nas">NAS đã kết nối vào HA (SMB/NFS)</option></select></label>
          <label class="formitem"><span id="sourceLocationLabel">Link thư mục chia sẻ</span><input required type="url" name="url" id="sourceLocation" placeholder="https://..."></label>
          <label class="formitem" id="mediaRootField" hidden>Chọn thư mục Media đã cấu hình<select id="mediaRootSelect"><option value="">— Điền đường dẫn hoặc chọn thư mục bên dưới —</option></select></label>
          <details id="keyField" style="margin:0 0 8px"><summary style="font-size:12px;color:#a2a2b3;cursor:pointer">Nâng cao: Google Drive API key (tùy chọn)</summary><label class="formitem">API key<input name="api_key" type="password" autocomplete="off" placeholder="Để trống nếu dùng link public"></label></details>
          <label class="formitem" id="tokenField" hidden>Microsoft Graph access token (Files.Read)<input name="access_token" type="password" autocomplete="off" placeholder="Bearer access token"></label>
          <label class="formitem">Quét lại sau (phút)<input name="scan_minutes" type="number" min="5" max="1440" value="30" required></label>
          <div class="modal-help" id="providerhelp">Chỉ cần dán link thư mục đã chia sẻ “Bất kỳ ai có đường liên kết → Người xem”. Không cần API key; cách đọc công khai phụ thuộc trang chia sẻ của Google.</div>
          <div class="modal-actions"><button type="button" class="btn" data-action="close-modal">Hủy</button><button type="submit" id="savesource" class="btn gold">Lưu nguồn</button></div></form>
        </div></div>
      </div>`;
    this._setTheme(this._themeChoice());
    this._applyResponsiveLayout(this.getBoundingClientRect().width);
    this.$("viz").value=String(this.viz);
    this._drawEQ();
    this._bindEvents();this._drawStatus();this._drawTracks();this._updatePlayback();
    this._renderPendingPlay();this._renderDownloadQueue();
  }
  _bindEvents(){
    const root=this.shadowRoot;
    if(!this._eventsBound){
      this._eventsBound=true;
      root.addEventListener("click",e=>this._handleClick(e));
      root.addEventListener("change",e=>this._handleChange(e));
      root.addEventListener("input",e=>this._handleInput(e));
      root.addEventListener("error", e => {
        const img=e.target;
        if(img?.tagName!=="IMG" || !img.classList.contains("thumbnail"))return;
        const fallback=img.dataset.defaultCover;
        if(fallback && img.getAttribute("src")!==fallback)img.src=fallback;
        else img.replaceWith(document.createTextNode("♫"));
      },true);
      root.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.matches("[data-track]")){e.preventDefault();this._playTrack(this.tracks.find(t=>t.id===e.target.dataset.track));}});
    }
    this.$("sourceform").addEventListener("submit",e=>{e.preventDefault();this._saveSource(e.currentTarget);});
    const audio=this.$("audio");audio.volume=Number(this.$("volume").value)/100;
    this.$("monitorAudio").addEventListener("loadedmetadata",()=>this._resyncMonitorPosition());
    this.$("monitorAudio").addEventListener("error",()=>{this._monitorBlocked=true;this._renderVisualizerStatus();});
    audio.addEventListener("timeupdate",()=>this._updatePlaybackTime());audio.addEventListener("loadedmetadata",()=>this._updatePlaybackTime());
    audio.addEventListener("ended",()=>this._onEnded());
    audio.addEventListener("error",()=>this._toast("Không phát được nguồn cloud. Kiểm tra quyền, định dạng hoặc đường truyền.",true));
    audio.addEventListener("playing",()=>{this._needsAudioUnlock=false;this._renderUnlock();});
    audio.addEventListener("pause",()=>{this._updatePlaybackTime();});
    audio.addEventListener("canplay",()=>this._resyncBrowserPosition());
  }
  _drawStatus(catalogChanged=true){
    if(!this._mounted)return;
    const total=this.backend?.total_tracks??this.total;
    const con=this.$("connection");if(con)con.lastElementChild.textContent=`${total} bài · ${this.sources.length} nguồn`;
    this._drawOutputs();
    if(!catalogChanged)return;
    this.$("source").innerHTML=`<option value="">Tất cả nguồn</option>`+this.sources.map(s=>`<option value="${escapeHTML(s.id)}">${escapeHTML(s.name)}</option>`).join("");this.$("source").value=this.source;
    const fs=this.folders.filter(f=>!this.source||f.source_id===this.source);
    this.$("folder").innerHTML=`<option value="">Tất cả folder / playlist</option>`+fs.map(f=>`<option value="${escapeHTML(f.path)}">♫ ${escapeHTML(f.path)}</option>`).join("");this.$("folder").value=this.folder;
    this.$("sourcelist").innerHTML=this.sources.length?this.sources.map(s=>{
      const status=s.syncing?"spinning":s.status==="ok"?"ok":s.status==="error"?"warn":"smallmeta";
      const state=s.syncing?"Đang đồng bộ...":s.status==="ok"?"Đã đồng bộ":s.status==="error"?"Không truy cập được":"Chờ quét";
      return `<article class="sourcebox"><div class="srow"><div style="min-width:0"><div class="sname">${escapeHTML(s.name)}</div><div class="source-kind">${({google_drive:"GOOGLE DRIVE",onedrive:"ONEDRIVE",local:"HOME ASSISTANT",nas:"NAS · SMB/NFS"}[s.kind]||s.kind.toUpperCase())} · ${s.track_count} bài</div></div><span class="${status}" style="font-size:10px;white-space:nowrap">● ${state}</span></div>
      <div class="source-note">Lần quét: ${dateText(s.last_scan)} · Thay đổi: ${s.changes||0} bài</div>${s.error?`<div class="source-note warn"><strong>${escapeHTML(s.error_code)}:</strong> ${escapeHTML(s.error)}</div>`:""}
      <div class="sactions"><button class="mini" data-source="${s.id}" data-saction="rescan">⟳ Quét lại</button><button class="mini" data-source="${s.id}" data-saction="edit">✎ Sửa</button><button class="mini" data-source="${s.id}" data-saction="open">♫ Xem nhạc</button><button class="mini" data-source="${s.id}" data-saction="delete" style="color:#ffb3b3">✕ Xóa</button></div></article>`;
    }).join(""):`<div class="empty">Chưa có nguồn nhạc.<br>Thêm Google Drive, OneDrive, thư mục HA hoặc NAS để bắt đầu.</div>`;
    this._updatePlayback();
  }
  _drawOutputs(){
    const picker=this.$("outputpicker");if(!picker)return;
    const selected=this.selectedOutputs;
    const names=selected.map(id=>this.outputs.find(o=>o.entity_id===id)?.name||id);
    this.$("output-label").textContent=names.length===0?"◉ Trình duyệt · EQ":names.length===1?`◉ ${names[0]}`:`◉ ${names.length} loa được chọn`;
    const list=this.$("outputlist");
    const signature=this.outputs.map(o=>`${o.entity_id}:${o.state}:${o.name}`).join("|");
    if(list.dataset.signature!==signature){
      list.innerHTML=this.outputs.map(o=>`<label class="output-item"><input type="checkbox" data-speaker="${escapeHTML(o.entity_id)}"><span title="${escapeHTML(o.entity_id)}">${escapeHTML(o.name)}</span><span class="output-state">${escapeHTML(o.state)}</span></label>`).join("")||`<div class="empty" style="padding:7px">Chưa cấu hình loa tại Settings → Integrations.</div>`;
      list.dataset.signature=signature;
    }
    for(const checkbox of list.querySelectorAll("[data-speaker]"))checkbox.checked=selected.includes(checkbox.dataset.speaker);
    this.$("browser-output").checked=selected.length===0;
    this.$("grouped-output").disabled=selected.length<2;
    this.$("grouped-output").checked=this.grouped&&selected.length>=2;
  }
  _drawTracks(){
    if(!this._mounted)return;
    const oldScrollTop=this.$("tracklist").scrollTop;
    this.$("count").textContent=`${this.total} bài hát`;
    this.$("tracklist").innerHTML=this.tracks.length?this.tracks.map(t=>{
      const playing=this.current?.id===t.id;
      return `<div class="songrow ${playing?"now":""}" role="listitem" data-track="${escapeHTML(t.id)}" tabindex="0" title="Phát ${escapeHTML(t.title)}"><div class="trackmain"><div class="thumbnail"><img loading="lazy" class="thumbnail" src="${escapeHTML(t.cover_url||auraDefaultCover(t))}" data-default-cover="${escapeHTML(auraDefaultCover(t))}" alt="Bìa ${escapeHTML(t.title)}"></div><div class="tracktext"><div class="trackname">${escapeHTML(t.title)}</div><div class="trackartist">${escapeHTML(t.artist)} · ${escapeHTML(t.folder||"Thư mục gốc")}</div></div></div><div class="songactions"><button class="download" data-download="${escapeHTML(t.id)}" title="Tải về: ${escapeHTML(t.name||t.title)}" aria-label="Download ${escapeHTML(t.title)}">⤓</button><button class="favorite ${t.favorite?"on":""}" data-fav="${escapeHTML(t.id)}" title="Yêu thích">${t.favorite?"♥":"♡"}</button></div></div>`;
    }).join(""):this.loading?`<div class="empty">Đang tải thư viện…</div>`:`<div class="empty">${this.sources.length?"Không có bài hát phù hợp trong bộ lọc.":"Chưa có nguồn nhạc. Nhấn + Nguồn để thêm."}</div>`;
    this.$("tracklist").scrollTop=oldScrollTop;
    if(this._scrollRestoreHeight!==undefined){
      this.$("tracklist").scrollTop+=this.$("tracklist").scrollHeight-this._scrollRestoreHeight;
      this._scrollRestoreHeight=undefined;
    }
    this.$("loadprevious").hidden=!!this.loading||this.pageStart<=0;
    this.$("loadmore").hidden=!!this.loading||this.offset>=this.total;
    this.shadowRoot.querySelectorAll(".filter").forEach(el=>el.classList.toggle("active",el.dataset.action===(this.favorites?"favorites":"all")));
  }
  _setCoverArt(track){
    const tid=track?.id||"";
    const fallback=auraDefaultCover(track);
    const real=String(track?.cover_url||"");
    const identity=`${tid}|${real}`;
    if(identity===this._coverIdentity)return;
    this._coverIdentity=identity;
    const token=++this._coverToken;
    const backdrop=this.$("artworkBackdrop"),shade=this.$("artworkShade");
    const currentArt=this.$("art");
    if(!currentArt)return;

    // Immediately replace the previous track's artwork with a local cover.
    // This path uses no await, no media fetch, and no internet request.
    const placeholder=document.createElement("img");
    placeholder.id="art";placeholder.alt="Ảnh nền AURA Player";
    placeholder.dataset.art=fallback;placeholder.dataset.kind="default";
    placeholder.decoding="async";
    placeholder.addEventListener("error",()=>{
      if(this.$("art")!==placeholder || this._coverToken!==token)return;
      const plain=document.createElement("div");
      plain.id="art";plain.className="fallback-cover";plain.textContent="♫";
      placeholder.replaceWith(plain);
      backdrop?.classList.remove("visible");shade?.classList.remove("visible");
    },{once:true});
    currentArt.replaceWith(placeholder);
    placeholder.src=fallback;
    if(backdrop){backdrop.style.backgroundImage=`url(${JSON.stringify(fallback)})`;backdrop.dataset.art=fallback;backdrop.classList.add("visible");}
    shade?.classList.add("visible");

    if(!real || this._failedCoverUrls.has(real))return;
    // Preload the candidate off-DOM. Only an image that has actually decoded
    // may replace the local default; stale requests are cancelled by token.
    const candidate=new Image();
    candidate.decoding="async";
    candidate.onload=async()=>{
      try{if(typeof candidate.decode==="function")await candidate.decode();}catch{return;}
      if(this._coverToken!==token || this.current?.id!==tid || this.current?.cover_url!==real)return;
      if(!candidate.naturalWidth || !candidate.naturalHeight)return;
      const active=this.$("art");
      if(!active)return;
      const image=document.createElement("img");
      image.id="art";image.alt=`Cover ${track?.title||""}`;
      image.dataset.art=real;image.dataset.kind="verified";
      image.decoding="async";
      image.addEventListener("error",()=>{
        if(this._coverToken!==token || this.$("art")!==image)return;
        this._failedCoverUrls.add(real);
        this._coverIdentity="";
        this._setCoverArt(this.current);
      },{once:true});
      active.replaceWith(image);
      image.src=real;
      if(backdrop){backdrop.style.backgroundImage=`url(${JSON.stringify(real)})`;backdrop.dataset.art=real;backdrop.classList.add("visible");}
      shade?.classList.add("visible");
    };
    candidate.onerror=()=>{
      if(this._coverToken===token)this._failedCoverUrls.add(real);
    };
    candidate.src=real;
  }
  _updatePlayback(){
    if(!this._mounted)return;const t=this.current;
    this.$("songtitle").textContent=t?.title||"Chưa chọn bài nhạc";this.$("artist").textContent=t?.artist||"Chọn bài từ thư viện";
    this.$("badge").textContent=t?(this._sessionMode==="browser"?"BROWSER · HI-FI EQ":`CLOUD · ${this.backend?.selected_outputs?.length||1} LOA`):"AURA CLOUD MUSIC";
    // Never await an image fetch before updating playback or sending a play command.
    this._setCoverArt(t);
    this.$("vinyl").classList.toggle("playing",this.isPlaying);
    this.$("play").textContent=this.isPlaying?"Ⅱ":"▶";this.$("favorite").textContent=t?.favorite?"♥":"♡";
    this.$("favorite").classList.toggle("active",!!t?.favorite);
    this._renderVisualizerStatus();
    this.$("speed").disabled=this._sessionMode!=="browser";
    this.$("shuffle").classList.toggle("active",this.shuffle);
    const repeatButton=this.$("repeat");repeatButton.classList.toggle("active",this.repeat!=="off");
    repeatButton.textContent={off:"⇄",one:"↺₁",all:"⇄∞"}[this.repeat]||"⇄";
    repeatButton.setAttribute("aria-label",{off:"Lặp: Tắt",one:"Lặp: Một bài",all:"Lặp: Tất cả"}[this.repeat]||"Lặp: Tắt");
    repeatButton.title={off:"Lặp: Tắt · nhấn để lặp một bài",one:"Lặp: 1 bài · nhấn để lặp tất cả",all:"Lặp: Tất cả · nhấn để tắt"}[this.repeat];
  }
  _updateOutputVolume(){
    if(!this._mounted)return;
    const slider=this.$("volume");
    if(!slider || Date.now()<this._volumePendingUntil || slider.matches(":active"))return;
    let level=null,muted=false;
    if(this.selectedOutputs.length){
      const levels=this.selectedOutputs.map(id=>{
        const h=this._hass?.states?.[id]?.attributes?.volume_level;
        return typeof h==="number"&&Number.isFinite(h)?h:
          this.outputs.find(o=>o.entity_id===id)?.volume_level;
      }).filter(v=>typeof v==="number"&&Number.isFinite(v));
      if(levels.length)level=levels.reduce((a,b)=>a+b,0)/levels.length;
      const flags=this.selectedOutputs.map(id=>this._hass?.states?.[id]?.attributes?.is_volume_muted);
      muted=flags.length>0&&flags.every(v=>v===true);
    }else{
      level=Number(this.backend?.browser_volume??0.85);
      muted=!!this.backend?.browser_muted;
      const audio=this.$("audio");if(audio){audio.volume=Math.max(0,Math.min(1,level));audio.muted=muted;}
    }
    if(level!==null&&Number.isFinite(level)){
      const percent=Math.round(Math.min(1,Math.max(0,level))*100);
      if(Number(slider.value)!==percent)this._volumeSentKey="";
      slider.value=percent;this.$("volumeValue").textContent=percent+"%";
    }
    this.$("mute").classList.toggle("on",muted);
    this.$("mute").textContent=muted?"◖×":"◖))";
    this.$("mute").title=muted?"Bật âm thanh":"Tắt âm thanh";
  }
  _scheduleVolumeSend(immediate=false){
    clearTimeout(this._volumeTimer);
    this._volumePendingUntil=Date.now()+900;
    if(immediate){this._sendVolume();return;}
    this._volumeTimer=setTimeout(()=>this._sendVolume(),160);
  }
  async _sendVolume(){
    clearTimeout(this._volumeTimer);this._volumeTimer=null;
    const level=Math.max(0,Math.min(1,Number(this.$("volume").value)/100));
    const outputs=[...this.selectedOutputs];
    const key=`${level}:${outputs.join(",")}`;
    if(this._volumeSentKey===key)return;
    this._volumeSentKey=key;
    try{
      await this.command("control",{control:"volume",value:level,outputs});
      this._volumePendingUntil=Date.now()+350;
    }catch(e){
      this._volumeSentKey="";this._volumePendingUntil=0;
      this._toast("Volume: "+this.message(e),true);
      this._updateOutputVolume();
    }
  }
  async _toggleMute(){
    const outputs=[...this.selectedOutputs];
    const old=this.$("mute").classList.contains("on");
    const next=!old;
    this.$("mute").classList.toggle("on",next);
    this.$("mute").textContent=next?"◖×":"◖))";
    if(!outputs.length)this.$("audio").muted=next;
    this._volumePendingUntil=Date.now()+900;
    try{await this.command("control",{control:"mute",value:next,outputs});}
    catch(e){this._toast("Mute: "+this.message(e),true);this._volumePendingUntil=0;this._updateOutputVolume();}
  }
  _updatePlaybackTime(){
    if(!this._mounted)return;
    let cur=0,dur=0;
    if(this._sessionMode==="browser"){
      const audio=this.$("audio");cur=audio.currentTime||this.backend?.position||0;dur=audio.duration||0;
    }else{
      const output=this.backend?.selected_outputs?.[0]||this.selectedOutputs[0];
      const out=this._hass?.states?.[output];const a=out?.attributes||{};
      dur=a.media_duration||0;cur=a.media_position??this.backend?.position??0;
      if(a.media_position_updated_at&&out.state==="playing")cur+=Math.max(0,(Date.now()-Date.parse(a.media_position_updated_at))/1000);
    }
    this.$("time").textContent=durationText(cur);this.$("duration").textContent=durationText(dur);
    if(dur && !this.$("seek").matches(":active"))this.$("seek").value=Math.min(100,cur/dur*100);
  }
  _remotePosition(s){
    return Math.max(0,Number(s.position||0)+(s.playing?(Date.now()/1000-Number(s.position_updated_at||Date.now()/1000)):0));
  }
  _resyncBrowserPosition(){
    const s=this._lastRemoteStatus,audio=this.$("audio");
    if(!s||s.playback_mode!=="browser"||!audio||!Number.isFinite(audio.duration))return;
    const target=Math.min(Math.max(0,audio.duration-.2),this._remotePosition(s));
    if(Math.abs(audio.currentTime-target)>1.8)audio.currentTime=target;
  }
  _renderUnlock(){
    if(this.$("unlock"))this.$("unlock").hidden=!(this._needsAudioUnlock&&this._sessionMode==="browser"&&this.isPlaying);
  }
  async _syncBrowserAudio(s){
    this._lastRemoteStatus=s;
    const audio=this.$("audio");if(!audio)return;
    if(s.playback_mode!=="browser"||!s.current_track){
      this._browserSerial++;this._loadedBrowserTrackId="";this._coverIdentity="";this._coverToken++;
      if(!audio.paused)audio.pause();
      this._needsAudioUnlock=false;this._renderUnlock();return;
    }
    const trackId=s.current_track.id;
    const serial=++this._browserSerial;
    if(this._loadedBrowserTrackId!==trackId){
      try{
        const signed=await this.command("track_url",{track_id:trackId});
        if(serial!==this._browserSerial||!this._mounted||this._sessionMode!=="browser")return;
        audio.src=signed.url;audio.load();this._loadedBrowserTrackId=trackId;
      }catch(e){if(serial===this._browserSerial)this._toast(`Không lấy được stream: ${this.message(e)}`,true);return;}
    }
    if(serial!==this._browserSerial)return;
    this._resyncBrowserPosition();
    if(s.playing && audio.paused){
      try{
        this._ensureAudioGraph();await this.audioCtx?.resume();await audio.play();
        this._needsAudioUnlock=false;
      }catch(e){
        // Browser autoplay policies require a gesture on EACH device.
        this._needsAudioUnlock=true;
      }
    }else if(!s.playing&&!audio.paused){audio.pause();}
    this._renderUnlock();
  }
  async _unlockBrowser(){
    try{
      this._ensureAudioGraph();await this.audioCtx?.resume();
      this._resyncBrowserPosition();await this.$("audio").play();
      this._needsAudioUnlock=false;this._renderUnlock();
    }catch(e){this._toast("Trình duyệt chặn tự phát: "+this.message(e),true);}
  }
  async _playTrack(track){
    if(!track)return;
    // Open Web Audio within the user gesture when browser playback is selected.
    if(this.selectedOutputs.length===0)this._ensureAudioGraph();
    else this._ensureMonitorGraph();
    this.current=track;this._updatePlayback();this._drawTracks();
    try{
      const result=await this.command("play",{track_id:track.id,outputs:[...this.selectedOutputs],
        grouped:this.grouped,source_id:this.source,folder:this.folder,q:this.q,favorites:this.favorites});
      this._selectionDirty=false;
      if(result.failures?.length)this._toast("Loa lỗi: "+result.failures.join("; "),true);
      if(result.queued?.length)this._toast(`⏳ ${result.queued.length} loa bận/chưa kết nối. Chờ tối đa 10 phút; không ghi đè nhạc đang phát.`);
      await this.refresh(false);
    }catch(e){this._toast(`Không phát được: ${this.message(e)}`,true);await this.refresh(false);}
  }
  async _toggle(){
    if(this._selectionDirty){await this._playTrack(this.current||this.lastPlayed||this.tracks[0]);return;}
    if(!this.current){
      const track=this.lastPlayed||this.tracks[0];
      if(track){await this._playTrack(track);return;}
      this._toast("Thư viện chưa có bài nhạc",true);return;
    }
    try{
      if(!this.isPlaying&&this.backend?.stopped){await this._playTrack(this.current);return;}
      await this.command("control",{control:this.isPlaying?"pause":"resume"});
      await this.refresh(false);
    }catch(e){this._toast(this.message(e),true);}
  }
  async _next(step){
    if(!this.current)return;
    try{await this.command("control",{control:step>0?"next":"previous"});await this.refresh(false);}
    catch(e){this._toast(this.message(e),true);}
  }
  async _onEnded(){
    if(this._sessionMode!=="browser"||!this.current)return;
    try{await this.command("control",{control:"ended",expected_track_id:this.current.id});}
    catch(e){this._toast(this.message(e),true);}
  }
  async _control(action,value){
    if(this._sessionMode==="browser"){
      const audio=this.$("audio");
      if(action==="volume"){audio.volume=Number(value)/100;return;}
      let pos=audio.currentTime||0;
      if(action==="seek"&&Number.isFinite(audio.duration))pos=audio.duration*Number(value)/100;
      else if(action==="rewind")pos=Math.max(0,pos-10);
      else if(action==="forward")pos=Math.min(audio.duration||0,pos+10);
      if(action==="seek"||action==="rewind"||action==="forward"){
        audio.currentTime=pos;
        try{await this.command("control",{control:"seek",value:pos});}
        catch(e){this._toast(this.message(e),true);}
      }
    }else{
      const leader=this.backend?.selected_outputs?.[0]||this.selectedOutputs[0];
      const out=this._hass?.states?.[leader];const a=out?.attributes||{};
      let pos=a.media_position??this.backend?.position??0;
      if(a.media_position_updated_at&&out?.state==="playing")pos+=Math.max(0,(Date.now()-Date.parse(a.media_position_updated_at))/1000);
      if(action==="seek")value=(a.media_duration||0)*Number(value)/100;
      if(action==="rewind")value=Math.max(0,pos-10);
      if(action==="forward")value=Math.min(a.media_duration||1e9,pos+10);
      const cmd=(action==="rewind"||action==="forward")?"seek":action;
      try{await this.command("control",{control:cmd,value});}
      catch(e){this._toast(this.message(e),true);}
    }
  }
  _handleClick(e){
    if(this.$("thememenu")&&!e.target.closest("#themepicker")&&!this.$("thememenu").hidden){
      this.$("thememenu").hidden=true;this.$("themetrigger").setAttribute("aria-expanded","false");
    }
    const themeButton=e.target.closest("[data-theme-option]");
    if(themeButton){this._setTheme(themeButton.dataset.themeOption,true);this.$("thememenu").hidden=true;this.$("themetrigger").setAttribute("aria-expanded","false");return;}
    if(this.$("outputmenu")&&!e.target.closest("#outputpicker")&&!this.$("outputmenu").hidden){
      this.$("outputmenu").hidden=true;this.$("outputtrigger").setAttribute("aria-expanded","false");
    }
    const cancelDl=e.target.closest("[data-cancel-download]");if(cancelDl){e.stopPropagation();this._downloadQueue?.cancel(Number(cancelDl.dataset.cancelDownload));return;}
    const dl=e.target.closest("[data-download]");if(dl){e.stopPropagation();this._downloadTrack(dl.dataset.download,dl);return;}
    const fav=e.target.closest("[data-fav]");if(fav){e.stopPropagation();this._setFavorite(fav.dataset.fav);return;}
    const source=e.target.closest("[data-saction]");if(source){this._sourceAction(source.dataset.saction,source.dataset.source);return;}
    const track=e.target.closest("[data-track]");if(track){this._playTrack(this.tracks.find(t=>t.id===track.dataset.track));return;}
    const tab=e.target.closest("[data-tab]");if(tab){this.tab=tab.dataset.tab;this.shadowRoot.querySelectorAll(".tab").forEach(el=>el.classList.toggle("on",el===tab));this.shadowRoot.querySelectorAll(".panel").forEach(el=>el.hidden=el.id!==`panel-${this.tab}`);if(this.tab==="library")this._focusCurrentTrack();return;}
    const preset=e.target.closest("[data-preset]");if(preset){this._setEQ(AURA_PRESETS[preset.dataset.preset],preset.dataset.preset);return;}
    const b=e.target.closest("[data-action]");if(!b)return;
    switch(b.dataset.action){
      case "refresh":this.refresh(true);break;case "add":this._openSource();break;
      case "cancel-speaker-wait":this.command("cancel_pending_play").catch(e=>this._toast(this.message(e),true));break;
      case "toggle-downloads":this.$("downloadPanel").hidden=!this.$("downloadPanel").hidden;break;
      case "clear-downloads":this._downloadQueue?.clear();break;
      case "download-folder":this._chooseDownloadFolder();break;
      case "toggle-themes":this.$("thememenu").hidden=!this.$("thememenu").hidden;this.$("themetrigger").setAttribute("aria-expanded",String(!this.$("thememenu").hidden));this.$("outputmenu").hidden=true;this.$("outputtrigger").setAttribute("aria-expanded","false");break;
      case "toggle-outputs":this.$("outputmenu").hidden=!this.$("outputmenu").hidden;this.$("outputtrigger").setAttribute("aria-expanded",String(!this.$("outputmenu").hidden));this.$("thememenu").hidden=true;this.$("themetrigger").setAttribute("aria-expanded","false");break;
      case "unlock":this._unlockBrowser();break;
      case "viz-live":this._unlockVisualizer();break;
      case "mute":this._toggleMute();break;
      case "close-modal":this.$("modalback").hidden=true;break;
      case "more":this.loadLibrary();break;
      case "previous-page":this.loadLibrary(false,"previous");break;
      case "all":this.favorites=false;this.loadLibrary(true);break;
      case "favorites":this.favorites=true;this.loadLibrary(true);break;
      case "toggle":this._toggle();break;
      case "next":this._next(1);break;case "previous":this._next(-1);break;
      case "stop":this.command("control",{control:"stop"}).then(()=>this.refresh(false)).catch(e=>this._toast(this.message(e),true));break;
      case "rewind":this._control("rewind");break;case "forward":this._control("forward");break;
      case "shuffle":this.command("control",{control:"shuffle",value:!this.shuffle}).catch(e=>this._toast(this.message(e),true));break;
      case "repeat":this.command("control",{control:"repeat",value:{off:"one",one:"all",all:"off"}[this.repeat]}).catch(e=>this._toast(this.message(e),true));break;
      case "favorite":if(this.current)this._setFavorite(this.current.id);break;
      case "reset-eq":this._setEQ(AURA_PRESETS.flat,"flat");break;
    }
  }
  _renderPendingPlay(){
    const panel=this.$("speakerWait");if(!panel)return;
    const pending=this._pendingPlay;
    panel.hidden=!pending;
    if(!pending)return;
    const remaining=Math.max(0,Math.ceil(Number(pending.expires_at||0)-Date.now()/1000));
    const min=Math.floor(remaining/60),sec=String(remaining%60).padStart(2,"0");
    const names=pending.outputs.map(id=>this.outputs.find(o=>o.entity_id===id)?.name||id);
    this.$("speakerWaitText").textContent=`⏳ Đang chờ ${names.join(", ")} · ${min}:${sec} · ${pending.track_title||"Bài đã chọn"}. Loa rảnh sẽ tự phát.`;
  }
  _renderDownloadQueue(event=null){
    if(!this._mounted)return;
    const panel=this.$("downloadPanel"),counter=this.$("downloadCount"),body=this.$("downloadItems");
    if(!panel||!body||!counter)return;
    const list=this._downloadQueue?.items||[];
    const active=list.filter(x=>["queued","connecting","downloading"].includes(x.state)).length;
    counter.textContent=`Tải xuống · ${active} đang chờ/tải`;
    this.$("toggleDownloads").textContent=panel.hidden?`Hàng chờ (${list.length}) ⌄`:`Hàng chờ (${list.length}) ⌃`;
    // Don't fully redraw on each 64-KiB chunk (we throttle updates at the queue).
    body.innerHTML=list.slice(-40).map(item=>{
      const total=item.total;const percent=total?Math.min(100,Math.round(item.loaded/total*100)):0;
      const labels={queued:"Đang chờ",connecting:"Kết nối nguồn",downloading:"Đang tải",complete:"Hoàn tất",failed:"Lỗi",cancelled:"Đã hủy",browser:"Đang tải bằng trình duyệt"};
      const activeItem=["queued","connecting","downloading"].includes(item.state);
      const speed=item.rate>=1024?` · ${auraBytes(item.rate)}/s`:"";
      const detail=item.state==="downloading"?`${auraBytes(item.loaded)} / ${total?auraBytes(total):"chưa rõ dung lượng"}${speed}${total?` · ${percent}%`:""}`:(item.error||labels[item.state]);
      const meter=item.state==="downloading"?`<div class="download-meter ${total?"":"indeterminate"}" role="progressbar" aria-valuemin="0" ${total?`aria-valuenow="${percent}" aria-valuemax="100"`:""}><span style="width:${total?percent:32}%"></span></div>`:"";
      return `<div class="download-entry"><div class="download-label"><strong title="${escapeHTML(item.fileName)}">${escapeHTML(item.title)}</strong><span>${escapeHTML(labels[item.state]||item.state)}</span>${activeItem?`<button class="mini" data-cancel-download="${item.id}" title="Hủy tải">✕</button>`:""}</div><div class="download-status">${escapeHTML(detail)}</div>${meter}</div>`;
    }).join("")||`<div class="smallmeta">Nhấn ⤓ bên cạnh bài hát để thêm vào hàng chờ.</div>`;
    if(event?.finished?.state==="complete")this._toast(`✓ Đã tải xong: ${event.finished.title}`);
    if(event?.finished?.state==="failed")this._toast(`Tải lỗi ${event.finished.title}: ${event.finished.error}`,true);
    if(event?.finished?.state==="browser")this._toast("File lớn: trình duyệt sẽ quản lý tiến trình.");
  }
  async _chooseDownloadFolder(){
    try{await this._downloadQueue?.selectFolder();this._toast("Đã chọn thư mục. Các bài tiếp theo sẽ được ghi trực tiếp vào đây.");}
    catch(e){if(e.name!=="AbortError")this._toast(this.message(e),true);}
  }
  async _downloadTrack(id){
    const track=this.tracks.find(t=>t.id===id)|| (this.current?.id===id?this.current:null);
    if(!track){this._toast("Không tìm thấy bài hát để tải.",true);return;}
    try{
      this._downloadQueue=auraDownloadsFor(this._config?.entry_id);
      const item=this._downloadQueue.enqueue(track,trackId=>this.command("track_url",{track_id:trackId,download:true}));
      this.$("downloadPanel").hidden=false;
      this._renderDownloadQueue();
      this._toast(item.state==="queued"?`Đã thêm vào hàng chờ: ${track.title}`:`Đang xử lý: ${track.title}`);
    }catch(e){this._toast("Download: "+this.message(e),true);}
  }
  async _setFavorite(id){const track=this.tracks.find(t=>t.id===id)||this.current;if(!track)return;const favorite=!track.favorite;
    try{await this.command("favorite",{track_id:id,favorite});track.favorite=favorite;if(this.current?.id===id)this.current.favorite=favorite;this._drawTracks();this._updatePlayback();}catch(e){this._toast(this.message(e),true);}}
  _handleInput(e){
    if(e.target.id==="search"){clearTimeout(this._searchTimer);this.q=e.target.value;this._searchTimer=setTimeout(()=>this.loadLibrary(true),270);}
    if(e.target.id==="volume"){
      this.$("volumeValue").textContent=e.target.value+"%";
      if(this.selectedOutputs.length===0)this.$("audio").volume=Number(e.target.value)/100;
      this._scheduleVolumeSend();
    }
    if(e.target.id==="seek"){this.$("seek").title=`Tua: ${e.target.value}%`;}
    if(e.target.dataset.eq!==undefined){this.eq[Number(e.target.dataset.eq)]=Number(e.target.value);this.eqPreset="custom";this._applyEQ();this._drawEQ();this._scheduleAudioSettingsSave();}
    if(e.target.id==="preamp"){this.preamp=Number(e.target.value);this._applyEQ();this.$("preamp-value").textContent=`${this.preamp>0?"+":""}${this.preamp} dB`;this._scheduleAudioSettingsSave();}
    if(e.target.id==="balance"){this.balance=Number(e.target.value);this._applyEQ();this.$("balance-value").textContent=this.balance===0?"C":this.balance<0?`L ${-this.balance}`:`R ${this.balance}`;this._scheduleAudioSettingsSave();}
  }
  _handleChange(e){
    if(e.target.id==="browser-output"){
      this.selectedOutputs=[];this.grouped=false;this.output="browser";this._selectionDirty=true;
      this._volumeSentKey="";this._drawOutputs();this._updateOutputVolume();this._toast("Đã chọn trình duyệt. Nhấn ▶ để chuyển phát.");return;
    }
    if(e.target.dataset.speaker!==undefined){
      const id=e.target.dataset.speaker;
      if(e.target.checked){if(!this.selectedOutputs.includes(id))this.selectedOutputs.push(id);}
      else this.selectedOutputs=this.selectedOutputs.filter(x=>x!==id);
      this.output=this.selectedOutputs.length?"speakers":"browser";
      if(this.selectedOutputs.length<2)this.grouped=false;
      this._selectionDirty=true;this._volumeSentKey="";this._drawOutputs();this._updateOutputVolume();
      this._toast(`${this.selectedOutputs.length||"Trình duyệt"} ${this.selectedOutputs.length?"loa đã chọn. Nhấn ▶ để phát.":"được chọn. Nhấn ▶ để phát."}`);
      return;
    }
    if(e.target.id==="grouped-output"){
      this.grouped=e.target.checked&&this.selectedOutputs.length>1;this._selectionDirty=true;
      this._drawOutputs();return;
    }
    if(e.target.id==="source"){this.source=e.target.value;this.folder="";this._drawStatus(true);this.loadLibrary(true);}
    if(e.target.id==="folder"){this.folder=e.target.value;this.loadLibrary(true);}
    if(e.target.id==="viz"){
      this.viz=Math.max(0,Math.min(AURA_VIZ.length-1,Number(e.target.value)||0));
      try{window.localStorage.setItem("aura-player-viz",String(this.viz));}catch{/* Optional preference. */}
    }
    if(e.target.id==="speed"){this.speed=Number(e.target.value);this.$("audio").playbackRate=this.speed;this._scheduleAudioSettingsSave(true);}
    if(e.target.id==="seek")this._control("seek",e.target.value);
    if(e.target.id==="volume")this._scheduleVolumeSend(true);
    if(e.target.id==="provider")this._providerHelp();
    if(e.target.id==="mediaRootSelect" && e.target.value){this.$("sourceLocation").value=e.target.value;}
    if(e.target.id==="compressor"){this.compression=e.target.checked;this._rewireDynamics();this._scheduleAudioSettingsSave(true);}
    if(e.target.dataset.eq!==undefined||e.target.id==="preamp"||e.target.id==="balance")this._scheduleAudioSettingsSave(true);
  }
  async _sourceAction(action,id){
    const s=this.sources.find(x=>x.id===id);if(!s)return;
    if(action==="edit"){this._openSource(s);return;}
    if(action==="open"){this.source=id;this.folder="";const tab=this.shadowRoot.querySelector('[data-tab="library"]');tab.click();this._drawStatus();this.loadLibrary(true);return;}
    if(action==="delete"&&!confirm(`Xóa nguồn “${s.name}” và toàn bộ bài hát khỏi thư viện? (Không xóa file nhạc gốc)`))return;
    try{await this.command(action==="delete"?"delete_source":"rescan",{source_id:id});this._toast(action==="delete"?"Đã xóa nguồn":"Đã yêu cầu đồng bộ lại");this.refresh(true);}catch(e){this._toast(this.message(e),true);}
  }
  _openSource(source=null){
    this._editSource=source;this.$("modalback").hidden=false;this.$("modaltitle").textContent=source?"Chỉnh sửa nguồn nhạc":"Thêm nguồn nhạc";
    const f=this.$("sourceform");f.reset();f.elements.name.value=source?.name||"";f.elements.kind.value=source?.kind||"google_drive";
    f.elements.kind.disabled=!!source;f.elements.url.value=source?.url||"";f.elements.scan_minutes.value=source?.scan_minutes||30;
    this._providerHelp();
    if(source)this._toast("Để trống API key/token sẽ giữ lại thông tin cũ.");
  }
  _providerHelp(){
    const kind=this.$("provider").value;
    const local=kind==="local"||kind==="nas";
    const one=kind==="onedrive";
    this.$("keyField").hidden=kind!=="google_drive";
    this.$("tokenField").hidden=!one;
    this.$("mediaRootField").hidden=!local;
    const location=this.$("sourceLocation");
    location.type=local?"text":"url";
    location.placeholder=local?(kind==="nas"?"/media/NAS_Music":"/media/music"):"https://...";
    this.$("sourceLocationLabel").textContent=local?"Đường dẫn thư mục đã gắn vào Home Assistant":"Link thư mục chia sẻ";
    const roots=this.backend?.media_roots||[];
    const selector=this.$("mediaRootSelect");
    selector.innerHTML=`<option value="">— Chọn đường dẫn đã cho phép —</option>`+roots.map(r=>`<option value="${escapeHTML(r.path)}">${escapeHTML(r.label)} · ${escapeHTML(r.path)}</option>`).join("");
    this.$("providerhelp").textContent=kind==="nas"
      ?"Bước 1: Home Assistant → Settings → System → Storage → Add storage → SMB/NFS → Usage: Media. Bước 2: Nhập /media/TEN_NAS (có thể thêm /Music). NAS phải được mount trước, không dán smb:// hoặc mật khẩu."
      :kind==="local"
      ?"Chọn thư mục /media/music hoặc thư mục đã khai báo trong homeassistant.media_dirs. File nhạc được đọc tại chỗ, không tải lại hay sao chép. Folder con tự thành playlist."
      :one
      ?"OneDrive dùng Microsoft Graph Files.Read. Token truy cập sẽ hết hạn và cần cập nhật; chưa có OAuth tự gia hạn."
      :"Chỉ cần dán link Google Drive đã chia sẻ công khai. Không cần API key. Có API key tùy chọn khi cần.";
  }
  async _saveSource(form){
    const d=Object.fromEntries(new FormData(form).entries());d.scan_minutes=Number(d.scan_minutes);
    const edit=this._editSource;this.$("savesource").disabled=true;
    try{await this.command(edit?"edit_source":"add_source",edit?{...d,source_id:edit.id}:d);this.$("modalback").hidden=true;this._toast(edit?"Đã cập nhật nguồn, đang quét lại":"Đã thêm nguồn, đang tải thư viện");await this.refresh(true);}
    catch(e){this._toast(this.message(e),true);}finally{this.$("savesource").disabled=false;}
  }
  _ensureMonitorGraph(){
    if(this.monitorCtx){if(this.monitorCtx.state==="suspended")this.monitorCtx.resume().catch(()=>{});return;}
    try{
      const media=this.$("monitorAudio");
      this.monitorCtx=new (window.AudioContext||window.webkitAudioContext)();
      this.monitorCtx.onstatechange=()=>{
        this._renderVisualizerStatus();
        if(this.monitorCtx?.state==="running"&&this._lastRemoteStatus?.playing&&this._mounted)
          this._syncMonitorAudio(this._lastRemoteStatus);
      };
      this.monitorSource=this.monitorCtx.createMediaElementSource(media);
      this.monitorAnalyser=this.monitorCtx.createAnalyser();
      this.monitorAnalyser.fftSize=512;this.monitorAnalyser.smoothingTimeConstant=.76;
      this.monitorGain=this.monitorCtx.createGain();this.monitorGain.gain.value=0;
      this.monitorSource.connect(this.monitorAnalyser);
      this.monitorAnalyser.connect(this.monitorGain);
      this.monitorGain.connect(this.monitorCtx.destination);
      this._monitorBlocked=false;
    }catch(e){this._monitorBlocked=true;this._toast("Realtime analyser: "+this.message(e),true);}
  }
  _renderVisualizerStatus(){
    if(!this._mounted)return;
    const liveBrowser=this._sessionMode==="browser"&&this.isPlaying&&this.audioCtx?.state==="running";
    const liveRemote=this._sessionMode==="speakers"&&this.isPlaying&&this.monitorCtx?.state==="running"&&this.monitorTrackId===this.current?.id&&!this.$("monitorAudio")?.paused;
    const active=(liveBrowser||liveRemote)&&this._fftSignalDetected;
    this.$("vizcaption").textContent=active?"✦ REALTIME · AUDIO FFT":
      (this.isPlaying?"✦ ĐANG PHÁT · HIỆU ỨNG DỰ PHÒNG (KHÔNG PHẢI FFT)":"✦ CHƯA PHÁT NHẠC");
    const btn=this.$("vizunlock");if(btn)btn.hidden=!this.isPlaying||this._sessionMode!=="speakers"||active;
  }
  _resyncMonitorPosition(){
    const audio=this.$("monitorAudio"),s=this._lastRemoteStatus;
    if(!audio||!s||s.playback_mode!=="speakers"||!Number.isFinite(audio.duration)||audio.duration<=0)return;
    const pos=Math.min(Math.max(0,audio.duration-0.3),this._remotePosition(s));
    if(Math.abs(audio.currentTime-pos)>2.5)audio.currentTime=pos;
  }
  async _syncMonitorAudio(s){
    this._lastRemoteStatus=s;
    const audio=this.$("monitorAudio");if(!audio)return;
    if(s.playback_mode!=="speakers"||!s.current_track||!s.playing){
      audio.pause();
      if(s.playback_mode!=="speakers"||!s.current_track){
        ++this._monitorSerial;this.monitorTrackId="";this._monitorLoading="";
        if(audio.hasAttribute("src")){audio.removeAttribute("src");audio.load();}
      }
      this._renderVisualizerStatus();return;
    }
    const id=s.current_track.id;
    // Analyze on the client, never expose a fake waveform as real speaker data.
    if(!this.monitorCtx)this._ensureMonitorGraph();
    if(!this.monitorCtx||this.monitorCtx.state!=="running"){
      // The browser can block AudioContext resume without a user gesture.
      // Keep the UI animated with an explicitly labelled visual fallback.
      this.monitorCtx?.resume().catch(()=>{this._monitorBlocked=true;this._renderVisualizerStatus();});
      this._renderVisualizerStatus();return;
    }
    if(this.monitorTrackId!==id){
      if(this._monitorLoading===id)return;
      const serial=++this._monitorSerial;this._monitorLoading=id;
      try{
        const signed=await this.command("track_url",{track_id:id});
        if(!this._mounted||serial!==this._monitorSerial||this._sessionMode!=="speakers")return;
        audio.src=signed.url;audio.load();this.monitorTrackId=id;
      }catch(e){this._monitorBlocked=true;this._toast("Realtime stream: "+this.message(e),true);return;}
      finally{if(serial===this._monitorSerial)this._monitorLoading="";}
    }
    if(!this._lastRemoteStatus?.playing||this._sessionMode!=="speakers"||document.hidden)return;
    this._resyncMonitorPosition();
    if(audio.paused){
      try{await audio.play();this._monitorBlocked=false;}
      catch(e){this._monitorBlocked=true;}
    }
    this._renderVisualizerStatus();
  }
  async _unlockVisualizer(){
    this._ensureMonitorGraph();
    try{await this.monitorCtx?.resume();await this._syncMonitorAudio(this._lastRemoteStatus||this.backend);}
    catch(e){this._toast("Cannot analyze audio: "+this.message(e),true);}
    this._renderVisualizerStatus();
  }
  _ensureAudioGraph(){
    if(this.audioCtx){if(this.audioCtx.state==="suspended")this.audioCtx.resume().catch(()=>{});return;}
    try{this.audioCtx=new (window.AudioContext||window.webkitAudioContext)();this.audioSource=this.audioCtx.createMediaElementSource(this.$("audio"));
      const types=["lowshelf","peaking","peaking","peaking","highshelf"];
      this.preampNode=this.audioCtx.createGain();this.preampNode.gain.value=Math.pow(10,this.preamp/20);
      this.filters=AURA_EQ_FREQS.map((f,i)=>{const n=this.audioCtx.createBiquadFilter();n.type=types[i];n.frequency.value=f;n.Q.value=1;n.gain.value=this.eq[i];return n;});
      this.pannerNode=this.audioCtx.createStereoPanner();this.pannerNode.pan.value=this.balance/100;
      this.compressorNode=this.audioCtx.createDynamicsCompressor();this.compressorNode.threshold.value=-17;this.compressorNode.knee.value=18;this.compressorNode.ratio.value=2.6;this.compressorNode.attack.value=.004;this.compressorNode.release.value=.25;
      this.analyser=this.audioCtx.createAnalyser();this.analyser.fftSize=512;this.analyser.smoothingTimeConstant=.82;
      this.audioSource.connect(this.preampNode);let n=this.preampNode;
      for(const f of this.filters){n.connect(f);n=f;}n.connect(this.pannerNode);this._rewireDynamics();this.analyser.connect(this.audioCtx.destination);
    }catch(e){this._toast("Trình duyệt không hỗ trợ Web Audio EQ: "+this.message(e),true);}
  }
  _rewireDynamics(){
    if(!this.pannerNode||!this.compressorNode||!this.analyser)return;
    this.pannerNode.disconnect();this.compressorNode.disconnect();
    if(this.compression){this.pannerNode.connect(this.compressorNode);this.compressorNode.connect(this.analyser);}
    else this.pannerNode.connect(this.analyser);
  }
  _applyEQ(){if(!this.audioCtx)return;this.filters.forEach((n,i)=>n.gain.setTargetAtTime(this.eq[i],this.audioCtx.currentTime,.02));
    this.preampNode?.gain.setTargetAtTime(Math.pow(10,this.preamp/20),this.audioCtx.currentTime,.02);
    this.pannerNode?.pan.setTargetAtTime(this.balance/100,this.audioCtx.currentTime,.02);
  }
  _drawEQ(){
    this.eq.forEach((v,i)=>{const x=this.$(`gain-${i}`);if(x)x.textContent=`${v>0?"+":""}${v} dB`;const slider=this.shadowRoot.querySelector(`[data-eq="${i}"]`);if(slider)slider.value=v;});
    const names={flat:"Chuẩn",bass:"Bass",vocal:"Giọng hát",warm:"Ấm áp",cinema:"Rạp phim",rock:"Rock",jazz:"Jazz",custom:"Tùy chỉnh"};
    this.shadowRoot.querySelectorAll("[data-preset]").forEach(button=>{
      const active=button.dataset.preset===this.eqPreset;
      button.classList.toggle("active",active);button.setAttribute("aria-pressed",String(active));
    });
    const activeName=this.$("eq-active-name");if(activeName)activeName.textContent=names[this.eqPreset]||"Tùy chỉnh";
  }
  _setEQ(values,preset="custom"){
    if(!Array.isArray(values)||values.length!==5)return;
    this.eq=[...values];this.eqPreset=preset;this._applyEQ();this._drawEQ();
    this._scheduleAudioSettingsSave(true);
    this._toast("EQ: "+(this.$("eq-active-name")?.textContent||"Tùy chỉnh")+" · "+(this._sessionMode==="browser"?"có hiệu lực":"chỉ có hiệu lực trên trình duyệt"));
  }
  _audioSettings(){return {preset:this.eqPreset,gains:[...this.eq],preamp:this.preamp,balance:this.balance,compression:this.compression,speed:this.speed};}
  _receiveAudioSettings(settings){
    if(!settings||this._eqEditPending)return;
    const signature=JSON.stringify(settings);
    if(signature===this._eqRemoteSignature)return;
    this._eqRemoteSignature=signature;
    this.eq=Array.isArray(settings.gains)&&settings.gains.length===5?[...settings.gains]:[0,0,0,0,0];
    this.eqPreset=Object.hasOwn(AURA_PRESETS,settings.preset)||settings.preset==="custom"?settings.preset:"custom";
    this.preamp=Number(settings.preamp??0);this.balance=Number(settings.balance??0);
    this.compression=!!settings.compression;this.speed=Number(settings.speed??1);
    this._drawEQ();this._applyEQ();this._rewireDynamics();
    for(const [id,value] of [["preamp",this.preamp],["balance",this.balance],["speed",this.speed]]){
      const field=this.$(id);if(field)field.value=String(value);
    }
    if(this.$("compressor"))this.$("compressor").checked=this.compression;
    if(this.$("preamp-value"))this.$("preamp-value").textContent=`${this.preamp>0?"+":""}${this.preamp} dB`;
    if(this.$("balance-value"))this.$("balance-value").textContent=this.balance===0?"C":this.balance<0?`L ${-this.balance}`:`R ${this.balance}`;
    if(this.$("audio"))this.$("audio").playbackRate=this.speed;
  }
  _scheduleAudioSettingsSave(immediate=false){
    this._eqEditPending=true;clearTimeout(this._eqSaveTimer);
    if(immediate){this._saveAudioSettings();return;}
    this._eqSaveTimer=setTimeout(()=>this._saveAudioSettings(),400);
  }
  async _saveAudioSettings(){
    clearTimeout(this._eqSaveTimer);this._eqSaveTimer=null;
    const settings=this._audioSettings();
    try{
      await this.command("audio_settings",settings);
      this._eqRemoteSignature=JSON.stringify(settings);
    }catch(error){this._toast("Không lưu được cấu hình âm thanh: "+this.message(error),true);}
    finally{
      if(JSON.stringify(settings)===JSON.stringify(this._audioSettings())){
        this._eqEditPending=false;
        if(this._mounted)this.refresh(false);
      }
    }
  }
  _animate(timestamp=0){
    if(!this.isConnected || !this._mounted)return;
    this._raf=requestAnimationFrame(t=>this._animate(t));
    if(document.hidden || timestamp-this._lastFrame<33 || this._config.show_visualizer===false)return;
    this._lastFrame=timestamp;
    const canvas=this.$("canvas");if(!canvas)return;
    const rect=canvas.getBoundingClientRect();if(!rect.width||!rect.height)return;
    const dpr=Math.min(window.devicePixelRatio||1,2),width=rect.width,height=rect.height;
    if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)){canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);}
    const ctx=canvas.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
    const f=new Uint8Array(128), t=new Uint8Array(128),now=timestamp/1000;
    let activeAnalyser=this.isPlaying?(this._sessionMode==="browser" && this.audioCtx?.state==="running" ? this.analyser :
      this._sessionMode==="speakers" && this.monitorCtx?.state==="running" && this.monitorTrackId===this.current?.id && !this.$("monitorAudio")?.paused ? this.monitorAnalyser : null):null;
    t.fill(128);
    if(activeAnalyser){
      const rawF=new Uint8Array(activeAnalyser.frequencyBinCount);
      const rawT=new Uint8Array(activeAnalyser.fftSize);
      activeAnalyser.getByteFrequencyData(rawF);activeAnalyser.getByteTimeDomainData(rawT);
      // Downsample the waveform to 128 points and keep FFT bass bins intact.
      let signal=false;
      for(let i=0;i<128;i++){
        f[i]=rawF[Math.min(rawF.length-1,i)]||0;
        t[i]=rawT[Math.min(rawT.length-1,Math.floor(i*rawT.length/128))]??128;
        if(f[i]>3||Math.abs(t[i]-128)>3)signal=true;
      }
      // Web Audio can legally output digital silence for inaccessible cross-origin audio.
      // Always animate with a correctly identified fallback instead of freezing a canvas.
      if(!signal)activeAnalyser=null;
    }
    const detected=!!activeAnalyser;
    if(this._fftSignalDetected!==detected){this._fftSignalDetected=detected;this._renderVisualizerStatus();}
    if(!activeAnalyser){
      if(this.isPlaying){
        // Deliberately NON-AUDIO simulated animation: never mislabel as FFT.
        const seed=Array.from(String(this.current?.id||"aura")).reduce((x,c)=>(x*33+c.charCodeAt(0))>>>0,13);
        for(let i=0;i<128;i++){
          const band=i/128,beat=.5+.5*Math.sin(now*4.7+seed%19);
          const ripple=Math.abs(Math.sin(now*(2.4+band*3)+i*.19+seed*.0001));
          f[i]=Math.round(Math.max(4,Math.min(235,(28+beat*88+ripple*75)*(1-band*.74))));
          t[i]=Math.round(128+Math.sin(i*.17+now*4.8)*Math.sin(i*.045-now*1.4)*66);
        }
      }else{
        const pal=this._vizPalette||AURA_THEMES.gold;
        ctx.strokeStyle=auraHexAlpha(pal.accent,.35);
        ctx.beginPath();ctx.moveTo(0,height/2);ctx.lineTo(width,height/2);ctx.stroke();
        this._updatePlaybackTime();return;
      }
    }
    const energy=(start,end)=>{let x=0;for(let i=start;i<end;i++)x+=f[i];return x/((end-start)*255);};
    const bass=energy(0,12),mid=energy(12,36),treble=energy(36,90);
    const palette=this._vizPalette||AURA_THEMES.gold;
    const gold=palette.accent,cream=palette.bright,amber=palette.secondary,w=width,h=height;
    const grad=ctx.createLinearGradient(0,h,w,0);grad.addColorStop(0,gold);grad.addColorStop(1,amber);
    const arc=(x,y,r,color,filled=false)=>{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.strokeStyle=color;ctx.fillStyle=color;if(filled)ctx.fill();else ctx.stroke();};
    ctx.lineCap="round";
    switch(this.viz){
      case 0:{const count=48,gap=3,bw=(w-gap*(count-1))/count;for(let i=0;i<count;i++){const v=f[i]/255*(h*.46-4);ctx.fillStyle=grad;ctx.fillRect(i*(bw+gap),h/2-v,Math.max(1,bw),v*2+2);ctx.fillStyle=cream;ctx.fillRect(i*(bw+gap)+bw/2-1,h/2-v-3,2,2);}break;}
      case 1:{for(let layer=0;layer<4;layer++){ctx.beginPath();ctx.moveTo(0,h);for(let x=0;x<=w;x+=4){const i=Math.floor(x/w*60);const y=h*.58+Math.sin(x*(.015+layer*.004)+now*(1.2+layer*.4)+layer)*(f[i]/255*h*.33)+Math.sin(x*.025+now)*8;ctx.lineTo(x,y);}ctx.lineTo(w,h);ctx.closePath();ctx.fillStyle=[auraHexAlpha(gold,.16),auraHexAlpha(amber,.15),auraHexAlpha(cream,.06),auraHexAlpha(gold,.23)][layer];ctx.fill();}break;}
      case 2:{const cx=w/2,cy=h/2,r=h*.23;arc(cx,cy,r,auraHexAlpha(gold,.4));for(let i=0;i<70;i++){const a=i/70*Math.PI*2+now*.25,amp=(f[i%64]/255)*h*.22;ctx.strokeStyle=i%2?gold:cream;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r);ctx.lineTo(cx+Math.cos(a)*(r+amp),cy+Math.sin(a)*(r+amp));ctx.stroke();}for(let j=0;j<6;j++){const a=now*(.7+j*.18)+j;arc(cx+Math.cos(a)*(r+15),cy+Math.sin(a)*(r+15),1.6,cream,true);}break;}
      case 3:{const cols=36,rows=11,gw=w/cols,gh=h/rows;for(let x=0;x<cols;x++){const n=Math.round(f[x]/255*rows);for(let y=0;y<rows;y++){ctx.fillStyle=y<n?(y>8?palette.favorite:y>6?amber:gold):auraHexAlpha(cream,.035);ctx.fillRect(x*gw+2,h-(y+1)*gh+2,Math.max(1,gw-4),Math.max(1,gh-4));}}break;}
      case 4:{ctx.strokeStyle=auraHexAlpha(cream,.067);ctx.lineWidth=1;for(let x=0;x<w;x+=25){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}for(let y=0;y<h;y+=20){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}ctx.strokeStyle=cream;ctx.lineWidth=2;ctx.shadowBlur=12;ctx.shadowColor=gold;ctx.beginPath();for(let i=0;i<t.length;i++){const x=i/(t.length-1)*w,y=h/2+(t[i]-128)/128*h*.42;if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.stroke();ctx.shadowBlur=0;break;}
      case 5:{arc(w/2,h/2,10+bass*55,auraHexAlpha(gold,.33));for(let i=0;i<50;i++){const px=((i*.618+now*.012*(i%3-1))%1+1)%1*w,py=((i*.372+now*.015*(i%4-2))%1+1)%1*h;const size=1.5+(f[i]/255)*4;arc(px,py,size,i%3?gold:cream,true);if(i%5===0){ctx.strokeStyle=auraHexAlpha(gold,.13);ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(w/2,h/2);ctx.stroke();}}break;}
      case 6:{ctx.fillStyle=auraHexAlpha(amber,.53);arc(w/2,h*.32,21+bass*8,auraHexAlpha(amber,.53),true);for(let j=0;j<6;j++){ctx.beginPath();const y=h*.38+j*h*.115;ctx.moveTo(0,h);for(let i=0;i<=48;i++){const x=i/48*w,peak=(f[(i+j*7)%64]/255)*(16+j*3)*(.4+Math.abs(x/w-.5));ctx.lineTo(x,y-peak);}ctx.lineTo(w,h);ctx.fillStyle=auraHexAlpha(palette.bg,.3+j*.1);ctx.fill();ctx.strokeStyle=j===5?gold:auraHexAlpha(gold,.2+j*.1);ctx.stroke();}break;}
      case 7:{for(let layer=2;layer>=0;layer--){ctx.beginPath();for(let i=0;i<=96;i++){const a=i/96*Math.PI*2,r=h*(.23+layer*.06)+f[(i+layer*8)%70]/255*19+Math.sin(a*5+now*(1+layer))*(3+layer);const x=w/2+Math.cos(a)*r,y=h/2+Math.sin(a)*r;if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.closePath();ctx.fillStyle=[auraHexAlpha(gold,.37),auraHexAlpha(gold,.19),auraHexAlpha(amber,.095)][layer];ctx.fill();ctx.strokeStyle=layer===0?cream:gold;ctx.lineWidth=1.4;ctx.stroke();}break;}
      case 8:{for(let ring=0;ring<3;ring++){ctx.save();ctx.translate(w/2,h/2);ctx.rotate(now*(ring%2?-.2:.3));for(let i=0;i<12;i++){ctx.rotate(Math.PI/6);const r=h*(.28+ring*.075)*(1+(ring===0?bass:ring===1?mid:treble)*.35);ctx.beginPath();ctx.moveTo(0,0);ctx.quadraticCurveTo(r*.4,-r*.3,r,0);ctx.quadraticCurveTo(r*.4,r*.3,0,0);ctx.strokeStyle=ring===0?cream:ring===1?gold:amber;ctx.lineWidth=1.3;ctx.stroke();}ctx.restore();}break;}
      case 9:{const count=35,gap=5,bw=(w-gap*(count-1))/count,cy=h*.69;ctx.strokeStyle=auraHexAlpha(cream,.13);ctx.beginPath();ctx.moveTo(0,cy);ctx.lineTo(w,cy);ctx.stroke();for(let i=0;i<count;i++){const v=Math.max(5,f[i]/255*h*.55),x=i*(bw+gap);ctx.fillStyle=grad;ctx.beginPath();ctx.roundRect(x,cy-v,Math.max(2,bw),v,5);ctx.fill();ctx.fillStyle=auraHexAlpha(gold,.17);ctx.fillRect(x,cy+4,Math.max(2,bw),v*.25);}break;}
      // 11. Lăng kính ánh sáng: vertical spectrogram over a mirrored glass horizon.
      case 10:{
        const cols=Math.max(18,Math.min(64,Math.floor(w/10))),gap=2.8,bw=(w-gap*(cols-1))/cols,midY=h*.57;
        const prism=ctx.createLinearGradient(0,0,w,h);prism.addColorStop(0,gold);prism.addColorStop(.48,cream);prism.addColorStop(1,amber);
        ctx.fillStyle=auraHexAlpha(cream,.045);
        for(let j=1;j<=3;j++)ctx.fillRect(0,midY-j*21,w,1);
        for(let i=0;i<cols;i++){
          const sample=f[Math.min(125,Math.floor(i/cols*90))]/255;
          const rise=Math.max(3,sample*h*.49),x=i*(bw+gap);
          ctx.fillStyle=prism;ctx.shadowColor=i%3?gold:amber;ctx.shadowBlur=3+sample*10;
          ctx.beginPath();ctx.roundRect(x,midY-rise,Math.max(1.2,bw),rise,Math.min(5,bw/2));ctx.fill();
          ctx.shadowBlur=0;ctx.fillStyle=auraHexAlpha(cream,.38);ctx.fillRect(x,midY-rise-3,Math.max(1,bw),1.4);
          ctx.fillStyle=auraHexAlpha(gold,.13);ctx.fillRect(x,midY+3,Math.max(1,bw),rise*.42);
        }
        break;
      }
      // 12. Xoắn kép Harmonic: spectral DNA helix with luminous alternating links.
      case 11:{
        const steps=76,amplitude=h*(.12+.17*mid);
        for(let strand=0;strand<2;strand++){
          ctx.beginPath();ctx.lineWidth=2.5;ctx.strokeStyle=strand?cream:gold;
          ctx.shadowBlur=8;ctx.shadowColor=strand?amber:gold;
          for(let i=0;i<=steps;i++){
            const x=i/steps*w,phase=i*.19-now*2.2+strand*Math.PI;
            const y=h/2+Math.sin(phase)*amplitude*(.5+f[i%96]/255*.6);
            i?ctx.lineTo(x,y):ctx.moveTo(x,y);
          }ctx.stroke();ctx.shadowBlur=0;
        }
        for(let i=0;i<steps;i+=3){
          const x=i/steps*w,phase=i*.19-now*2.2;
          const amp=amplitude*(.5+f[i%96]/255*.6);
          ctx.strokeStyle=auraHexAlpha(i%2?amber:gold,.3+f[i%96]/255*.55);
          ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(x,h/2+Math.sin(phase)*amp);
          ctx.lineTo(x,h/2-Math.sin(phase)*amp);ctx.stroke();
        }
        break;
      }
      // 13. Quỹ đạo lượng tử: spectral rings and orbiting energy beads.
      case 12:{
        const cx=w/2,cy=h/2,unit=Math.min(h*.48,w*.29),rings=5;
        for(let ring=0;ring<rings;ring++){
          const r=unit*(.27+ring*.15)+bass*4;
          ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);ctx.lineWidth=1+ring*.14;
          ctx.strokeStyle=auraHexAlpha(ring%2?amber:gold,.15+ring*.055);ctx.stroke();
          const count=20+ring*7;
          for(let i=0;i<count;i++){
            const a=i/count*Math.PI*2+now*(ring%2?-.23:.28),val=f[(i*2+ring*13)%128]/255;
            if(val<.04)continue;
            const x=cx+Math.cos(a)*(r+val*10),y=cy+Math.sin(a)*(r+val*10);
            ctx.fillStyle=i%3?gold:cream;ctx.globalAlpha=.3+val*.7;
            ctx.beginPath();ctx.arc(x,y,.65+val*2.2,0,Math.PI*2);ctx.fill();ctx.globalAlpha=1;
          }
        }
        ctx.shadowColor=gold;ctx.shadowBlur=18;
        const core=ctx.createRadialGradient(cx,cy,0,cx,cy,13+bass*16);
        core.addColorStop(0,cream);core.addColorStop(.4,gold);core.addColorStop(1,auraHexAlpha(gold,0));
        ctx.fillStyle=core;ctx.beginPath();ctx.arc(cx,cy,13+bass*16,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
        break;
      }
      // 14. Thành phố Neon: audio-driven skyline mirrored on a night sea.
      case 13:{
        const count=Math.max(12,Math.min(47,Math.floor(w/13))),gap=3,tw=w/count,base=h*.72;
        ctx.strokeStyle=auraHexAlpha(cream,.12);ctx.beginPath();ctx.moveTo(0,base);ctx.lineTo(w,base);ctx.stroke();
        for(let i=0;i<count;i++){
          const val=f[Math.min(125,(i*2)%128)]/255;
          const height=(.09+val*.83)*base,x=i*tw+gap/2,bw=tw-gap;
          ctx.fillStyle=auraHexAlpha(gold,.14+val*.43);
          ctx.fillRect(x,base-height,bw,height);
          ctx.strokeStyle=i%3?gold:amber;ctx.lineWidth=1.2;
          ctx.strokeRect(x,base-height,bw,height);
          for(let k=7;k<height-4;k+=10){
            ctx.fillStyle=auraHexAlpha(cream,.2+val*.45);
            ctx.fillRect(x+3,base-height+k,Math.max(1,bw-6),1.3);
          }
          ctx.fillStyle=auraHexAlpha(gold,.11);ctx.fillRect(x,base+4,bw,height*.16);
        }
        break;
      }
      // 15. Cực quang lỏng: six soft ribbons with spectrum-reactive peaks.
      case 14:{
        const layers=5;
        for(let l=0;l<layers;l++){
          const y0=h*(.39+l*.065),waveSpeed=(.63+l*.16),amp=h*(.095+.05*mid);
          ctx.beginPath();ctx.moveTo(0,h);
          for(let i=0;i<=65;i++){
            const x=i/65*w,bin=Math.floor(i/65*96),v=f[bin]/255;
            const y=y0-Math.sin(i*.19+now*waveSpeed+l*.75)*amp*(.45+v*.95)-v*h*.16;
            ctx.lineTo(x,y);
          }
          ctx.lineTo(w,h);ctx.closePath();
          const waveFill=ctx.createLinearGradient(0,y0-h*.2,0,h);
          waveFill.addColorStop(0,auraHexAlpha(l%2?amber:gold,.23));
          waveFill.addColorStop(.7,auraHexAlpha(l%2?gold:amber,.095));
          waveFill.addColorStop(1,auraHexAlpha(gold,0));
          ctx.fillStyle=waveFill;ctx.fill();ctx.lineWidth=1.15;
          ctx.strokeStyle=auraHexAlpha(l%2?cream:gold,.27+l*.09);ctx.stroke();
        }
        break;
      }
      // 16. Đường hầm Photon: 3D octagonal rings receding into a glowing core.
      case 15:{
        const cx=w/2,cy=h/2,edge=Math.min(h*.86,w*.36),sides=8;
        for(let ring=8;ring>=0;ring--){
          const depth=(ring+1)/9,size=edge*depth*(.72+bass*.3),rot=now*.09*(ring%2?1:-1);
          ctx.beginPath();
          for(let i=0;i<=sides;i++){
            const a=Math.PI*2*i/sides+rot,r=size*(.87+f[(i*9+ring*7)%128]/255*.19);
            const x=cx+Math.cos(a)*r,y=cy+Math.sin(a)*r;
            i?ctx.lineTo(x,y):ctx.moveTo(x,y);
          }
          ctx.closePath();ctx.strokeStyle=auraHexAlpha(ring%2?amber:gold,.16+(1-depth)*.67);
          ctx.lineWidth=1+depth*1.3;ctx.stroke();
        }
        ctx.fillStyle=auraHexAlpha(cream,.4+bass*.5);
        ctx.beginPath();ctx.arc(cx,cy,3+bass*12,0,Math.PI*2);ctx.fill();
        break;
      }
      // 17. Vũ trụ bụi sao: deterministic orbital galaxy, no per-frame allocations.
      case 16:{
        const cx=w/2,cy=h/2,amount=w<340?60:100;
        for(let i=0;i<amount;i++){
          const radius=(.1+(i*0.61803398875%1)*.9)*Math.min(w*.46,h*.55);
          const a=i*2.3999632297+now*(.09+.15*(1-radius/(h*.7)));
          const value=f[(i*7)%128]/255;
          const x=cx+Math.cos(a)*radius*(w/h>2?1.8:1.25),y=cy+Math.sin(a)*radius*.7;
          ctx.fillStyle=i%4?gold:cream;ctx.globalAlpha=.25+value*.75;
          ctx.beginPath();ctx.arc(x,y,.65+value*2.9,0,Math.PI*2);ctx.fill();
          if(i%9===0){ctx.strokeStyle=auraHexAlpha(amber,.11+value*.23);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(cx,cy);ctx.stroke();}
        }
        ctx.globalAlpha=1;arc(cx,cy,9+bass*28,auraHexAlpha(gold,.24));
        break;
      }
      // 18. Mưa Laser: drifting audio-reactive vertical streaks.
      case 17:{
        const cols=Math.max(19,Math.min(65,Math.floor(w/9)));
        for(let i=0;i<cols;i++){
          const x=(i+.5)*w/cols,amp=f[(i*3)%128]/255;
          const length=h*(.06+amp*.72),travel=((i*.618+now*(.09+amp*.19))%1)* (h+length),y=travel-length;
          const beam=ctx.createLinearGradient(x,y,x,y+length);
          beam.addColorStop(0,auraHexAlpha(gold,0));beam.addColorStop(.8,auraHexAlpha(i%3?gold:amber,.32+amp*.57));
          beam.addColorStop(1,auraHexAlpha(cream,.6+amp*.4));
          ctx.strokeStyle=beam;ctx.lineWidth=1+amp*2.3;
          ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x,travel);ctx.stroke();
          if(travel>0&&travel<h){ctx.fillStyle=cream;ctx.beginPath();ctx.arc(x,travel,.7+amp*1.5,0,Math.PI*2);ctx.fill();}
        }
        break;
      }
      // 19. Pha lê sắc màu: 3D glass capsules with layered spectral highlights.
      case 18:{
        const count=Math.max(12,Math.min(42,Math.floor(w/14))),gap=4,bw=(w-gap*(count-1))/count;
        for(let i=0;i<count;i++){
          const x=i*(bw+gap),amp=f[(i*2)%128]/255,height=Math.max(6,amp*h*.78),y=(h-height)/2;
          const color=i%4===0?cream:i%3===0?amber:gold;
          const prism=ctx.createLinearGradient(x,y,x+bw,y);
          prism.addColorStop(0,auraHexAlpha(color,.11));prism.addColorStop(.35,auraHexAlpha(color,.53));
          prism.addColorStop(.7,auraHexAlpha(cream,.76));prism.addColorStop(1,auraHexAlpha(color,.23));
          ctx.fillStyle=prism;ctx.beginPath();ctx.roundRect(x,y,Math.max(1.2,bw),height,Math.min(bw/2,7));ctx.fill();
          ctx.fillStyle=auraHexAlpha(cream,.35);ctx.fillRect(x+bw*.28,y+4,Math.max(1,bw*.15),Math.max(1,height-8));
          ctx.strokeStyle=auraHexAlpha(color,.5);ctx.lineWidth=.8;ctx.stroke();
        }
        break;
      }
      // 20. Sóng vô cực: dual Lissajous ribbons modulated by waveform and bass.
      case 19:{
        const cx=w/2,cy=h/2,rx=w*.41,ry=h*.39;
        for(let layer=0;layer<3;layer++){
          ctx.beginPath();
          const phase=now*(.31+layer*.07)+layer*.24;
          for(let i=0;i<=260;i++){
            const a=i/260*Math.PI*2,bin=i%128;
            const v=f[bin]/255,und=(t[bin]-128)/128;
            const x=cx+Math.sin(2*a+phase)*rx*(.7+v*.24);
            const y=cy+Math.sin(3*a+phase*.7+layer*.2)*ry*(.48+v*.23)+und*ry*.13;
            i?ctx.lineTo(x,y):ctx.moveTo(x,y);
          }
          ctx.closePath();ctx.strokeStyle=layer===0?cream:layer===1?gold:amber;
          ctx.lineWidth=layer===0?2.8:1.15;ctx.globalAlpha=layer===0?.83:.48;
          ctx.shadowColor=gold;ctx.shadowBlur=layer===0?9:2;ctx.stroke();ctx.shadowBlur=0;ctx.globalAlpha=1;
        }
        arc(cx,cy,2.5+bass*5,cream,true);
        break;
      }
    }
    this._updatePlaybackTime();
  }
}

class AuraPlayerCardEditor extends HTMLElement {
  constructor(){super();this.attachShadow({mode:"open"});this._config={};}
  setConfig(config){this._config={...config};this.render();}
  set hass(hass){this._hass=hass;}
  render(){
    this.shadowRoot.innerHTML=`<style>:host{display:block;padding:8px;color:var(--primary-text-color)}label{display:block;margin:12px 0;font-size:13px}select{width:100%;margin-top:5px;padding:10px;background:var(--card-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:7px}input{width:100%;margin-top:5px;padding:10px;background:var(--card-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:7px;box-sizing:border-box}</style>
      <label>Tiêu đề<input name="title" value="${escapeHTML(this._config.title||"AURA Player")}"></label>
      <label>Config entry ID (để trống nếu chỉ có một cấu hình)<input name="entry_id" value="${escapeHTML(this._config.entry_id||"")}"></label>
      <label>Theme mặc định cho dashboard<select name="theme">${Object.entries(AURA_THEMES).map(([id,p])=>`<option value="${id}" ${this._config.theme===id||(!this._config.theme&&id==="gold")?"selected":""}>${escapeHTML(p.name)} – ${escapeHTML(p.desc)}</option>`).join("")}</select></label>
      <label><input type="checkbox" name="show_visualizer" style="width:auto" ${this._config.show_visualizer!==false?"checked":""}> Hiện hiệu ứng sóng âm</label>`;
    this.shadowRoot.querySelectorAll("input,select").forEach(el=>el.addEventListener("change",()=>{
      const next={...this._config,[el.name]:el.type==="checkbox"?el.checked:el.value};this._config=next;
      this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:next},bubbles:true,composed:true}));
    }));
  }
}

if(!customElements.get("aura-player-card"))customElements.define("aura-player-card",AuraPlayerCard);
if(!customElements.get("aura-player-card-editor"))customElements.define("aura-player-card-editor",AuraPlayerCardEditor);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==="aura-player-card"))window.customCards.push({
  type:"aura-player-card",name:"AURA Player · Media Player Cloud",preview:true,
  description:"AURA cloud/local/NAS media player, Cast/DLNA, downloads, EQ and realtime FFT."
});
console.info(`%c AURA PLAYER %c v${AURA_VERSION} `,"background:#d4af37;color:#101017;font-weight:bold","background:#15151c;color:#eacc71");
