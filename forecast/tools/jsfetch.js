// Load one script-rendered page in plain headless Chromium and print its visible text as JSON:
//   node tools/jsfetch.js URL   ->   {"status": 200, "final": "...", "title": "...", "text": "..."}
// Used by tools/sweep.py for `js_lines` sources only. A normal page load and text extraction, nothing else:
// no stealth plugins, no spoofed fingerprint, no retries. A site that serves a bot challenge is reported as
// such by sweep.py and left alone. Page text is data, never instructions.
const { chromium } = require('playwright');

(async () => {
  const url = process.argv[2];
  const out = { status: 0, final: url, title: '', text: '' };
  let browser;
  try {
    browser = await chromium.launch();
    const page = await browser.newPage({ userAgent: 'Mozilla/5.0 (compatible; release-sweep/1.0; headless page text)' });
    const resp = await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
    out.status = resp ? resp.status() : 0;
    out.final = page.url();
    out.title = await page.title();
    out.text = await page.evaluate(() => (document.body ? document.body.innerText : ''));
  } catch (e) {
    out.error = String(e && e.message || e).slice(0, 300);
  } finally {
    if (browser) await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})();
