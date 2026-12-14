// Check the visible viewport, including a WebView that reports a zoomed visual viewport.
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url');
const path=require('path'),assert=require('assert');
let browser;
(async()=>{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--no-sandbox']});
 for(const viewport of [{width:1280,height:720},{width:1920,height:1080}]){
  const context=await browser.newContext({viewport,deviceScaleFactor:2,hasTouch:true,isMobile:true});
  const page=await context.newPage();await page.goto(pathToFileURL(path.resolve('index.html')).href);await page.locator('#launch-splash').waitFor({state:'hidden'});
  const client=await context.newCDPSession(page);
  for(const zoom of [1,1.5,2]){
   await client.send('Emulation.setPageScaleFactor',{pageScaleFactor:zoom});await page.waitForTimeout(200);
   const info=await page.evaluate(()=>{const v=visualViewport,p=document.querySelector('.login-panel');const r=e=>{const b=e.getBoundingClientRect();return {left:b.left,top:b.top,right:b.right,bottom:b.bottom,width:b.width,height:b.height}};return {v:{left:v.offsetLeft,top:v.offsetTop,right:v.offsetLeft+v.width,bottom:v.offsetTop+v.height,scale:v.scale},panel:r(p),items:[...document.querySelectorAll('#host,#user,#password,.login-connect,.login-buttons button,.login-right,.qr-frame')].map(r)}});
   assert(Math.abs(info.v.scale-zoom)<.05,`zoom não aplicado ${JSON.stringify(info.v)}`);
   const within=(r,o)=>r.width>0&&r.height>0&&r.left>=o.left-1&&r.top>=o.top-1&&r.right<=o.right+1&&r.bottom<=o.bottom+1;
   assert(within(info.panel,info.v),`painel recortado ${JSON.stringify(info)}`);info.items.forEach(r=>assert(within(r,info.panel),`campo recortado ${JSON.stringify(info)}`));
  }
  await context.close();console.log(`OK: viewport visível ${viewport.width}x${viewport.height} com zoom 1, 1.5 e 2`);
 }
 await browser.close();
})().catch(async e=>{console.error(e);if(browser)await browser.close();process.exitCode=1});
