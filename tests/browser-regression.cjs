// Smoke test in real Chromium; Chrome path is supplied by the CI runner.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('url');
const path = require('path');
const assert = require('assert');
let browser;
(async () => {
  browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH, args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 720 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(pathToFileURL(path.resolve('index.html')).href);
  await page.addStyleTag({ content: '.screen.on { animation: none !important; }' });
  const loginBox = await page.evaluate(() => { const field=document.querySelector('.login-input').getBoundingClientRect(); const button=document.querySelector('.login-connect'); button.focus(); const b=button.getBoundingClientRect(); return { fw:field.width, fh:field.height, bx:b.x, fx:field.x, bw:b.width, bh:b.height, text:button.textContent.trim() }; });
  assert.equal(loginBox.text, 'CONECTAR');
  assert(Math.abs(loginBox.fw-loginBox.bw)<0.1 && Math.abs(loginBox.fh-loginBox.bh)<0.1 && Math.abs(loginBox.fx-loginBox.bx)<0.1, JSON.stringify(loginBox));
  const before = await page.evaluate(() => {
    const stage = document.querySelector('#stage'), panel = document.querySelector('.login-panel'), bg = document.querySelector('#viewport');
    const p = panel.getBoundingClientRect(), b = bg.getBoundingClientRect();
    return { scale: getComputedStyle(stage).transform, panelWidth: p.width, panelLeft: p.left, panelRight: p.right,
      bgWidth: b.width, bgHeight: b.height, background: getComputedStyle(bg).backgroundSize, shadow: getComputedStyle(panel).boxShadow };
  });
  assert.equal(before.bgWidth, 1600); assert.equal(before.bgHeight, 720); assert(before.background.split(',').every(x => x.trim() === 'cover'));
  assert(before.panelWidth > 1400 && before.panelLeft >= 0 && before.panelRight <= 1600, JSON.stringify(before));
  assert.notEqual(before.shadow, 'none');
  await page.locator('#host').focus(); await page.locator('#host').fill('http://example.test');
  await page.setViewportSize({ width: 1600, height: 300 }); await page.waitForTimeout(200);
  const after = await page.evaluate(() => ({ scale: getComputedStyle(document.querySelector('#stage')).transform,
    bottom: document.querySelector('#host').getBoundingClientRect().bottom, value: document.querySelector('#host').value }));
  assert.equal(after.scale, before.scale, 'a abertura do teclado não deve alterar a escala');
  assert(after.bottom <= 300, 'o campo focado deve ficar visível');
  await page.keyboard.press('Escape'); assert.equal(await page.locator('#host').inputValue(), 'http://example.test');
  await page.setViewportSize({ width: 1600, height: 720 });
  await page.locator('[data-a=demo]').click();
  await page.evaluate(() => { M[0].img='data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="100" height="200"%3E%3Crect width="100" height="200" fill="red"/%3E%3C/svg%3E'; go('home'); });
  const artwork=await page.locator('#hero .poster-main').evaluate(el=>({fit:getComputedStyle(el).objectFit, filter:getComputedStyle(el).filter}));
  assert.equal(artwork.fit, 'contain'); assert.equal(artwork.filter, 'none');
  const positions = await page.evaluate(() => ({ recent: document.querySelector('.rc').getBoundingClientRect().right,
    hero: document.querySelector('#hero').getBoundingClientRect().left }));
  assert(positions.recent < positions.hero, 'canais recentes devem ficar à esquerda do hero');
  // A remote can reach the season and horizontally scroll to any rendered episode.
  await page.evaluate(() => go('series'));
  await page.locator('#sgrid .scard').first().click();
  await page.waitForTimeout(450);
  await page.keyboard.press('ArrowDown'); assert.equal(await page.evaluate(() => document.activeElement.dataset.a), 'season');
  await page.keyboard.press('ArrowDown'); assert(await page.evaluate(() => document.activeElement.classList.contains('ep')));
  const firstEpisode = await page.evaluate(() => document.activeElement.dataset.k);
  await page.keyboard.press('ArrowRight'); assert.notEqual(await page.evaluate(() => document.activeElement.dataset.k), firstEpisode);
  const episodeVisibility=await page.evaluate(() => { const e=document.activeElement.getBoundingClientRect(), s=document.querySelector('#s-sdetail .detail-scroll').getBoundingClientRect(); return { top:e.top, bottom:e.bottom, scrollTop:s.top, scrollBottom:s.bottom }; });
  assert(episodeVisibility.top>=episodeVisibility.scrollTop-2 && episodeVisibility.bottom<=episodeVisibility.scrollBottom+2, JSON.stringify(episodeVisibility));
  await page.evaluate(() => go('home'));
  const gridColumns = [];
  for (const viewport of [{width:1280,height:720}, {width:1600,height:720}, {width:2000,height:720}]) {
    await page.setViewportSize(viewport); await page.waitForTimeout(450);
    await page.evaluate(() => go('home')); await page.waitForTimeout(400);
    const rect = selector => page.locator(selector).evaluate(el => { const r=el.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; });
    const home = await rect('#s-home > .panel');
    const dock = await rect('#s-home > .dock');
    for (const section of ['tv','movies','series','watch','settings']) {
      await page.evaluate(name => go(name), section); await page.waitForTimeout(400);
      const actualPanel = await rect(`#s-${section} > .panel`);
      assert.deepEqual(actualPanel, home, `${section}: painel ${JSON.stringify(actualPanel)} diferente da Home ${JSON.stringify(home)}`);
      assert.deepEqual(await rect(`#s-${section} > .dock`), dock, `${section}: dock diferente da Home`);
      if (['tv','movies','series','watch'].includes(section)) {
        const layout = await page.locator(`#s-${section} .six-grid`).evaluate(el => {
          const css=getComputedStyle(el), cols=css.gridTemplateColumns.split(' ').length;
          const available=el.clientWidth-parseFloat(css.paddingLeft)-parseFloat(css.paddingRight);
          const expected=Math.max(1,Math.floor((available+parseFloat(css.columnGap))/(175+parseFloat(css.columnGap))));
          return { cols, expected };
        });
        assert.equal(layout.cols, layout.expected, `${section}: quantidade de colunas deve caber no espaço`);
        if (section === 'tv') gridColumns.push(layout.cols);
        if (section !== 'watch') {
          const card = page.locator(`#s-${section} .${section==='tv'?'tvc':section==='movies'?'mcard':'scard'}`).first();
          const data = await card.evaluate(el => {
            const r=el.getBoundingClientRect();
            const art=el.querySelector('.lgb,.art');
            if(art && art.classList.contains('art')){const image=document.createElement('img');image.style.filter='grayscale(1)';art.appendChild(image);}
            const image=art && art.querySelector('img');
            return { ratio:r.height/r.width, filter:getComputedStyle(art).filter, imageFilter:image?getComputedStyle(image).filter:'none' };
          });
          assert(Math.abs(data.ratio-(section==='tv'?1.08:1.32))<.02, JSON.stringify(data));
          assert.equal(data.filter, 'none'); assert.equal(data.imageFilter, 'none');
        }
      }
    }
    await page.evaluate(() => { CH.forEach(c=>{c.epgId=c.id;app.xml[c.id]=[{start:Date.now()-100000,end:Date.now()+100000,n:'Programa',d:''}]}); go('tv') });
    await page.locator('#tvgrid .tvc').first().click(); await page.waitForTimeout(450);
    assert.equal(await page.locator('#epg-video-box .chip').count(),0);
    assert.equal(await page.locator('#eright .epg-live-label').textContent(),'AO VIVO');
    const logo=page.locator('#eright .epg-selected-logo'); assert.equal(await logo.count(),1);
    const geometry=await page.evaluate(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),logo=r('#eright .epg-selected-logo'),video=r('#epg-video-box'),card=r('#eright .mini');return {logo,video,card}});
    assert(geometry.logo.left>=geometry.video.right && geometry.logo.right<=geometry.card.right, 'logo deve ficar fora do vídeo e dentro do cartão');
    await page.keyboard.press('ArrowRight'); assert.equal(await page.evaluate(() => document.activeElement.dataset.k),'mini');
    await page.keyboard.press('ArrowDown'); assert(await page.evaluate(() => document.activeElement.classList.contains('srow')));
    await page.keyboard.press('ArrowLeft'); assert(await page.evaluate(() => document.activeElement.classList.contains('erow')));
    assert.deepEqual(await rect('#s-epg > .panel'), home, 'EPG deve usar painel da Home');
  }
  assert(gridColumns[2] > gridColumns[0], `colunas devem se adaptar ao espaço: ${gridColumns}`);
  assert.deepEqual(errors, []);
  await browser.close();
  console.log('OK: Chrome real — fundo, painel amplo, teclado e Home.');
})().catch(async error => { console.error(error); if (browser) await browser.close(); process.exitCode = 1; });
