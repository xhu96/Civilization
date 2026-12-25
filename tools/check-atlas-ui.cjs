// Reach the same atlas controls on a wide screen and on a touch surface.
const assert = require("node:assert/strict");
const { webkit, devices } = require("playwright");
const { launchBrowser } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";

async function check(browser, mobile) {
  const page = await browser.newPage(mobile ? { ...devices["iPhone 13"], viewport: { width: 390, height: 844 } }
    : { viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const hit = async selector => {
    const control = page.locator(selector).first();
    if (mobile) await control.tap();
    else await control.click();
  };
  const reachable = async selector => {
    const covered = await page.locator(selector).evaluateAll(items => items.filter(element => {
      const r = element.getBoundingClientRect();
      return !r.width || !r.height || !element.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
    }).map(element => element.id || element.dataset.report));
    assert.deepEqual(covered, [], "Clipped or covered controls");
  };
  await page.goto(base);
  await page.locator("#btn-maplayers").waitFor();
  await page.waitForFunction(() => window.__app.data.trade && !window.__app.cam.moving);
  assert.equal(await page.locator("#yields [data-report]").count(), 6);
  assert.equal(await page.locator("#btn-menu").count(), 1, "Keep secondary tools accessible");
  const zoom = await page.evaluate(() => window.__app.cam.scale);
  await hit("#zoom-in");
  await page.waitForFunction(before => !window.__app.cam.moving && window.__app.cam.scale > before, zoom);
  await hit("#zoom-out");
  await page.waitForFunction(before => !window.__app.cam.moving && Math.abs(window.__app.cam.scale - before) < 0.001, zoom);
  if (!mobile) {
    await hit("#indicator-toggle");
    assert.equal(await page.locator("#yields").isVisible(), false);
    await hit("#indicator-toggle");
  }
  await hit("#btn-maplayers");
  for (const id of ["#btn-res", "#btn-minimap"]) {
    if (!await page.locator("#map-layers-pop").isVisible()) await hit("#btn-maplayers");
    const initial = await page.locator(id).getAttribute("aria-pressed");
    await hit(id);
    assert.notEqual(await page.locator(id).getAttribute("aria-pressed"), initial);
    if (!await page.locator("#map-layers-pop").isVisible()) await hit("#btn-maplayers");
    await hit(id);
  }
  await page.keyboard.press("Escape");
  if (!mobile) {
    const keys = page.keyboard;
    await page.locator("#btn-maplayers").focus();
    await keys.press("Enter");
    for (let i=0; i<24 && !await page.locator("#btn-lenses:focus").count(); i++) await keys.press("Tab");
    assert.equal(await page.locator("#btn-lenses:focus").count(), 1);
    await keys.press("Enter");
    assert.equal(await page.locator("#map-layers-pop").isVisible(), false, "Tab should dismiss the map menu");
    assert.equal(await page.locator("#lens-picker").isVisible(), true);
    await keys.press("Escape");
  }
  for (const width of mobile ? [390,360,375,320] : [1920,1440,1280,1024,768]) {
    await page.setViewportSize({width, height: mobile ? 844 : 900});
    for (const locale of ["it","sq-AL","sq-XK","en"]) {
      await hit("#btn-menu");
      await hit("#btn-settings");
      await page.locator("#interface-language").selectOption(locale);
      await page.waitForFunction(code => document.documentElement.lang === code, locale);
      await hit("#settings [data-done]");
      await page.locator("#settings").waitFor({state:"hidden"});
      await reachable("#btn-challenge, #btn-menu, #btn-lenses, #btn-maplayers, #btn-advisors, #btn-pedia, #country");
      if (mobile || width >= 1280) await reachable("#yields [data-report]");
      const overflow = await page.evaluate(() => {
        const selectors = "#topbar, #lens-dock, #yields, #indicators, #lens-dock > .btn";
        return [...document.querySelectorAll(selectors)]
          .filter(el => el.scrollWidth > el.clientWidth + 1)
          .map(el => [el.id, el.scrollWidth, el.clientWidth]);
      });
      assert.deepEqual(overflow, [], "Overflow in " + locale + " at " + width + "px");
      await hit("#btn-lenses");
      const clipped = await page.locator(".lp-nm").evaluateAll(els => els.filter(e =>
        e.scrollWidth > e.clientWidth+1 || e.scrollHeight>e.clientHeight+1).map(e=>e.innerText));
      assert.deepEqual(clipped, [], "Incomplete lens names");
      await page.keyboard.press("Escape");
    }
  }
  if (mobile) {
    // WebKit may deliver the viewport resize before a cached media query changes.
    for (const [width,height] of [[844,390],[390,844]]) {
      await page.setViewportSize({width,height});
      const host = width > 700 ? ".tb-buttons" : "#lens-dock";
      await page.locator(host+" #btn-advisors").waitFor();
      await reachable("#btn-menu, #btn-challenge, #btn-advisors, #btn-pedia");
      if (width < 700) await reachable("#yields [data-report]");
    }
    await hit("#btn-advisors");
    await hit(".adv-card[data-adv=economy]");
    await page.locator(".adv-bar").first().waitFor();
    await page.waitForFunction(() => !window.__app.cam.moving);
    for (const [width,height] of [[844,390],[390,844]]) {
      await page.setViewportSize({width,height});
      await page.waitForFunction(w => window.__app.cam.w === w && !window.__app.cam.moving, width);
      const covered = await page.evaluate(() => {
        const { cam, cityById, visibleArea } = window.__app, a = visibleArea();
        return ["50","10","XK-19"].filter(id => {
          const c = cityById.get(id), [x,y] = cam.toScreen(c.x,c.y);
          return x < a.x0 || x > a.x1 || y < a.y0 || y > a.y1;
        });
      });
      assert.deepEqual(covered, [], "Advisor obscured cities after rotation");
    }
  }
  assert.deepEqual(errors, []);
  console.log(browser.browserType().name(), "atlas controls, indicator access, lens labels and zoom passed");
}
(async () => {
  for (const mobile of [false,true]) {
    const browser = await (mobile ? webkit.launch() : launchBrowser());
    try { await check(browser,mobile); } finally { await browser.close(); }
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
