// Run against the packaged site mounted at a project path, as on GitHub Pages.
const assert = require("node:assert/strict");
const { devices, webkit } = require("playwright");

const base = new URL(process.env.ALBCIV_URL || "http://127.0.0.1:8771/site/");

// Check the whole pool, independent of which five places today's practice selects.
async function checkFit(page) {
  await page.waitForFunction(() => !window.__app.cam.moving);
  assert.ok(await page.locator(".map-credit a").isVisible(), "map credit hidden in challenge");
  const { hidden, cramped, butrint } = await page.evaluate(() => {
    const { cam, w, data, visibleArea } = window.__app;
    const area = visibleArea(), q = w.raw.projection;
    const hidden = [], cramped = [];
    let butrint;
    for (const tiers of Object.values(data["challenge-places"].groups)) {
      for (const place of Object.values(tiers).flat()) {
        const [x, y] = cam.toScreen((place.lon - q.west) * q.km_lon * q.units_per_km,
          (q.north - place.lat) * q.km_lat * q.units_per_km);
        if (place.name === "Butrint") butrint = { x, y };
        if (document.elementFromPoint(x, y)?.id !== "map") hidden.push(place.name);
        if (Math.min(x - area.x0, area.x1 - x, y - area.y0, area.y1 - y) < 16) cramped.push(place.name);
      }
    }
    return { hidden, cramped, butrint };
  });
  assert.deepEqual(hidden, [], "places hidden behind the challenge controls");
  assert.deepEqual(cramped, [], "places too close to the edge of the playable map");
  return butrint;
}

async function check(page) {
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", response => {
    const url = new URL(response.url());
    if (url.origin === base.origin && (response.status() >= 400 || !url.pathname.startsWith(base.pathname))) {
      errors.push(`${response.status()} ${url.pathname}`);
    }
  });
  // A shared server must never receive a practice guess from this test.
  await page.route("**/api/challenge", route => {
    errors.push("Tried to use the shared leaderboard");
    return route.abort();
  });
  const config = await page.request.get(new URL("challenge-service.json", base).href);
  assert.equal(config.status(), 200);
  assert.equal((await config.json()).api, null, "expected the static edition");
  const tap = action => page.locator(`[data-do="${action}"]`).tap();
  const focused = () => page.evaluate(() => document.activeElement.dataset.do);
  const confirm = page.locator('[data-do="guess"]');
  await page.goto(new URL("#challenge=daily", base).href);
  await page.locator('[data-do="start"]').waitFor();
  const firstFocus = await focused();
  await tap("start");
  await confirm.waitFor();
  const { x, y } = await checkFit(page);
  assert.equal(firstFocus, "start");
  assert.equal(await focused(), "center");
  const before = await confirm.boundingBox();
  await page.touchscreen.tap(x, y);
  // The atlas waits briefly for a possible second tap (zoom).
  await page.locator('[data-do="guess"]:enabled').waitFor();
  assert.deepEqual(await confirm.boundingBox(), before, "Confirm pin moved after a tap");
  await tap("center");
  assert.equal(await focused(), "guess");
  await tap("guess");
  const result = page.locator(".ch-result");
  await result.waitFor();
  assert.equal(await focused(), "next");
  const score = await result.innerText();
  const link = page.locator('.ch-links a[href^="#"]');
  const place = await link.evaluate(a => a.href);
  assert.equal(new URL(place).pathname, base.pathname);
  await page.reload();
  await result.waitFor();
  assert.equal(await result.innerText(), score);
  assert.equal(await link.evaluate(a => a.href), place);
  await tap("next");
  await page.locator(".ch-clock").waitFor();
  assert.equal(await page.locator(".ch-meta span").innerText(), "Round 2 of 5");
  await page.setViewportSize(devices["iPhone 13"].viewport);
  await page.waitForFunction(h => window.__app.cam.h === h, devices["iPhone 13"].viewport.height);
  await checkFit(page);
  await page.setViewportSize({ width: 844, height: 390 });
  await page.waitForFunction(() => window.__app.cam.w === 844);
  await checkFit(page);
  for (const action of ["guess", "center"]) {
    const rect = await page.locator(`[data-do="${action}"]`).boundingBox();
    assert.ok(rect.y >= 0 && rect.y + rect.height <= 390, `${action} offscreen in landscape`);
  }
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await webkit.launch();
  try {
    const phone = devices["iPhone 13"];
    const page = await browser.newPage({ ...phone, viewport: phone.screen });
    page.setDefaultTimeout(12000);
    await check(page);
    console.log("WebKit iPhone 13: static challenge, playable map, focus, rotation, links and reload passed");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
