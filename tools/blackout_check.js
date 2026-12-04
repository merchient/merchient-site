// The browser half of tools/blackout_check.py (paste K4, AUDIT changes, 4 Dec 2026). Do not run it alone; run
//   python3 tools/blackout_check.py
// Arguments: <site folder> <test files folder> <out folder>. Playwright answers every request for
// http://127.0.0.1:8744/ from the site folder (a git archive of what a push publishes), as GitHub Pages would, and
// records every request the browser makes, page and worker alike. For each test file: open /blackout/, wait until the
// page has loaded and the network is idle (the mark), choose the file, drag a box a little outside each secret, save
// the copy. It prints one JSON report: the requests before and after the mark for each file (after the mark there must
// be none), the console errors, and where each saved copy went.
// Playwright: PLAYWRIGHT_MODULE if set, else the copy in ~/code/merchient-app/extension/node_modules (Chrome itself is
// the installed Google Chrome, channel 'chrome').
const os = require('os');
const path = require('path');
const fs = require('fs');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE
  || path.join(os.homedir(), 'code', 'merchient-app', 'extension', 'node_modules', 'playwright'));

const ROOT = path.resolve(process.argv[2]);
const FIX = path.resolve(process.argv[3]);
const OUT = path.resolve(process.argv[4]);
const BASE = 'http://127.0.0.1:8744/';
const boxes = JSON.parse(fs.readFileSync(path.join(FIX, 'boxes.json'), 'utf8'));
const FILES = Object.keys(boxes).filter((k) => k !== 'secrets');
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.png': 'image/png' };
const fileFor = (u) => {
  let p = decodeURIComponent(new URL(u).pathname).replace(/^\/+/, '');
  if (p === '' || p.endsWith('/')) p += 'index.html';
  const f = path.resolve(ROOT, p);
  return f.startsWith(ROOT + path.sep) ? f : null;
};

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const report = { browser: 'Google Chrome ' + browser.version(), files: [] };
  for (const name of FILES) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
    const log = [];
    let marked = false;
    ctx.on('request', (r) => log.push({ after: marked, url: r.url(), type: r.resourceType() }));
    await ctx.route('**/*', (route) => {
      const u = route.request().url();
      if (!u.startsWith(BASE)) return route.abort();
      const f = fileFor(u);
      if (!f || !fs.existsSync(f) || !fs.statSync(f).isFile()) return route.fulfill({ status: 404, body: 'no' });
      return route.fulfill({ status: 200, path: f, contentType: TYPES[path.extname(f)] || 'application/octet-stream' });
    });
    const page = await ctx.newPage();
    const errors = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push(String(e)));
    await page.goto(BASE + 'blackout/', { waitUntil: 'load' });
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
    marked = true;
    await page.setInputFiles('#bo-file', path.join(FIX, name));
    // (waitForFunction would evaluate a string in the page, which the page's own policy refuses; a locator does not)
    await page.locator('#bo-status', { hasText: 'is open' }).waitFor({ timeout: 30000 });
    const canvas = page.locator('canvas.bo-canvas').first();
    const r = await canvas.boundingBox();
    const size = await canvas.evaluate((c) => [c.width, c.height]);
    const spec = boxes[name];
    const list = Array.isArray(spec) ? spec
      : spec.boxes.map(([x, y, w, h]) => [x * size[0] / spec.page_points[0], y * size[1] / spec.page_points[1],
        w * size[0] / spec.page_points[0], h * size[1] / spec.page_points[1]]);
    const pad = 4; // canvas pixels outside the secret on every side
    for (const [x, y, w, h] of list) {
      const toCss = (px, py) => [r.x + (px * r.width) / size[0], r.y + (py * r.height) / size[1]];
      const [x0, y0] = toCss(x - pad, y - pad);
      const [x1, y1] = toCss(x + w + pad, y + h + pad);
      await page.mouse.move(x0, y0);
      await page.mouse.down();
      await page.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, { steps: 3 });
      await page.mouse.move(x1, y1, { steps: 3 });
      await page.mouse.up();
    }
    const [download] = await Promise.all([page.waitForEvent('download'), page.click('#bo-save')]);
    const saved = path.join(OUT, name.replace(/\./g, '_') + '--' + download.suggestedFilename());
    await download.saveAs(saved);
    await page.waitForTimeout(300);
    report.files.push({
      file: name, canvas: size, boxes_drawn: list.length, saved,
      requests_while_loading: log.filter((l) => !l.after).map((l) => l.type + ' ' + l.url.replace(BASE, '/')),
      requests_after_load: log.filter((l) => l.after && !l.url.startsWith('blob:') && !l.url.startsWith('data:'))
        .map((l) => l.type + ' ' + l.url),
      console_errors: errors,
    });
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(report));
})().catch((e) => { console.error(e); process.exit(2); });
