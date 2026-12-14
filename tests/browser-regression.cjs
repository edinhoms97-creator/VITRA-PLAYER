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
  assert.deepEqual(errors, []);
  await browser.close();
  console.log('OK: Chrome real — fundo, painel amplo, teclado e Home.');
})().catch(async error => { console.error(error); if (browser) await browser.close(); process.exitCode = 1; });
