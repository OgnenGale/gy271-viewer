#pragma once
// Phone/PC page served by the ESP at "/". It polls /data on the same ESP.
// fake_esp.py serves the text between the HTML( and )HTML markers, so keep them.
const char PAGE_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="mk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0e1116">
<link rel="manifest" href="/manifest.json">
<link rel="icon" href="/icon-192.png">
<title>GY-271</title>
<style>
:root{color-scheme:dark;--bg:#0e1116;--card:#171c25;--ink:#e8ecf2;--mut:#9aa4b2;--ok:#2fd08a;--car:#ffb400;--bad:#ff6b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 system-ui,sans-serif}
main{max-width:560px;margin:0 auto;padding:16px 14px 32px}
h1{font-size:20px;margin:0 0 4px}#st{color:var(--mut);font-size:14px;min-height:20px}
#state{margin:14px 0;border-radius:14px;padding:22px;text-align:center;font-weight:800;font-size:34px;background:var(--card)}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.c{background:var(--card);border-radius:12px;padding:10px 12px}.c b{display:block;font-size:26px}.c span{color:var(--mut);font-size:13px}
.row{display:flex;gap:10px;align-items:center;margin:14px 0;flex-wrap:wrap}
button{font:600 16px system-ui;min-height:48px;padding:0 18px;border-radius:10px;border:0;background:#2b3442;color:var(--ink)}
button:focus-visible,input:focus-visible{outline:3px solid var(--ok);outline-offset:2px}
input{font:16px system-ui;width:90px;min-height:44px;border-radius:10px;border:1px solid #2b3442;background:var(--card);color:var(--ink);padding:0 10px}
canvas{width:100%;height:180px;background:var(--card);border-radius:12px;display:block}
details{margin-top:16px;background:var(--card);border-radius:12px;padding:12px}summary{font-weight:600;min-height:32px}
details label{display:block;margin-top:10px;color:var(--mut);font-size:14px}details input:not([type=checkbox]){display:block;width:100%;margin-top:4px}
#fst{margin-top:8px;font-size:14px;color:var(--mut)}
</style></head><body><main>
<h1>GY-271 сензор</h1><div id="st" role="status">Се поврзува…</div>
<div id="state">—</div>
<div class="grid">
<div class="c"><span>X</span><b id="x">–</b></div><div class="c"><span>Y</span><b id="y">–</b></div>
<div class="c"><span>Z</span><b id="z">–</b></div><div class="c"><span>|B|</span><b id="m">–</b></div>
<div class="c"><span>Δ од празно</span><b id="d">–</b></div><div class="c"><span>Насока °</span><b id="h">–</b></div>
<div class="c"><span>Батерија</span><b id="v">–</b></div><div class="c"><span>Батерија %</span><b id="p">–</b></div>
</div>
<div class="row"><button id="cal" type="button">Калибрирај (празно)</button>
<label>Праг Δ <input id="thr" type="number" inputmode="numeric" min="1"></label></div>
<canvas id="g" aria-label="График на X, Y, Z и |B|"></canvas>
<details id="fw"><summary>Праќај на серверот дома (Tailscale)</summary>
<label>Сервер<input id="srv" type="url"></label>
<label>ID на место<input id="spot"></label>
<label>Токен<input id="tok" type="password" autocomplete="off"></label>
<label class="row"><input id="on" type="checkbox" style="width:24px;min-height:24px"> Праќај</label>
<div id="fst" role="status"></div></details>
</main><script>
const $=id=>document.getElementById(id),H=[],N=240;
let base=JSON.parse(localStorage.getItem("base")||"null");
$("thr").value=localStorage.getItem("thr")||"150";
$("thr").onchange=()=>localStorage.setItem("thr",$("thr").value);
$("cal").onclick=()=>{const r=H.slice(-10);if(!r.length)return;
 base=["x","y","z"].map(k=>r.reduce((s,d)=>s+d[k],0)/r.length);
 localStorage.setItem("base",JSON.stringify(base));$("st").textContent="Калибрирано од "+r.length+" мерења"};
// Forward readings to the home Smart Parking server over Tailscale (POST /api/ingest/<spot>).
const F={srv:"https://ogipc.tailaaaa9d.ts.net",spot:"spot-91812745",tok:"",on:""};
for(const k in F){const el=$(k),v=localStorage.getItem("f_"+k)??F[k];
 if(el.type=="checkbox"){el.checked=v=="1";el.onchange=()=>localStorage.setItem("f_"+k,el.checked?"1":"")}
 else{el.value=v;el.onchange=()=>localStorage.setItem("f_"+k,el.value.trim())}}
let lastSent=0;
async function forward(d){
 if(!$("on").checked||Date.now()-lastSent<2000)return;lastSent=Date.now();
 const {m,...body}=d;
 try{const r=await fetch($("srv").value.replace(/\/$/,"")+"/api/ingest/"+encodeURIComponent($("spot").value),
   {method:"POST",headers:{"Content-Type":"application/json","X-Token":$("tok").value},body:JSON.stringify(body)});
  const j=await r.json().catch(()=>({}));
  $("fst").textContent=r.ok?"Пратено ✓ серверот вели: "+j.status+" ("+new Date().toLocaleTimeString()+")":"Серверот одби: "+(j.error||r.status);
 }catch(e){$("fst").textContent="Не стигнува до серверот. Дали Tailscale е вклучен на телефонот?"}}
const delta=d=>base?Math.hypot(d.x-base[0],d.y-base[1],d.z-base[2]):null;
async function tick(){
 try{const r=await fetch("/data",{cache:"no-store"});const d=await r.json();
  d.m=Math.hypot(d.x,d.y,d.z);H.push(d);if(H.length>N)H.shift();show(d);forward(d);
  $("st").textContent=d.x===0&&d.y===0&&d.z===0?"X/Y/Z се 0: можеби е QMC5883L чип":"Поврзано";
 }catch(e){$("st").textContent="Нема врска со ESP-то"}
 setTimeout(tick,500)}
function show(d){
 for(const k of["x","y","z","m"])$(k).textContent=Math.round(d[k]);
 $("h").textContent=d.heading;$("v").textContent=d.battery_volts.toFixed(2)+" V";$("p").textContent=d.battery_pct+"%";
 const dl=delta(d),t=+$("thr").value,s=$("state");
 $("d").textContent=dl==null?"–":Math.round(dl);
 if(dl==null){s.textContent="Калибрирај";s.style.background="var(--card)";s.style.color="var(--ink)"}
 else if(dl>t){s.textContent="🚗 КОЛА";s.style.background="var(--car)";s.style.color="#111"}
 else{s.textContent="ПРАЗНО";s.style.background="var(--ok)";s.style.color="#111"}
 draw()}
function draw(){const c=$("g"),w=c.width=c.clientWidth*devicePixelRatio,h=c.height=c.clientHeight*devicePixelRatio,x=c.getContext("2d");
 if(H.length<2)return;const S=[["x","#ff6b6b"],["y","#4dabf7"],["z","#51cf66"],["m","#fff"]];
 let lo=Infinity,hi=-Infinity;for(const d of H)for(const[k]of S){lo=Math.min(lo,d[k]);hi=Math.max(hi,d[k])}
 if(hi-lo<1){hi++;lo--}const p=10*devicePixelRatio;
 for(const[k,col]of S){x.beginPath();x.strokeStyle=col;x.lineWidth=(k=="m"?2:1)*devicePixelRatio;
  H.forEach((d,i)=>{const X=p+(i+N-H.length)*(w-2*p)/(N-1),Y=h-p-(d[k]-lo)*(h-2*p)/(hi-lo);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.stroke()}}
tick();
if("serviceWorker" in navigator)navigator.serviceWorker.register("/sw.js").catch(()=>{});
</script></body></html>)HTML";

const char MANIFEST_JSON[] PROGMEM = R"JSON({"name":"GY-271 сензор","short_name":"GY-271","id":"/","start_url":"/","scope":"/","display":"standalone","background_color":"#0e1116","theme_color":"#0e1116",
"icons":[{"src":"/icon-192.png","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"/icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]})JSON";

// Chrome only offers "Install" when a service worker with a fetch handler controls the page.
// It passes every request straight to the network (live data must never come from a cache).
const char SW_JS[] PROGMEM = R"JS(self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>e.respondWith(fetch(e.request)));)JS";
