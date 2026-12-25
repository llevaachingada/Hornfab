// PROBE. A person at the HornFab browser app: open a run, press "Open in Boundary Lab", wait for the score to come back.
const {chromium} = require('playwright'), [,, port, run, out, edits] = process.argv, now = () => (Date.now()/1000).toFixed(3);
(async () => { const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1180, height: 760}, deviceScaleFactor: 2}), er = []; p.on('pageerror', e => er.push(e.message));
  for (let i = 0; i < 40; i++) try { await p.goto(`http://127.0.0.1:${port}/#/run/${run}`); break } catch { await p.waitForTimeout(300) }
  await p.waitForSelector('#blsend:not([disabled])', {timeout: 45000}); await p.waitForTimeout(1500); await p.screenshot({path: `${out}/web_1_ready.png`}); console.log(now(), 'browser: page says', await p.innerText('#blcard'));
  await p.click('#blsend'); console.log(now(), 'browser: pressed "Open in Boundary Lab"'); await p.waitForTimeout(700); console.log(now(), 'browser: page says', await p.innerText('#blcard'));
  for (let n = 1; n <= 1 + Number(edits || 0); n++) { await p.waitForFunction(n => (document.getElementById('blcard')?.innerText.match(/score/g) || []).length >= n, n, {timeout: Number(process.env.WAIT_MS || 60000)}); console.log(now(), 'browser: page says', (await p.innerText('#blcard')).replace(/\n/g, ' | ')); await p.screenshot({path: `${out}/web_${n+1}_back.png`}) }
  console.log('page errors:', er.length); await b.close() })().catch(e => { console.log('BROWSER FAILED', e.message.slice(0, 300)); process.exit(1) })
