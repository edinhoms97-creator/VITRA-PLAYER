// Exercise the visible remote and keyboard in the simulator itself.
const {chromium}=require('playwright-core'),{spawn}=require('child_process'),assert=require('assert');
let server,browser;
(async()=>{
 server=spawn('python3',['tools/serve-tv.py'],{env:{...process.env,PORT:'4187'},stdio:'ignore'});
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});let ready=false;
 for(let i=0;i<20&&!ready;i++){try{await page.goto('http://127.0.0.1:4187/');ready=true}catch{await new Promise(r=>setTimeout(r,100))}}
 assert(ready,'servidor não iniciou');const tv=page.frameLocator('#tv');await tv.locator('#launch-splash').waitFor({state:'hidden'});
 assert.equal((await page.request.get('http://127.0.0.1:4187/.git/config')).status(),404);
 await page.locator('[data-key=ArrowUp]').click();assert.equal(await tv.locator('body').evaluate(e=>e.ownerDocument.activeElement.id),'password');
 await page.keyboard.type('teste');assert.equal(await tv.locator('#password').inputValue(),'teste');
 await page.locator('#fullhd').click();assert.deepEqual(await page.locator('#tv').evaluate(e=>[e.contentWindow.innerWidth,e.contentWindow.innerHeight]),[1920,1080]);
 await page.locator('[data-key=ArrowDown]').click();assert.equal(await tv.locator('body').evaluate(e=>e.ownerDocument.activeElement.dataset.a),'connect');
 await page.locator('[data-key=ArrowDown]').click();
 for(let i=0;i<4&&await tv.locator('body').evaluate(e=>e.ownerDocument.activeElement.dataset.a)!=='demo';i++)await page.locator('[data-key=ArrowRight]').click();
 assert.equal(await tv.locator('body').evaluate(e=>e.ownerDocument.activeElement.dataset.a),'demo');
 await page.locator('[data-key=Enter]').click();await tv.locator('#s-home.on').waitFor();
 await page.locator('[data-key=Escape]').click();assert.equal(await tv.locator('.screen.on').getAttribute('id'),'s-home');
 await browser.close();server.kill();console.log('OK: simulador, resolução, controle e digitação.');
})().catch(async e=>{console.error(e);if(browser)await browser.close();if(server)server.kill();process.exitCode=1});
