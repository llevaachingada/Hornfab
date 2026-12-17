// Live isolated-server check for the fixed-horn preview (real HTTP, no route interception).
// Server: python -c "from hornlab_search.gui.server import main; raise SystemExit(main(['--port','8799','--no-browser','--root','.']))"
const { chromium } = require('C:/Users/hunte/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const fs = require('fs'); const path = require('path'); const assert = require('assert');
const BASE = process.env.LIVE_BASE || 'http://127.0.0.1:8799';
const RUN = '20261212T181331Z-screen-fe7b79', DESIGN = 'cc2df68522be';
const SPEC = 'examples/systems/two_way_80x50_700_research.yaml';
const out = path.resolve('scratch/live_preview_browser_2026-12-14'); fs.mkdirSync(out, { recursive: true });
const summary = [];
(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--disable-gpu'] });
  for (const width of [390, 768, 1440]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await ctx.newPage();
    const errors = [], jobPosts = [], previewPosts = [], otherWrites = [], api = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => { const u = new URL(r.url()); if (u.pathname.startsWith('/api/')) api.push(r.status() + ' ' + u.pathname); });
    page.on('request', r => {
      if (r.method() !== 'POST' && r.method() !== 'PUT') return;
      const u = new URL(r.url());
      if (u.pathname === '/api/jobs') jobPosts.push(r.postData());
      else if (u.pathname === '/api/hw/fixed-preview') previewPosts.push(r.postDataJSON());
      else otherWrites.push(u.pathname);
    });
    await page.goto(`${BASE}/#/hw/new?design=${DESIGN}&run=${RUN}&step=4`, { waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(4000);
    try {
      await page.locator('#hwn-fixed-start').waitFor({ state: 'visible', timeout: 240000 });
    } catch (e) {
      const body = (await page.locator('body').innerText()).slice(-1500);
      await page.screenshot({ path: path.join(out, `fail-${width}.png`), fullPage: true });
      throw new Error(`width ${width}: start not visible. api=${JSON.stringify(api.slice(-6))} errors=${JSON.stringify(errors)} body=${body}`);
    }
    await page.locator('#hwn-fixed-start').click();
    await page.getByText(/Preview complete: \d+ drivers\./).waitFor({ timeout: 180000 });
    const text = await page.locator('body').innerText();
    const drivers = Number((text.match(/Preview complete: (\d+) drivers\./) || [])[1]);
    assert(previewPosts.length >= 1, 'no real preview POST reached the server');
    const body = previewPosts.at(-1);
    assert.equal(body.run, RUN); assert.equal(body.design, DESIGN);
    assert(!('drivers' in body), 'client must not send a driver list');
    assert.equal(jobPosts.length, 0, 'a job POST escaped during preview');
    const err = await page.evaluate(async ([run, spec]) => {
      const r = await fetch('/api/hw/fixed-preview', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ run, design: '000000000000', spec }) });
      return { status: r.status, text: (await r.text()).slice(0, 300) };
    }, [RUN, SPEC]);
    assert(err.status >= 400 && err.status < 500, `expected 4xx, got ${err.status}: ${err.text}`);
    let cancelClicked = false;
    await page.locator('#hwn-fixed-start').click();
    const cancel = page.locator('#hwn-fixed-cancel');
    try { await cancel.waitFor({ state: 'visible', timeout: 3000 }); await cancel.click(); cancelClicked = true; } catch {}
    await page.waitForTimeout(800);
    assert.equal(jobPosts.length, 0, 'a job POST escaped during cancellation');
    const overflow = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, viewport: innerWidth }));
    assert(overflow.doc <= overflow.viewport + 1, `overflow ${width}: ${JSON.stringify(overflow)}`);
    await page.screenshot({ path: path.join(out, `live-${width}.png`), fullPage: true });
    summary.push({ base: BASE, serverPid: process.env.LIVE_SERVER_PID || null, width, drivers, previewPosts: previewPosts.length, jobPosts: jobPosts.length, otherWrites,
      errorStatus: err.status, cancelClicked, overflow, pageErrors: errors });
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'summary.json'), JSON.stringify(summary, null, 2));
  console.log(JSON.stringify(summary));
})().catch(e => { console.error(e.message || e); process.exit(1); });
