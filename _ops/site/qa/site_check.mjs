// Local render check for the public pages: zero console errors, zero third-party requests on load,
// no horizontal scroll at 1440 and 390, required elements present. Screenshots to _ops/site/qa/shots/.
import { chromium } from 'playwright';
import { mkdirSync } from 'fs';
const BASE = process.env.BASE || 'http://127.0.0.1:8765';
const pages = ['/', '/results/oklahoma-surgical-arts/', '/plastic-surgery/', '/dental/', '/law-firms/', '/family-entertainment/', '/private-equity/', '/med-spa/', '/chiropractic/', '/thanks/', '/interest-error/'];
mkdirSync(new URL('./shots/', import.meta.url).pathname, { recursive: true });
const browser = await chromium.launch();
let fail = 0;
for (const vp of [{ w: 1440, h: 900, n: 'desk' }, { w: 390, h: 844, n: 'mob' }]) {
  const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
  for (const p of pages) {
    const page = await ctx.newPage();
    const errors = [], foreign = [];
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', e => errors.push(String(e)));
    page.on('request', r => { if (!r.url().startsWith(BASE) && !r.url().startsWith('data:')) foreign.push(r.url()); });
    const resp = await page.goto(BASE + p, { waitUntil: 'networkidle' });
    const sw = await page.evaluate(() => document.documentElement.scrollWidth);
    const hasForm = await page.locator('form.interest').count();
    const h1 = await page.locator('h1').count();
    const fontsOk = await page.evaluate(() => document.fonts.check("16px Inter") && document.fonts.check("16px 'Cormorant Garamond'"));
    const ok = resp.status() === 200 && errors.length === 0 && foreign.length === 0 && sw <= vp.w && h1 === 1 && fontsOk;
    if (!ok) fail++;
    console.log(`${ok ? 'PASS' : 'FAIL'} ${vp.n} ${p} status=${resp.status()} errors=${errors.length} foreign=${foreign.length} scrollW=${sw} forms=${hasForm} h1=${h1} fonts=${fontsOk} ${errors.join(' | ').slice(0, 200)} ${foreign.join(' ').slice(0, 200)}`);
    const slug = p === '/' ? 'home' : p.replace(/\//g, '_').replace(/^_|_$/g, '');
    await page.screenshot({ path: new URL(`./shots/${vp.n}_${slug}.png`, import.meta.url).pathname, fullPage: p === '/' || p.startsWith('/results') });
    await page.close();
  }
  await ctx.close();
}
await browser.close();
console.log(fail ? `FAILED ${fail}` : 'ALL PASS');
process.exit(fail ? 1 : 0);
