// Exercise the two directions of the eagle and the distinction between map extent and country.
// Only the isolated browser profile plays, with the static challenge backend.
const assert = require("node:assert/strict");
const { webkit, devices } = require("playwright");
const { launchBrowser, openTool } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";

async function check(browser, phone) {
  const page = await browser.newPage(phone
    ? { ...devices["iPhone 13"], viewport: { width:390, height:844 } }
    : { viewport: { width:1920, height:1080 } });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/challenge-service.json", r => r.fulfill({json:{api:null}}));
  await page.route("**/api/challenge", r => {errors.push("Unexpected shared challenge"); return r.abort();});
  await page.clock.setSystemTime(new Date("2027-03-01T12:00:00Z")); // Butrint is the first static round.
  const eagle = page.locator("#atlas-home");
  const tap = async () => phone ? eagle.tap() : eagle.press("Enter");
  const settled = async () => {
    await page.waitForFunction(() => window.__app?.data?.trade && !window.__app.cam.moving);
  };
  const open = async hash => {
    await page.goto("about:blank");
    await page.goto(base + hash);
    await page.locator("#btn-advisors").waitFor({state:"attached"});
    await settled();
  };
  const state = () => page.evaluate(() => {
    const a = window.__app;
    const dir = new DOMMatrix(getComputedStyle(document.querySelector(".brand-eagle")).transform).a;
    return {country:a.country, lens:a.state.lens?.id || null, dir, scale:a.cam.scale, mode:a.mode};
  });
  await open("#country=XK&lens=employment_rate");
  const solo = await state();
  assert.equal(solo.lens, "employment_rate");
  assert.equal(solo.dir,-1);
  await tap();
  await settled();
  const both = await state();
  assert.equal(both.country,"XK","The eagle must preserve the selected country");
  assert.equal(both.lens, solo.lens);
  assert.equal(both.dir, solo.dir);
  assert.ok(both.scale < solo.scale);
  await page.waitForFunction(() => new URLSearchParams(location.hash.slice(1)).get("overview")==="1");
  if (phone) {
    const clearOfLegend = () => page.evaluate(() => {
      const a = window.__app;
      const { x0, y1 } = a.countryBounds.AL;
      return a.cam.toScreen(x0,y1)[1] < document.querySelector("#legend").getBoundingClientRect().top;
    });
    assert.ok(await clearOfLegend(),"The overview must show southern Albania above the legend");
    const toggle = page.locator(".lg-more");
    for (const expanded of [true,false]) {
      const previous = (await state()).scale;
      await toggle.tap();
      // A slow frame can finish the whole animation between polls.
      await page.waitForFunction(scale => {
        const cam = window.__app.cam;
        return !cam.moving && Math.abs(cam.scale - scale) > 0.00001;
      }, previous);
      assert.equal(await toggle.getAttribute("aria-expanded"),String(expanded));
      assert.ok(await clearOfLegend());
    }
  }
  const shared = new URL(page.url()).hash;
  await open(shared);
  assert.deepEqual(await state(),both, "Overview should survive a cold start");
  await page.locator("#country").selectOption("AL");
  await settled();
  assert.equal((await state()).dir,1);
  assert.equal((await state()).lens,null);
  await open("#country=XK");
  assert.ok((await state()).scale > both.scale, "Existing Kosovo links should frame Kosovo");
  await open("#country=XK&city=XK-19&view=city");
  await page.locator(".cv-name").waitFor();
  await tap();
  await settled();
  assert.equal((await state()).country,"XK");
  assert.equal((await state()).mode,null);
  assert.equal(await page.locator(".cv-name").isVisible(),false);
  assert.match(await page.title(),/AlvaCiv/);
  await openTool(page,"#btn-share");
  const [download] = await Promise.all([page.waitForEvent("download"),page.locator('[data-act="image"]').click()]);
  assert.match(download.suggestedFilename(),/^alvaciv-terrain\.png$/);
  assert.equal(await download.failure(),null);

  await open("#challenge=daily");
  await page.locator('[data-do="start"]').click();
  await page.locator(".ch-clock").waitFor();
  await settled();
  const practice = () => page.evaluate(() => JSON.parse(localStorage.getItem("albciv.challenge.practice")));
  const first = await practice();
  assert.equal(first.places[0].name,"Butrint");
  await tap();
  await settled();
  assert.equal((await state()).mode,"challenge");
  const confirm = page.locator('[data-do="guess"]');
  assert.ok(await confirm.isDisabled());
  const target = () => page.evaluate(() => {
    const a = window.__app, p = a.w.raw.projection;
    const {lon,lat} = JSON.parse(localStorage.getItem("albciv.challenge.practice")).places[0];
    return a.cam.toScreen((lon-p.west)*p.km_lon*p.units_per_km,(p.north-lat)*p.km_lat*p.units_per_km);
  });
  const [x,y] = await target();
  await page.mouse.dblclick(x,y);
  await settled();
  const [px,py] = await target();
  if (phone) await page.touchscreen.tap(px,py);
  else await page.mouse.click(px,py);
  await page.locator('[data-do="guess"]:enabled').waitFor();
  await tap();
  await settled();
  assert.equal((await state()).mode,"challenge");
  assert.deepEqual(await practice(),first,"Recenter must preserve the deadline and not submit");
  assert.ok(await confirm.isEnabled());
  await confirm.click();
  await page.locator(".ch-result").waitFor();
  assert.equal((await practice()).answers[0].points,1000);
  await page.locator('[data-do="close"]').click();
  await page.waitForFunction(() => window.__app.mode === null);
  assert.deepEqual(errors,[]);
  console.log(browser.browserType().name(),"AlvaCiv country, lens, old and new links, image, Butrint pin and deadline passed");
}
(async () => {
  for (const phone of [false,true]) {
    const browser = await (phone ? webkit.launch() : launchBrowser());
    try { await check(browser,phone); } finally { await browser.close(); }
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
