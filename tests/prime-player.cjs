// Reference-style player, real playback adapter, and live EPG behavior.
const fs=require('fs'),assert=require('assert');
const {JSDOM,VirtualConsole}=require('jsdom');
const html=fs.readFileSync('app/src/main/assets/primeon-player.html','utf8');
const calls=[]; let paused=false, seconds=20;
const bridge={
 getBrightness:()=>.7,getVolume:()=>.8,setBrightness:x=>calls.push(['brightness',x]),setVolume:x=>calls.push(['volume',x]),
 snapshot:()=>JSON.stringify({paused,current:seconds,duration:100,videoHeight:576}),
 play:()=>{paused=false;calls.push(['play'])},pause:()=>{paused=true;calls.push(['pause'])},
 seek:x=>{seconds=x;calls.push(['seek',x])},ratio:x=>calls.push(['ratio',x]),speed:x=>calls.push(['speed',x]),
 selectItem:x=>calls.push(['item',x]),close:()=>calls.push(['close']),
 tracks:t=>JSON.stringify([{id:'0:0',label:t==='video'?'1080p':'Português',selected:true}]),
 selectTrack:(t,x)=>calls.push(['track',t,x])
};
const errors=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));
const dom=new JSDOM(html,{url:'https://local.test/',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
 w.matchMedia=()=>({matches:false});w.VitraPlayback=bridge;
 w.HTMLElement.prototype.scrollBy=function(x,y){calls.push(['scroll',y])};
 w.HTMLMediaElement.prototype.pause=()=>{};w.HTMLMediaElement.prototype.play=()=>Promise.resolve();
 Object.defineProperty(w.HTMLElement.prototype,'offsetParent',{get(){return this.parentElement}});
}});
const w=dom.window,d=w.document;const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 assert.equal(d.querySelector('#brand').textContent,'VITRA-PLAYER');
 assert(d.querySelector('#progressRow')&&d.querySelector('#bottomBar')&&d.querySelector('#centerZone'));
 w.VitraPrimeStart({mode:'movie',title:'Filme Real',items:[],index:0});await wait(550);
 assert(calls.some(x=>x[0]==='ratio'&&x[1]==='fill'),'filmes devem iniciar esticados');
 w.VitraPrimeStart({mode:'series',title:'Série Real'});assert.equal(calls.filter(x=>x[0]==='ratio').at(-1)[1],'fill','séries devem iniciar esticadas');
 assert.equal(d.querySelector('#btnPause').textContent.trim(),'','play/pause em séries não deve ter texto visível');
 w.VitraPrimeStart({mode:'movie',title:'Filme Real',items:[],index:0});await wait(550);
 assert.equal(d.querySelector('#btnPause').textContent.trim(),'','play/pause em filmes não deve ter texto visível');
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
 assert.equal(calls.filter(x=>x[0]==='ratio').at(-1)[1],'fill','canais devem iniciar esticados');
 assert(d.querySelector('#epgRows').textContent.includes('Noticiário'));assert(!d.querySelector('#epgRows').textContent.includes('Homem-Aranha'));
 assert(!d.querySelector('#sliderLeft, #sliderRight, .vslider'), 'sem controles laterais de brilho ou volume');
 assert(d.querySelector('#headRight').textContent.includes('AO VIVO'));assert(d.querySelector('#clock').textContent.match(/^\d{2}:\d{2}$/));
 await wait(550);assert.equal(d.querySelector('#live-quality').textContent,'576p');assert(!d.querySelector('#live-quality').hidden);
 const epg=[...d.querySelectorAll('#bottomLeft button')].find(x=>x.textContent.includes('EPG'));
 assert.equal(d.querySelector('#epgPanel').hidden,false);epg.click();assert.equal(d.querySelector('#epgPanel').hidden,true);epg.click();assert.equal(d.querySelector('#epgPanel').hidden,false);
 d.querySelector('#epgDown').click();assert(calls.some(x=>x[0]==='scroll'&&x[1]===100));
 w.VitraPrimeUpdateContext({title:'Outro Canal',program:'Outro Programa',epg:[{tag:'AGORA',ini:'09:00',fim:'10:00',nome:'Outro Programa'}]});
 assert(d.querySelector('#ctx').textContent.includes('Outro Canal'));assert(d.querySelector('#epgRows').textContent.includes('Outro Programa'));
 [...d.querySelectorAll('#bottomLeft button')].find(x=>x.textContent.includes('LISTA DE CANAIS')).click();
 [...d.querySelectorAll('#menu .focusable')].find(x=>x.textContent==='Outro Canal').click();
 assert(calls.some(x=>x[0]==='item'&&x[1]===1));
 const ui=d.querySelector('#ui'),app=d.querySelector('#app');
 app.click();assert(ui.classList.contains('ui-hidden'),'toque deve ocultar');
 app.click();assert(!ui.classList.contains('ui-hidden'),'toque deve mostrar');
 const key=k=>d.dispatchEvent(new w.KeyboardEvent('keydown',{key:k,bubbles:true}));
 key('Enter');assert(ui.classList.contains('ui-hidden'),'Enter deve ocultar');
 key('Enter');assert(!ui.classList.contains('ui-hidden'),'Enter deve mostrar');
 key('ArrowRight');const selected=d.activeElement;assert(selected.classList.contains('focusable'),'seta deve selecionar controle');
 w.VitraPrimeBack();assert(ui.classList.contains('ui-hidden'),'Voltar deve ocultar opções');
 assert.equal(d.activeElement.id,'app','ocultar deve retirar foco dos controles');assert(/#app:focus\s*\{\s*outline\s*:\s*none/.test(fs.readFileSync('app/src/main/assets/primeon-player.html','utf8')),'área do player não deve ganhar contorno');
 key('Enter');assert(!ui.classList.contains('ui-hidden'));
 app.click();assert(ui.classList.contains('ui-hidden'));
 const beforeClose=calls.filter(x=>x[0]==='close').length;w.VitraPrimeBack();assert.equal(calls.filter(x=>x[0]==='close').length,beforeClose+1,'Voltar com opções ocultas sai do player');
 w.VitraPrimeStart({mode:'live',title:'Canal Real'});d.querySelector('#backBtn').click();assert(calls.some(x=>x[0]==='close'));
 assert.deepEqual(errors,[]);dom.window.close();console.log('OK: layout Prime On, dados reais e comandos do player.');
})().catch(e=>{console.error(e);dom.window.close();process.exitCode=1});
