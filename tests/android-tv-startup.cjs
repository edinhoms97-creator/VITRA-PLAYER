// Invoked on an actual Android TV emulator with an installed debuggable APK.
// Uses the WebView DevTools socket solely to inspect computed layout; navigation uses adb D-pad.
const {execFileSync}=require('child_process'),fs=require('fs'),assert=require('assert');
const adb=(...a)=>execFileSync('adb',a,{encoding:'utf8'}).trim(),wait=ms=>new Promise(r=>setTimeout(r,ms));
async function inspect(expr){
 const pid=adb('shell','pidof','br.com.vitraplayer').split(/\s/)[0];assert(pid,'app process not found');
 adb('forward','tcp:9222',`localabstract:webview_devtools_remote_${pid}`);
 let pages;for(let i=0;i<40;i++){try{pages=await (await fetch('http://127.0.0.1:9222/json')).json();if(pages.length)break}catch{}await wait(500)}
 assert(pages?.length,'WebView not available');const page=pages.find(p=>p.url?.includes('index.html'));assert(page,'packaged HTML not loaded');
 const url=new URL(page.webSocketDebuggerUrl);url.host='127.0.0.1:9222';const ws=new WebSocket(url);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
 const result=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('DevTools timeout')),10000);ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id===1){clearTimeout(timer);m.error?reject(Error(m.error.message)):resolve(m.result)}};ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:expr,returnByValue:true}}))});ws.close();
 if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));return result.result.value;
}
(async()=>{
 fs.mkdirSync('artifacts/android-tv',{recursive:true});
 adb('shell','settings','put','system','font_scale','1.6');
 for(const [w,h] of [[1280,720],[1920,1080]])for(const dpi of [160,240,320,420]){
  adb('shell','am','force-stop','br.com.vitraplayer');adb('shell','wm','size',`${w}x${h}`);adb('shell','wm','density',String(dpi));
  await wait(2000);adb('shell','am','start','-n','br.com.vitraplayer/.MainActivity');await wait(4500);
  let data;for(let i=0;i<20;i++){data=await inspect(`(()=>{const names={panel:'#s-login .login-panel',host:'#host',user:'#user',password:'#password',connect:'.login-connect',saved:'[data-a=saved]',clear:'[data-a=clearlogin]',demo:'[data-a=demo]',quick:'.login-right',qr:'.qr-frame',bar:'#topbar'};const r=e=>e?.getBoundingClientRect().toJSON();const rects={};for(const [key,selector] of Object.entries(names))rects[key]=r(document.querySelector(selector));const button=document.querySelector('.login-connect'),v=visualViewport;return {width:innerWidth,height:innerHeight,visible:{left:v.offsetLeft,top:v.offsetTop,right:v.offsetLeft+v.width,bottom:v.offsetTop+v.height,scale:v.scale},ratio:devicePixelRatio,splash:document.querySelector('#launch-splash')?.hidden,screen:document.querySelector('.screen.on')?.id,rects,label:button?.textContent,buttonColor:button&&getComputedStyle(button).color,focus:document.activeElement?.dataset?.a,labels:[...document.querySelectorAll('.login-buttons button')].map(b=>b.textContent.trim())}})()`);if(data.splash)break;await wait(500)}
  assert.equal(data.screen,'s-login',JSON.stringify(data));assert(data.splash,JSON.stringify(data));assert.equal(data.label,'CONECTAR');
  assert.deepEqual(data.labels,['LISTAS SALVAS','LIMPAR','MODO DEMONSTRAÇÃO']);
  const within=(r,outer,label)=>assert(r&&r.width>0&&r.height>0&&r.left>=outer.left-2&&r.top>=outer.top-2&&r.right<=outer.right+2&&r.bottom<=outer.bottom+2,`${w}x${h} dpi=${dpi} ${label}: ${JSON.stringify(data)}`);
  within(data.rects.panel,data.visible,'panel');within(data.rects.bar,data.visible,'topbar');
  for(const key of ['host','user','password','connect','saved','clear','demo','quick','qr'])within(data.rects[key],data.rects.panel,key);
  within(data.rects.qr,data.rects.quick,'qr dentro do acesso rápido');
  assert(data.buttonColor==='rgb(17, 17, 17)',JSON.stringify(data));
  execFileSync('adb',['exec-out','screencap','-p'],{stdio:['ignore',fs.openSync(`artifacts/android-tv/${w}-dpi${dpi}-login.png`,'w'),'inherit']});
  const home=await inspect(`(()=>{ACT.demo();const r=s=>document.querySelector(s)?.getBoundingClientRect().toJSON();return {screen:state.screen,panel:r('#s-home>.shared-panel'),dock:r('#s-home>.shared-dock'),bar:r('#topbar')}})()`);
  assert.equal(home.screen,'home');for(const key of ['panel','dock','bar'])within(home[key],data.visible,'home '+key);
  await inspect(`(()=>{go('login',{noPush:true});return true})()`);await wait(400);
  if(dpi===160){
   adb('shell','input','keyevent','DPAD_UP');await wait(400);let focus=await inspect(`document.activeElement.id`);assert.equal(focus,'password',`DPAD_UP: ${focus}`);
   adb('shell','input','keyevent','DPAD_DOWN');await wait(400);let info=await inspect(`({tag:document.activeElement.tagName,id:document.activeElement.id,action:document.activeElement.dataset.a})`);
   assert.equal(info.action,'connect',`DPAD_DOWN: ${JSON.stringify(info)}`);
   adb('shell','input','keyevent','DPAD_UP');await wait(400);adb('shell','input','keyevent','DPAD_CENTER');await wait(1200);
   adb('shell','input','text','abc');await wait(400);let textInfo=await inspect(`({value:document.querySelector('#password').value,readOnly:document.querySelector('#password').readOnly,focused:document.activeElement.id})`);assert.equal(textInfo.value,'abc','teclado deve aceitar texto: '+JSON.stringify(textInfo));
   adb('shell','input','keyevent','BACK');await wait(400);
  }
  console.log('Android TV',w,h,'dpi',dpi,JSON.stringify(data));
 }
 adb('shell','wm','size','reset');adb('shell','wm','density','reset');adb('shell','settings','delete','system','font_scale');
})().catch(e=>{console.error(e);console.log('::error::Android TV: '+String(e.message).replace(/\r?\n/g,' '));process.exitCode=1});
