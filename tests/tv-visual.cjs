// Rendered TV walkthrough. All provider content and credentials below are synthetic fixtures.
// Usage: CHROME_PATH=/path/to/chromium NODE_PATH=... node tests/tv-visual.cjs
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url');
const path=require('path'),fs=require('fs'),assert=require('assert');
const out=process.env.TV_VISUAL_DIR||'artifacts/tv-visual';fs.mkdirSync(out,{recursive:true});
let browser;
const init=()=>{
 const svg=(label,w,h,color)=>'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="${color}"/><circle cx="75%" cy="38%" r="24%" fill="#efb66b" opacity=".6"/><path d="M0 ${h*.8} Q${w*.4} ${h*.2} ${w} ${h*.75} V${h} H0" fill="#22404a"/><text x="8%" y="85%" font-family="sans-serif" font-size="${Math.round(w*.055)}" fill="white">${label}</text></svg>`);
 const poster=svg('FILME',500,750,'#833f24'),cover=svg('SERIE',500,750,'#373b8a'),logo=svg('CANAL',400,220,'#b02d27'),wall=svg('WALLPAPER HORIZONTAL',1600,900,'#4c4a65');
 window.__tvEvents=[];
 window.VitraAndroid={isTelevisionDevice:()=>true,setTvLayout:()=>{},openKeyboard:()=>{},playMini:(...a)=>__tvEvents.push(['mini',...a]),stopMini:()=>{},setPlayerContext:()=>{}};
 window.fetch=async (url)=>{const u=new URL(url),a=u.searchParams.get('action');let data;
  if(!a)data={user_info:{auth:1,status:'Active'}};
  else if(a==='get_live_streams')data=Array.from({length:18},(_,i)=>({stream_id:i+1,num:i+1,name:'Canal '+(i+1),category_id:'1',epg_channel_id:'c'+i,stream_icon:logo}));
  else if(a==='get_live_categories')data=[{category_id:'1',category_name:'Canais'}];
  else if(a==='get_vod_streams')data=Array.from({length:18},(_,i)=>({stream_id:100+i,name:'Filme '+(i+1),category_id:'2',stream_icon:poster,rating:'8.8',container_extension:'mp4'}));
  else if(a==='get_vod_categories')data=[{category_id:'2',category_name:'Cinema'}];
  else if(a==='get_series')data=Array.from({length:18},(_,i)=>({series_id:200+i,name:'Série '+(i+1),category_id:'3',cover:cover,rating:'8.5'}));
  else if(a==='get_series_categories')data=[{category_id:'3',category_name:'Séries'}];
  else if(a==='get_vod_info')data={info:{backdrop_path:[wall]}};
  else if(a==='get_series_info')data={info:{plot:'Enredo de demonstração para o teste visual.',backdrop_path:[wall]},episodes:{1:Array.from({length:12},(_,i)=>({id:500+i,title:'Episódio '+(i+1),container_extension:'mp4'})),2:[{id:700,title:'Episódio 1',container_extension:'mp4'}]}};
  else if(a==='get_short_epg')data={epg_listings:Array.from({length:15},(_,i)=>({start_timestamp:Math.floor(Date.now()/1000)+i*3600-60,stop_timestamp:Math.floor(Date.now()/1000)+(i+1)*3600,title:btoa('Programa '+(i+1)),description:btoa('Exemplo de programação')}))};
  else data=[];
  const text=JSON.stringify(data);return {ok:true,status:200,text:async()=>text,json:async()=>data};
 };
};
(async()=>{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--no-sandbox','--autoplay-policy=no-user-gesture-required']});
 for(const view of [{width:1280,height:720},{width:1920,height:1080}]){
  const ctx=await browser.newContext({viewport:view,hasTouch:false,isMobile:false,deviceScaleFactor:1});await ctx.addInitScript(init);
  const page=await ctx.newPage(),fail=[];
  await page.route('https://fixture.invalid/**',route=>route.fulfill({status:200,contentType:'video/webm',headers:{'access-control-allow-origin':'*'},body:fs.readFileSync('tests/fixtures/tv-test.webm')}));
  page.on('pageerror',e=>fail.push('pageerror: '+e.message));page.on('console',m=>{if(m.type()==='error')fail.push('console.error: '+m.text()+' @ '+JSON.stringify(m.location()))});
  page.on('requestfailed',r=>{if(['image','script'].includes(r.resourceType()))fail.push('requestfailed '+r.resourceType()+': '+r.url())});
  await page.goto(pathToFileURL(path.resolve('index.html')).href);await page.locator('#launch-splash').waitFor({state:'hidden'});
  const capture=async name=>{await page.waitForTimeout(160);await page.screenshot({path:path.join(out,`${view.width}-${name}.png`)});
   const broken=await page.evaluate(()=>[...document.images].filter(i=>i.getClientRects().length&&getComputedStyle(i).visibility!=='hidden'&&(!i.complete||i.naturalWidth===0)).map(i=>i.currentSrc.slice(0,100)));assert.deepEqual(broken,[],name+': imagem falhou');
  };
  const focused=async()=>page.evaluate(()=>{const e=document.activeElement,r=e.getBoundingClientRect(),c=getComputedStyle(e);return {action:e.dataset.a,key:e.dataset.k,rect:{x:r.x,y:r.y,right:r.right,bottom:r.bottom},shadow:c.boxShadow,outline:c.outlineColor,visible:e.offsetWidth>0&&e.offsetHeight>0}});
  const inside=async sel=>{const r=await page.locator(sel).boundingBox();assert(r&&r.x>=view.width*.05-3&&r.y>=view.height*.05-3&&r.x+r.width<=view.width*.95+3&&r.y+r.height<=view.height*.95+3,`${sel}: ${JSON.stringify(r)}`)};
  await capture('01-login');await inside('#s-login .login-panel');
  // Keyboard-only entry; no real provider or user credentials are used.
  await page.evaluate(()=>focusEl(document.querySelector('#host')));await page.keyboard.press('Enter');await page.keyboard.insertText('https://fixture.invalid');
  await page.keyboard.press('ArrowDown');assert.equal(await page.evaluate(()=>document.activeElement.id),'user');await page.keyboard.press('Enter');await page.keyboard.insertText('conta-teste');
  await page.keyboard.press('ArrowDown');assert.equal(await page.evaluate(()=>document.activeElement.id),'password');await page.keyboard.press('Enter');await page.keyboard.insertText('senha-teste');
  await page.keyboard.press('ArrowDown');assert.equal(await page.evaluate(()=>document.activeElement.dataset.a),'connect');await page.keyboard.press('Enter');
  await page.waitForFunction(()=>state.screen==='home'&&app.mode==='xtream');await page.waitForTimeout(500);
  await page.reload();await page.locator('#launch-splash').waitFor({state:'hidden'});assert.equal(await page.evaluate(()=>state.screen),'home','sessão simulada não restaurou');
  await page.waitForTimeout(500);await capture('02-home');await inside('#s-home > .panel');await inside('#s-home > .dock');
  const tabs=await page.locator('#s-home .navpill').boundingBox(),lastTab=await page.locator('#s-home .navpill .tb').last().boundingBox();assert(lastTab.x+lastTab.width<=tabs.x+tabs.width,'aba fora da barra');
  const home=await page.locator('#s-home > .panel').boundingBox(),dock=await page.locator('#s-home > .dock').boundingBox();
  const heroBefore=await page.locator('#hero').innerText();await page.waitForTimeout(5300);assert.notEqual(await page.locator('#hero').innerText(),heroBefore,'Hero deve avançar em 5 segundos');
  for(const screen of ['tv','movies','series','watch','settings']){
   await page.evaluate(s=>go(s),screen);await page.waitForTimeout(200);
   const panel=await page.locator(`#s-${screen} > .panel`).boundingBox(),d=await page.locator(`#s-${screen} > .dock`).boundingBox();
   assert.deepEqual(panel,home,screen+' moldura');assert.deepEqual(d,dock,screen+' dock');await inside(`#s-${screen} > .panel`);await inside(`#s-${screen} > .dock`);
   const tabsOk=await page.locator(`#s-${screen} .navpill`).evaluate(nav=>{const box=nav.getBoundingClientRect(),items=[...nav.querySelectorAll('.tb')].map(e=>e.getBoundingClientRect());return items.every((r,i)=>r.left>=box.left-1&&r.right<=box.right+1&&(!i||r.left>=items[i-1].right-4)) || JSON.stringify({box:box.toJSON(),items:items.map(r=>r.toJSON())})});assert.equal(tabsOk,true,screen+' abas sobrepostas: '+tabsOk);
   const f=await focused();assert(f.visible,screen+' sem foco');await capture('03-'+screen);
  }
  await page.evaluate(()=>{go('movies');focusEl(document.querySelector('#mgrid .watch-heart'))});await page.keyboard.press('Enter');await page.evaluate(()=>go('watch'));assert.equal(await page.locator('#s-watch .wcard').count(),1);await capture('03-watch-list-preenchida');
  await page.evaluate(()=>{app.favs=[CH[0].id];ACT.go({dataset:{v:'favorites'}})});await page.waitForTimeout(150);assert.equal(await page.locator('#tvgrid .tvc').count(),1);assert.equal(await page.locator('#s-tv .navpill .tb.on').getAttribute('data-v'),'favorites');assert.equal(await page.locator('#s-tv .dock .di.on').getAttribute('data-v'),'favorites');assert(await page.locator('#s-tv .navpill').evaluate(n=>{const t=[...n.querySelectorAll('.tb')].map(e=>e.getBoundingClientRect());return t.every((r,i)=>!i||r.left>=t[i-1].right-4)}),'abas favoritos sobrepostas');await capture('03-favoritos');
  await page.evaluate(()=>{ACT.go({dataset:{v:'tv'}});focusEl(document.querySelector('#tvgrid .tvc'))});let f=await focused();assert(f.shadow.includes('255, 255, 255'),JSON.stringify(f));await capture('04-tv-foco');
  await page.keyboard.press('Enter');assert.equal(await page.evaluate(()=>state.screen),'epg');await page.waitForTimeout(350);
  assert(!await page.evaluate(()=>__tvEvents.some(e=>e[0]==='mini')),'EPG não deve iniciar vídeo ao navegar');
  await page.keyboard.press('Enter');await page.waitForTimeout(100);assert(await page.evaluate(()=>__tvEvents.some(e=>e[0]==='mini')),'mini deve iniciar após seleção');
  assert.equal(await page.locator('#eright .epg-live-label').textContent(),'AO VIVO');assert.equal(await page.locator('#eright .srow p').first().textContent(),'Exemplo de programação');assert.equal(await page.locator('#eright .epg-selected-logo img').count(),1);
  await page.keyboard.press('ArrowRight');assert.equal(await page.evaluate(()=>document.activeElement.dataset.k),'mini');await page.keyboard.press('ArrowDown');assert(await page.evaluate(()=>document.activeElement.classList.contains('srow')));await capture('05-epg');
  // The native bridge is deliberately removed so the embedded HTML player can be rendered in Chromium.
  await page.evaluate(()=>{tvPreference='on';syncTvLayout();delete window.VitraAndroid;state.ch.url='https://fixture.invalid/fixture.webm';focusEl(document.querySelector('#elist .erow.cur'))});await page.keyboard.press('Enter');
  const prime=page.frameLocator('#player iframe');await prime.locator('#brand').waitFor();await page.waitForTimeout(1000);
  assert.equal(await prime.locator('#epgPanel').isVisible(),true);assert.equal(await prime.locator('#sliderLeft,#sliderRight,.vslider').count(),0);
  await prime.locator('video').evaluate(v=>v.muted=true);await prime.locator('video').evaluate(v=>v.play().catch(()=>{}));await page.waitForTimeout(400);
  const playback=await prime.locator('video').evaluate(v=>({width:v.videoWidth,time:v.currentTime,error:v.error?.message,src:v.src,network:v.networkState,ready:v.readyState}));assert(playback.width>0&&playback.time>0,JSON.stringify(playback));
  const back=await prime.locator('#backBtn').boundingBox();assert(back.x>=view.width*.05&&back.y>=view.height*.05,'controles fora da área segura');
  const panel=await prime.locator('#epgPanel').boundingBox();assert(panel.width<view.width*.38&&panel.x>view.width*.55,JSON.stringify(panel)+' EPG do player não está compacto');await capture('06-player');
  await page.locator('#player iframe').evaluate(el=>el.contentWindow.VitraPrimeBack());await page.locator('#player iframe').evaluate(el=>el.contentWindow.VitraPrimeBack());
  await page.waitForFunction(()=>!document.querySelector('#player').classList.contains('on'));
  await page.evaluate(()=>{go('movies');focusEl(document.querySelector('#mgrid .mcard'))});await page.keyboard.press('Enter');assert.equal(await page.evaluate(()=>state.screen),'mdetail');await capture('07-filme-detalhe');
  await page.evaluate(()=>{go('series');focusEl(document.querySelector('#sgrid .scard'))});await page.keyboard.press('Enter');
  await page.waitForFunction(()=>state.screen==='sdetail'&&!app.seriesLoading&&app.episodes.length>0);await page.waitForTimeout(150);
  await page.evaluate(()=>focusEl(document.querySelector('#s-sdetail .detail-actions [data-f]')));await page.keyboard.press('ArrowDown');assert.equal(await page.evaluate(()=>document.activeElement.dataset.a),'season');await page.keyboard.press('ArrowDown');assert(await page.evaluate(()=>document.activeElement.classList.contains('ep')));
  for(let i=0;i<5;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(500);await capture('07-serie-episodios');
  const ep=await focused();assert(ep.visible&&ep.rect.x>=view.width*.05&&ep.rect.right<=view.width*.95,JSON.stringify(ep));
  assert.deepEqual(fail,[],`runtime ${view.width}: ${JSON.stringify(fail)}`);await ctx.close();console.log(`OK: visual ${view.width}x${view.height} · login, sessão, telas, EPG, player e episódios`);
 }
 await browser.close();
})().catch(async e=>{console.error(e);if(browser)await browser.close();process.exitCode=1});
