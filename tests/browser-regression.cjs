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
  const positions = await page.evaluate(() => ({ recent: document.querySelector('.rc').getBoundingClientRect().right,
    hero: document.querySelector('#hero').getBoundingClientRect().left }));
  assert(positions.recent < positions.hero, 'canais recentes devem ficar à esquerda do hero');
  await page.addStyleTag({ content: '.screen.on { animation: none !important; }' });
  for (const viewport of [{width:1600,height:720}, {width:1280,height:720}, {width:1920,height:1080}]) {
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
        const cols = await page.locator(`#s-${section} .six-grid`).evaluate(el => getComputedStyle(el).gridTemplateColumns.split(' ').length);
        assert.equal(cols, 6, `${section}: grade deve ter 6 colunas`);
      }
    }
    await page.evaluate(() => go('tv')); await page.locator('#tvgrid .tvc').first().click(); await page.waitForTimeout(450);
    assert.deepEqual(await rect('#s-epg > .panel'), home, 'EPG deve usar painel da Home');
  }
  assert.deepEqual(errors, []);
  await browser.close();
  console.log('OK: Chrome real — fundo, painel amplo, teclado e Home.');
})().catch(async error => { console.error(error); if (browser) await browser.close(); process.exitCode = 1; });
