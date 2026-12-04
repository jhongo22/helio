const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('C:/Users/jngonzalez/AppData/Roaming/npm/node_modules/@playwright/cli/node_modules/playwright-core');

const ROOT = 'D:\\Jhongo\\COSAS DE GCRISK\\demos-autonomek\\helio-co';
const RAW = path.join(ROOT, '_raw');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.woff2': 'font/woff2',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.webmanifest': 'application/manifest+json',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      const rel = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
      const fullPath = path.join(ROOT, rel);
      if (!fullPath.startsWith(ROOT) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
        res.writeHead(404);
        res.end('Not found');
        return;
      }
      const ext = path.extname(fullPath).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fullPath).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, url: `http://127.0.0.1:${addr.port}/` });
    });
  });
}

async function waitForVeilGone(page) {
  await page.waitForFunction(() => {
    const v = document.getElementById('veil');
    return v && v.classList.contains('is-hidden');
  }, { timeout: 25000 });
  await page.waitForTimeout(700);
}

async function run() {
  const { server, url } = await startServer();
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: [
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--use-gl=angle',
      '--use-angle=swiftshader',
    ],
  });

  const report = {
    consoleErrors: [],
    pageErrors: [],
    httpErrors: [],
    failedRequests: [],
    checks: {},
  };

  try {
    // 1. DESKTOP 1440x900
    const ctxD = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
    const page = await ctxD.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') report.consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => report.pageErrors.push(String(err)));
    page.on('requestfailed', (req) => {
      // Ignore Google Maps iframe aborted requests if any during quick scroll, log others
      report.failedRequests.push({ url: req.url(), reason: req.failure()?.errorText });
    });
    page.on('response', (res) => {
      if (res.status() >= 400) {
        report.httpErrors.push({ url: res.url(), status: res.status() });
      }
    });

    await page.goto(url, { waitUntil: 'networkidle' });
    await page.mouse.click(10, 10);
    await waitForVeilGone(page);

    report.checks.desktop = await page.evaluate(() => {
      const fontsLoaded = Array.from(document.fonts).map((f) => `${f.family}:${f.weight}:${f.status}`);
      const shopImgs = ['shop-img-solar', 'shop-img-flare', 'shop-img-duo', 'pairing-editorial-img'].map((id) => {
        const el = document.getElementById(id);
        return { id, complete: el?.complete, w: el?.naturalWidth, h: el?.naturalHeight };
      });
      return {
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
        overflow: document.documentElement.scrollWidth > window.innerWidth,
        fontsLoaded,
        shopImgs,
      };
    });

    await page.screenshot({ path: path.join(RAW, 'verify-d-hero-solar.png') });

    // Ensure we switch to FLARE cleanly and capture mid-wipe + settled FLARE
    const curWord = await page.textContent('#sr-hero-word');
    if (curWord.trim() === 'SOLAR') {
      await page.click('#dom-word-hotspot');
      await page.waitForTimeout(550);
      await page.screenshot({ path: path.join(RAW, 'verify-d-switch-mid.png') });
    }
    await page.waitForFunction(() => document.getElementById('sr-hero-word')?.textContent.trim() === 'FLARE', { timeout: 8000 });
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(RAW, 'verify-d-hero-flare.png') });

    // Switch back to SOLAR for sections 1-3 capture
    await page.click('#dom-word-hotspot');
    await page.waitForFunction(() => document.getElementById('sr-hero-word')?.textContent.trim() === 'SOLAR', { timeout: 8000 });
    await page.waitForTimeout(450);

    // Scroll to Section 1, 2, 3
    for (const [idx, fname] of [[1, 'verify-d-sec1.png'], [2, 'verify-d-sec2.png'], [3, 'verify-d-sec3.png']]) {
      await page.evaluate((i) => {
        window.scrollTo({ top: i * window.innerHeight, behavior: 'instant' });
      }, idx);
      await page.waitForTimeout(950);
      await page.screenshot({ path: path.join(RAW, fname) });
    }

    // Scroll to Tienda + test adding to cart
    await page.evaluate(() => document.getElementById('tienda').scrollIntoView({ behavior: 'instant' }));
    await page.waitForTimeout(600);
    await page.click('[data-add-sku="solar"]');
    await page.waitForTimeout(550);
    report.checks.cartDrawer = await page.evaluate(() => {
      const d = document.getElementById('cart-drawer');
      const b = document.getElementById('cart-backdrop');
      return {
        drawerClass: d.className,
        backdropClass: b.className,
        drawerRect: d.getBoundingClientRect().toJSON(),
        transform: getComputedStyle(d).transform,
        zIndex: getComputedStyle(d).zIndex,
      };
    });
    await page.screenshot({ path: path.join(RAW, 'verify-d-tienda-cart.png') });
    await page.click('#cart-close');
    await page.waitForTimeout(350);

    // Scroll to Encuentranos & Footer
    await page.evaluate(() => document.getElementById('encuentranos').scrollIntoView({ behavior: 'instant' }));
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(RAW, 'verify-d-encuentranos.png') });

    await page.evaluate(() => document.querySelector('footer').scrollIntoView({ behavior: 'instant' }));
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(RAW, 'verify-d-footer.png') });

    await ctxD.close();

    // 2. TABLET 768x1024
    const ctxT = await browser.newContext({ viewport: { width: 768, height: 1024 }, deviceScaleFactor: 1 });
    const pageT = await ctxT.newPage();
    pageT.on('pageerror', (err) => report.pageErrors.push('T:' + String(err)));
    await pageT.goto(url, { waitUntil: 'networkidle' });
    await pageT.mouse.click(10, 10);
    await waitForVeilGone(pageT);
    report.checks.tabletOverflow = await pageT.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    await pageT.screenshot({ path: path.join(RAW, 'verify-t-hero.png') });
    await pageT.evaluate(() => window.scrollTo({ top: window.innerHeight, behavior: 'instant' }));
    await pageT.waitForTimeout(900);
    await pageT.screenshot({ path: path.join(RAW, 'verify-t-sec1.png') });
    await ctxT.close();

    // 3. MOBILE 390x844
    const ctxM = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
    const pageM = await ctxM.newPage();
    pageM.on('pageerror', (err) => report.pageErrors.push('M:' + String(err)));
    await pageM.goto(url, { waitUntil: 'networkidle' });
    await pageM.mouse.click(10, 10);
    await waitForVeilGone(pageM);
    report.checks.mobileOverflow = await pageM.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    await pageM.screenshot({ path: path.join(RAW, 'verify-m-hero.png') });
    for (const [idx, fname] of [[1, 'verify-m-sec1.png'], [2, 'verify-m-sec2.png'], [3, 'verify-m-sec3.png']]) {
      await pageM.evaluate((i) => window.scrollTo({ top: i * window.innerHeight, behavior: 'instant' }), idx);
      await pageM.waitForTimeout(900);
      await pageM.screenshot({ path: path.join(RAW, fname) });
    }
    await ctxM.close();

    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
    server.close();
  }
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
