// Live isolated-server check for read-only archive discovery (real HTTP, no route interception).
// Server: python -c "from hornlab_search.gui.server import main; raise SystemExit(main(['--port','8799','--no-browser','--root','.']))"
const { chromium } = require('C:/Users/hunte/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const fs = require('fs'); const path = require('path'); const assert = require('assert');
const BASE = process.env.LIVE_BASE || 'http://127.0.0.1:8799';
const SERVER_PID = process.env.LIVE_SERVER_PID || null;
const out = path.resolve('scratch/live_discovery_browser_2026-12-14'); fs.mkdirSync(out, { recursive: true });
const summary = [];
(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--disable-gpu'] });
  for (const width of [390, 768, 1440]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await ctx.newPage();
    const errors = [], jobPosts = [], discoveryPosts = [], otherWrites = [], api = [];
    let deliverReport; const reportReceived = new Promise(resolve => { deliverReport = resolve; });
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => {
      const u = new URL(r.url());
      if (u.pathname.startsWith('/api/')) api.push(r.status() + ' ' + u.pathname);
      if (u.pathname === '/api/hw/archive-discovery' && r.status() === 200) {
        r.json().then(deliverReport).catch(() => deliverReport(null));
      }
    });
    page.on('request', r => {
      if (r.method() !== 'POST' && r.method() !== 'PUT') return;
      const u = new URL(r.url());
      if (u.pathname === '/api/jobs') jobPosts.push(r.postData());
      else if (u.pathname === '/api/hw/archive-discovery') discoveryPosts.push(r.postDataJSON());
      else otherWrites.push(u.pathname);
    });
    await page.goto(`${BASE}/#/hw/discover`, { waitUntil: 'domcontentloaded' });
    await page.locator('#hwd-run').waitFor({ state: 'visible', timeout: 120000 });
    // 8 horns keeps the live CPU call short; the node lifecycle covers 12/24 and cancel.
    await page.locator('.hwd-size[data-n="8"]').click();
    await page.locator('#hwd-run').click();
    await page.getByText(/Done - \d+ observations/).waitFor({ timeout: 240000 });
    const text = await page.locator('body').innerText();
    const observations = Number((text.match(/Done - (\d+) observations/) || [])[1]);
    assert(observations >= 1, 'no observations reported');
    assert(discoveryPosts.length >= 1, 'no real archive-discovery POST reached the server');
    const sent = discoveryPosts.at(-1);
    assert.equal(sent.n, 8);
    assert(sent.spec && sent.spec.cabinet, 'the committed spec was not sent');
    assert.equal(jobPosts.length, 0, 'a job POST was made: ' + JSON.stringify(jobPosts));
    assert.deepEqual(otherWrites, [], 'unexpected write: ' + JSON.stringify(otherWrites));
    assert(text.includes('saved horns'), 'cohort table missing');
    assert(text.includes('No job was created'), 'no-dispatch status missing');
    const report = await reportReceived;
    assert(report && report.kind === 'archive-discovery-v1', 'no discovery report body captured');
    assert.equal(report.request.n, 8);
    assert.equal(report.request.scan_limit, 200, 'the scan window must be the bounded default');
    assert(report.request.budget_s >= 5 && report.request.budget_s <= 120,
      'a discovery request must stay inside the bounded budget');
    const sourceKeys = Object.keys(report.sources || {});
    assert.equal(sourceKeys.length, report.counts.observations, 'every observation needs a source');
    const frontObservations = new Set((report.groups || []).flatMap(g => g.front.map(r => r.observation)));
    for (const sha of frontObservations) {
      assert(report.sources[sha], 'a front row has no exact source: ' + sha);
      const src = report.sources[sha];
      assert(src.run && src.design && src.asset_id, 'incomplete source row: ' + JSON.stringify(src));
    }
    const firstSource = report.sources[[...frontObservations][0]];
    assert(text.includes(`${firstSource.run}/${firstSource.design}`),
      'the rendered front row does not name its exact run/design source');
    const reportRows = await page.locator('#hwd-report .hwd-table tbody tr').count();
    assert(reportRows >= 1, 'report painted no table rows');
    const overflow = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, viewport: window.innerWidth }));
    assert(overflow.doc <= overflow.viewport + 1, 'horizontal overflow: ' + JSON.stringify(overflow));
    await page.screenshot({ path: path.join(out, `discover-${width}.png`), fullPage: true });
    summary.push({ base: BASE, serverPid: SERVER_PID, width, observations, reportRows,
      discoveryPosts: discoveryPosts.length, jobPosts: jobPosts.length, otherWrites,
      sources: sourceKeys.length, frontObservations: frontObservations.size,
      request: report.request, overflow, pageErrors: errors });
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'summary.json'), JSON.stringify(summary, null, 1));
  console.log(JSON.stringify(summary));
})().catch(err => { console.error('FAIL', err && err.stack || err); process.exit(1); });
