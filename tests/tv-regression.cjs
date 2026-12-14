// TV layout, overscan, 5-way navigation, and fullscreen player in Chromium.
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url');
const path=require('path'),assert=require('assert');
let browser;
(async()=>{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1280,height:720}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.resolve('index.html')).href);
 await page.addStyleTag({content:'.screen.on{animation:none!important}'});
 await page.locator('#launch-splash').waitFor({state:'hidden'});
 assert.deepEqual(await page.locator('.login-buttons button').allTextContents(),['LISTAS SALVAS','LIMPAR','MODO DEMONSTRAÇÃO']);
 assert.equal(await page.locator('[data-a=eye]').textContent(),'MOSTRAR');
 await page.locator('[data-a=eye]').click();assert.equal(await page.locator('#password').getAttribute('type'),'text');
 assert.equal(await page.locator('[data-a=eye]').textContent(),'OCULTAR');
 // Simulate Android TV detection; the native bridge provides these methods.
 await page.evaluate(()=>{window.VitraAndroid={isTelevisionDevice:()=>true,setTvLayout:v=>window.tvSet=v,openKeyboard:()=>window.tvKeyboard=true};syncTvLayout()});
 assert.equal(await page.evaluate(()=>window.tvSet),true);
 await page.locator('#host').focus();await page.keyboard.press('Enter');assert.equal(await page.evaluate(()=>window.tvKeyboard),true);
 await page.locator('#host').blur();await page.waitForTimeout(200);
 const within=async(selector,view)=>{
  const r=await page.locator(selector).evaluate(e=>{const r=e.getBoundingClientRect();return {x:r.left,y:r.top,right:r.right,bottom:r.bottom}});
  assert(r.x>=view.width*.05-2&&r.y>=view.height*.05-2&&r.right<=view.width*.95+2&&r.bottom<=view.height*.95+2,`${selector} ${JSON.stringify(r)} em ${JSON.stringify(view)}`);
 };
 for(const view of [{width:1280,height:720},{width:1920,height:1080},{width:3840,height:2160}]){
  await page.setViewportSize(view);await page.waitForTimeout(200);
  await page.evaluate(()=>go('login',{noPush:true}));await within('#s-login .login-panel',view);
  await page.evaluate(()=>{ACT.demo();tvPreference='on';syncTvLayout();delete window.VitraAndroid});
  for(const screen of ['home','tv','movies','series','watch','settings','mdetail','sdetail']){
   await page.evaluate(name=>go(name,{noPush:true}),screen);await page.waitForTimeout(75);
   await within(`#s-${screen} > .panel`,view);await within(`#s-${screen} > .dock`,view);
   assert(await page.evaluate(()=>document.activeElement!==document.body),`${screen}: falta foco inicial`);
  }
  await page.evaluate(()=>go('tv',{noPush:true}));await page.locator('#tvgrid .tvc').first().click();
  await within('#s-epg > .panel',view);await within('#s-epg > .dock',view);
  // Player remains full-bleed, controls are inside the TV safe area.
  await page.evaluate(()=>playURL('https://video.test/live.mp4','Canal'));
  const player=page.frameLocator('#player iframe');await player.locator('#brand').waitFor();
  await page.waitForFunction(()=>document.querySelector('#player iframe')?.contentDocument?.documentElement.classList.contains('tv-safe'));
  const playerRect=await page.locator('#player').boundingBox();assert.equal(playerRect.width,view.width);assert.equal(playerRect.height,view.height);
  for(const s of ['#header','#bottomBar','#epgPanel']){
   if(!await player.locator(s).isVisible())continue;
   const r=await player.locator(s).boundingBox();
   assert(r.x>=view.width*.05-2&&r.y>=view.height*.05-2&&r.x+r.width<=view.width*.95+2&&r.y+r.height<=view.height*.95+2,`player ${s} ${JSON.stringify(r)}`);
  }
  await player.locator('#backBtn').click();
  await page.evaluate(()=>{window.VitraAndroid={isTelevisionDevice:()=>true,setTvLayout:v=>window.tvSet=v};syncTvLayout()});
 }
 await page.evaluate(()=>{tvPreference='auto';syncTvLayout();go('settings',{noPush:true})});
 await page.locator('[data-a=tvlayout]').click();assert.equal(await page.evaluate(()=>tvPreference),'on');
 await page.reload();await page.locator('#launch-splash').waitFor({state:'hidden'});
 assert.equal(await page.evaluate(()=>tvLayoutEnabled()),true,'preferência TV deve persistir');
 // Five-way remote can move focus across login actions and activate demo.
 await page.locator('[data-a=clearlogin]').focus();await page.keyboard.press('ArrowRight');
 assert.equal(await page.evaluate(()=>document.activeElement.dataset.a),'demo');await page.keyboard.press('Enter');
 assert.equal(await page.evaluate(()=>state.screen),'home');
 assert.deepEqual(errors,[]);await browser.close();console.log('OK: TV 720p/1080p/4K, margens, player, foco e controle remoto.');
})().catch(async e=>{console.error(e);if(browser)await browser.close();process.exitCode=1});
