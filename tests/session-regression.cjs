// Test restart, failed restore, explicit logout, legacy accounts and remote cancellation.
const fs=require('fs'),assert=require('assert');const {JSDOM,VirtualConsole}=require('jsdom');
const html=fs.readFileSync('index.html','utf8'),wait=ms=>new Promise(r=>setTimeout(r,ms));
const account={host:'http://provider.test',user:'conta',pass:'segredo'};
const active={isLoggedIn:true,host:account.host,user:account.user};
function open(seed,{failure=false,hang=false}={}){
 let calls=0;const errors=[],vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));
 const dom=new JSDOM(html,{url:'http://localhost:8000/',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
  Object.entries(seed).forEach(([k,v])=>w.localStorage.setItem('vitra.'+k,JSON.stringify(v)));
  Object.defineProperty(w.HTMLElement.prototype,'offsetWidth',{get:()=>100});Object.defineProperty(w.HTMLElement.prototype,'offsetHeight',{get:()=>100});
  w.CSS={escape:s=>s};w.HTMLMediaElement.prototype.pause=()=>{};w.HTMLMediaElement.prototype.load=()=>{};
  w.fetch=(url,opts={})=>{calls++;if(hang)return new Promise((resolve,reject)=>{opts.signal.addEventListener('abort',()=>{const e=new Error('cancelado');e.name='AbortError';reject(e)})});
   if(failure)return Promise.reject(new Error('indisponível'));
   const a=new URL(url).searchParams.get('action');let data;
   if(!a)data={user_info:{auth:1,status:'Active'}};
   else if(a==='get_live_streams')data=[{stream_id:1,name:'Canal',category_id:'1'}];
   else if(a==='get_live_categories')data=[{category_id:'1',category_name:'TV'}];
   else data=[];
   return Promise.resolve({ok:true,status:200,text:async()=>JSON.stringify(data)});
  };
 }});return {dom,w:dom.window,d:dom.window.document,errors,calls:()=>calls};
}
(async()=>{
 let t=open({accounts:[account],activeAccount:active});await wait(250);
 assert.equal(t.d.querySelector('.screen.on').id,'s-home','reabrir deve autenticar e abrir Home');
 assert.equal(t.w.eval('app.mode'),'xtream');assert.equal(t.w.eval('app.session.user'),'conta');
 assert.equal(t.d.querySelector('#topbar .st b').textContent,'CONECTADO');assert(t.d.querySelector('#topbar .st').classList.contains('status-connected'));
 await wait(750);assert(t.d.querySelector('#launch-splash').hidden,'splash deve desaparecer');
 t.w.go('settings');const logout=t.d.querySelector('[data-a=disconnect]');assert(logout);logout.click();
 assert.equal(t.d.querySelector('.screen.on').id,'s-login');assert.equal(JSON.parse(t.w.localStorage.getItem('vitra.activeAccount')).isLoggedIn,false);
 assert.equal(t.d.querySelector('#topbar .st b').textContent,'OFFLINE');assert(t.d.querySelector('#topbar .st').classList.contains('status-offline'));
 assert.equal(JSON.parse(t.w.localStorage.getItem('vitra.accounts')).length,1,'listas salvas não devem ser apagadas');
 const loggedOut=JSON.parse(t.w.localStorage.getItem('vitra.activeAccount'));t.dom.window.close();
 t=open({accounts:[account],activeAccount:loggedOut});await wait(250);assert.equal(t.calls(),0,'logout não deve reconectar');assert.equal(t.d.querySelector('.screen.on').id,'s-login');t.dom.window.close();
 t=open({accounts:[account],activeAccount:active},{failure:true});await wait(250);
 assert.equal(t.d.querySelector('.screen.on').id,'s-login');assert.equal(t.d.querySelector('#topbar .st b').textContent,'OFFLINE');assert.equal(JSON.parse(t.w.localStorage.getItem('vitra.activeAccount')).isLoggedIn,true,'erro de rede não deve apagar sessão');assert(t.d.querySelector('#login-status').textContent.includes('Falha'));
 assert(t.d.querySelector('[data-a=disconnect]'),'usuário pode desconectar após falha');t.dom.window.close();
 t=open({accounts:[account]});await wait(250);assert.equal(t.d.querySelector('.screen.on').id,'s-home','migração deve restaurar a conta mais recente');assert.equal(JSON.parse(t.w.localStorage.getItem('vitra.activeAccount')).isLoggedIn,true);t.dom.window.close();
 t=open({accounts:[account],activeAccount:active},{hang:true});await wait(50);assert(!t.d.querySelector('#cancel-restore').hidden);
 t.d.dispatchEvent(new t.w.KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await wait(100);
 assert(t.d.querySelector('#launch-splash').hidden);assert.equal(t.d.querySelector('.screen.on').id,'s-login');assert.equal(JSON.parse(t.w.localStorage.getItem('vitra.activeAccount')).isLoggedIn,true);t.dom.window.close();
 console.log('OK: sessão salva, restauração, falha, logout e cancelamento.');
})().catch(e=>{console.error(e);process.exitCode=1});
