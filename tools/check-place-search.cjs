const assert = require("node:assert/strict");
const {webkit} = require("playwright");
const {launchBrowser} = require("./browser.cjs");

const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";
const go = (page, hash = "") => page.goto(new URL(hash, base).href);

async function check(browser, viewport) {
  const phone = viewport.width < 700;
  const page = await browser.newPage({viewport, isMobile: phone, hasTouch: phone});
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  let indexLoads = 0;
  page.on("request", request => { if (request.url().endsWith("/data/gazetteer.json")) indexLoads++; });
  const input = page.locator("#search-input");
  const options = page.locator("#search-results [role=option]");
  const panel = page.locator('#city-panel[data-kind="place"]');

  await go(page);
  await page.waitForFunction(() => window.__app?.search);
  assert.equal(indexLoads, 0);
  // The country is already known even if the settlement download is still pending.
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  await page.route("**/data/gazetteer.json", async route => {
    await pending;
    await route.continue();
  }, {times: 1});
  await input.fill("Kosova");
  await input.press("Enter");
  try {
    assert.equal(await page.locator("#country").inputValue(), "XK");
  } finally {
    release();
  }
  await input.fill("Hamallaj");
  await page.waitForFunction(() => document.querySelectorAll("#search-results [role=option]").length === 2);
  assert.match(await options.first().innerText(), /Sukth/);
  assert.match(await options.last().innerText(), /Manëz/);
  await input.fill("hamallaj manez");
  assert.equal(await options.count(), 1);
  if (phone) await options.first().tap();
  else await input.press("Enter");
  await panel.waitFor();
  assert.match(await panel.innerText(), /41\.47439° N, 19\.55080° E/);
  assert.equal(await panel.locator('a[href*="/node/"]').getAttribute("href"), "https://www.openstreetmap.org/node/728424913");
  await page.waitForURL(/place=osm-728424913/);
  const marker = await page.evaluate(() => {
    const app = window.__app, p = app.state.selectedPlace, f = app.w.raw.projection;
    return [p.x / (f.km_lon * f.units_per_km) + f.west, f.north - p.y / (f.km_lat * f.units_per_km)];
  });
  assert.ok(Math.abs(marker[0] - 19.550803) < 1e-7 && Math.abs(marker[1] - 41.474391) < 1e-7);
  assert.equal(indexLoads, 1);

  await input.fill("Љубиште");
  assert.equal(await options.count(), 1);
  if (phone) await options.first().tap();
  else await input.press("Enter");
  await page.waitForURL(/place=osm-2401263785/);
  assert.match(await panel.innerText(), /Viti municipality/);
  assert.equal(await panel.locator("[data-place-residents] b").textContent(), "1,056");
  assert.match(await panel.locator("[data-place-census] a").getAttribute("href"), /\/PopSex26\.px\/$/);
  await page.reload();
  await panel.waitFor();
  assert.equal(await panel.locator("h2").textContent(), "Lubishtë");
  await panel.locator("[data-place-seat]").click();
  await page.waitForURL(/city=XK-26/);
  await page.goBack();
  await panel.waitFor();
  assert.equal(await panel.locator("h2").textContent(), "Lubishtë");
  await go(page, "#place=osm-5326272251");
  await panel.waitFor();
  assert.match(await panel.innerText(), /42\.29322° N/);
  await go(page, "#city=osm-4539408294");
  await page.waitForFunction(() => window.__app?.state.selectedCity?.population === 31);
  await input.fill("Tugjec");
  await page.waitForFunction(() => document.querySelector("#search-results [role=option]")?.textContent.includes("Tuxhec"));
  assert.equal(await options.count(), 1);
  assert.equal(await page.evaluate(() => window.__app.state.cities.length), 360);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = process.env.ALBCIV_WEBKIT === "1" ? await webkit.launch() : await launchBrowser();
  try {
    for (const viewport of [{width: 1280, height: 800}, {width: 390, height: 844}]) await check(browser, viewport);
    console.log(`${browser.browserType().name()} ${browser.version()} · settlement search, exact coordinates and shared links passed on desktop and phone.`);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
