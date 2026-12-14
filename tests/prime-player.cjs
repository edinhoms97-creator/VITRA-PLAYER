// Original Prime On markup and CSS with the original UI wired to a real playback adapter.
const fs=require('fs'),assert=require('assert'),crypto=require('crypto');
const {JSDOM,VirtualConsole}=require('jsdom');
const html=fs.readFileSync('app/src/main/assets/primeon-player.html','utf8');
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
assert.equal(hash(html.split('<style>')[1].split('</style>')[0]), 'c9ec6bb9865026626cc3cec0690526136a71b37ffa5c28b4c307a513ccc69e79');
assert.equal(hash(html.split('<body>')[1].split('<script>')[0]), '863071602927c16d532c8131654da153fccbe761c5d38fd4021fab0f8b668b05');
const calls=[]; let paused=false, seconds=20;
const bridge={
 getBrightness:()=>.7,getVolume:()=>.8,setBrightness:x=>calls.push(['brightness',x]),setVolume:x=>calls.push(['volume',x]),
 snapshot:()=>JSON.stringify({paused,current:seconds,duration:100,volume:.8}),
 play:()=>{paused=false;calls.push(['play'])},pause:()=>{paused=true;calls.push(['pause'])},
 seek:x=>{seconds=x;calls.push(['seek',x])},ratio:x=>calls.push(['ratio',x]),speed:x=>calls.push(['speed',x]),
 selectItem:x=>calls.push(['item',x]),close:()=>calls.push(['close']),
 tracks:t=>JSON.stringify([{id:'0:0',label:t==='video'?'1080p':'Português',selected:true}]),
 selectTrack:(t,x)=>calls.push(['track',t,x])
};
const errors=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));
const dom=new JSDOM(html,{url:'https://local.test/',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
 w.matchMedia=()=>({matches:false});w.VitraPlayback=bridge;
 w.HTMLMediaElement.prototype.pause=()=>{};w.HTMLMediaElement.prototype.play=()=>Promise.resolve();
 Object.defineProperty(w.HTMLElement.prototype,'offsetParent',{get(){return this.parentElement}});
}});
const w=dom.window,d=w.document;const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 assert.equal(d.querySelector('#brand').textContent,'VITRA-PLAYER');
 assert(d.querySelector('#progressRow')&&d.querySelector('#bottomBar')&&d.querySelector('#centerZone'));
 w.VitraPrimeStart({mode:'movie',title:'Filme Real',items:[],index:0});await wait(550);
 assert.equal(d.querySelector('#ctx').textContent,'• Filme Real');
 assert.equal(d.querySelector('#tCur').textContent,'00:20');assert.equal(d.querySelector('#tEnd').textContent,'01:40');
 d.querySelector('#btnPause').click();assert(calls.some(x=>x[0]==='pause'));
 d.querySelector('#btnFfw').click();assert(calls.some(x=>x[0]==='seek'&&x[1]===30));
 [...d.querySelectorAll('#bottomLeft button')].find(x=>x.textContent.includes('PROPORÇÃO')).click();
 [...d.querySelectorAll('#menu .focusable')].find(x=>x.textContent.includes('Preencher')).click();
 assert(calls.some(x=>x[0]==='ratio'&&x[1]==='cover'));
 [...d.querySelectorAll('#bottomLeft button')].find(x=>x.textContent.includes('QUALIDADE')).click();
 [...d.querySelectorAll('#menu .focusable')].find(x=>x.textContent==='1080p').click();
 assert(calls.some(x=>x[0]==='track'&&x[1]==='video'&&x[2]==='0:0'));
 w.VitraPrimeStart({mode:'live',title:'Canal Real',program:'Noticiário',epg:[{tag:'AGORA',ini:'08:00',fim:'09:00',nome:'Noticiário',agora:true,pct:50}],items:[{title:'Canal Real'},{title:'Outro Canal'}],index:0});
 assert(d.querySelector('#epgRows').textContent.includes('Noticiário'));assert(!d.querySelector('#epgRows').textContent.includes('Homem-Aranha'));
 [...d.querySelectorAll('#bottomLeft button')].find(x=>x.textContent.includes('LISTA DE CANAIS')).click();
 [...d.querySelectorAll('#menu .focusable')].find(x=>x.textContent==='Outro Canal').click();
 assert(calls.some(x=>x[0]==='item'&&x[1]===1));
 d.querySelector('#backBtn').click();assert(calls.some(x=>x[0]==='close'));
 assert.deepEqual(errors,[]);dom.window.close();console.log('OK: layout Prime On, dados reais e comandos do player.');
})().catch(e=>{console.error(e);dom.window.close();process.exitCode=1});
