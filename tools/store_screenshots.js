// Store screenshots of the app build: node tools/store_screenshots.js URL OUT_DIR [WIDTHxHEIGHT]
// (Windows 1920x1080, Fire tablets 1920x1200). Needs puppeteer-core and Chrome.
const puppeteer = require('puppeteer-core');
const [,, base, out, size] = process.argv;
const [W, H] = (size || '1920x1080').split('x').map(Number);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true,
    args: ['--no-sandbox', '--force-dark-mode', '--font-render-hinting=none'] });
  const p = await b.newPage();
  p.on('console', (m) => { if (m.type() === 'error') console.log('console:', m.text()); });
  p.on('pageerror', (e) => console.log('pageerror:', e.message));
  async function shot(name, w, h) { await sleep(400); await p.screenshot({ path: `${out}/${name}.png` }); console.log('shot', name, w, h); }
  async function open(w, h) {
    await p.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
    await p.goto(base, { waitUntil: 'load' });
    await p.evaluate(() => { const d = document.getElementById('terms'); const ok = document.getElementById('termsOk'); if (d && d.open && ok) ok.click(); });
    await p.waitForFunction(() => document.documentElement.dataset.qcReady === '1', { timeout: 120000 });
  }
  async function card(title) {
    await p.evaluate((t) => { [...document.querySelectorAll('.card')].find((c) => c.textContent.includes(t)).click(); }, title);
    await sleep(800);
  }
  async function tab(t) {
    await p.evaluate((t) => { const b = [...document.querySelectorAll('#chips button, .chips button')].find((x) => x.textContent.trim() === t); if (b) b.click(); }, t);
    await sleep(800);
  }
  await open(W, H);
  await shot('01-home', W, H);
  await card('Stairs'); await tab('Stairs');
  await shot('02-stairs', W, H);
  await card === null;
  await p.evaluate(() => document.querySelector('.back') && document.querySelector('.back').click()); await sleep(500);
  await card('Ramps');
  await p.evaluate(() => window.scrollTo(0, 0));
  await shot('03-ramp', W, H);
  await p.evaluate(() => document.querySelector('.back') && document.querySelector('.back').click()); await sleep(500);
  await card('Calculator');
  await p.evaluate(() => { const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === 'Feet-Inch'); if (b) b.click(); });
  await sleep(500);
  await p.keyboard.type(`12'6"+3'4"`, { delay: 60 });
  await p.keyboard.press('Enter');
  await shot('04-feet-inch', W, H);
  await open(H, W);
  await card('Retaining');
  await shot('05-retaining-portrait', H, W);
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
