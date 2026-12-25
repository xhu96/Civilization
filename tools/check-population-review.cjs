const assert = require("node:assert/strict");
const { devices, webkit } = require("playwright");
const { launchBrowser, openTool } = require("./browser.cjs");

const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";
const open = (page, hash) => page.goto(new URL(hash, base).href);

async function check(browser, profile) {
  const page = await browser.newPage(profile);
  try {
    const panel = page.locator("#city-panel");
    const places = [
      ["osm-371547352", "Livaxhë", "306", /\/PopSex34\.px\/$/],
      ["osm-4057232486", "Vrellë e Gadimës", "110", /\/PopSex13\.px\/$/],
      ["osm-2380328052", "Vrellë e Goleshit", "531", /\/PopSex13\.px\/$/],
      ["osm-4995191595", "Kobajë", "4", /\/PopSex20\.px\/$/],
      ["osm-1839616374", "Grazhdanik", "564", /\/PopSex20\.px\/$/],
      ["osm-4715046379", "Llugagji", "0", /\/PopSex02\.px\/$/],
      ["osm-4773659881", "Cërven", "—", null],
      ["osm-2380337821", "Llapnasellë", "1,387", /\/PopEF34\.px\/$/],
      ["osm-5438339900", "Çagllavicë (Graçanicë)", "1,243", /\/PopEF34\.px\/$/],
    ];
    for (const [id, name, residents, source] of places) {
      await open(page, "#country=XK&place=" + id);
      await panel.getByRole("heading", { name, exact: true }).waitFor();
      assert.equal(await panel.locator("[data-place-residents] b").innerText(), residents);
      if (source) {
        const table = panel.getByRole("link", { name: /ASK 2024/ });
        assert.match(await table.getAttribute("href"), source);
        assert.equal(await panel.getByRole("heading", { name: "Settlement identification" }).count(), 1);
      }
    }

    const review = panel.locator('[data-population-review="aligned"]');
    assert.equal(await review.locator("a").count(), 4);
    assert.match(await review.innerText(), /1,387/);
    await open(page, "#country=XK&place=osm-5438334874");
    await panel.getByRole("heading", { name: "Çagllavicë (Prishtinë)", exact: true }).waitFor();
    assert.equal(await panel.locator("[data-place-residents] b").innerText(), "8,487");
    assert.equal(await review.count(), 0);
    await open(page, "#country=XK&place=osm-3929405289");
    const enumerated = panel.locator('[data-population-review="enumerated"]');
    await enumerated.waitFor();
    assert.equal(await enumerated.locator("a").count(), 3);
    assert.match(await enumerated.innerText(), /actual population is unknown/);
    const input = page.locator("#search-input");
    for (const query of ["Livađe", "Livagjë"]) {
      // The place panel is ready before the camera finishes travelling there.
      // Let WebKit finish painting the map before it checks the tap target.
      await page.waitForFunction(() => !window.__app.cam.moving);
      await input.fill(query);
      const result = page.getByRole("option", { name: /Livaxhë/ }).first();
      if (profile.hasTouch) await result.tap();
      else await result.click();
      await page.waitForURL(/place=osm-371547352/);
      assert.equal(await panel.locator("[data-place-residents] b").innerText(), "306");
    }

    await open(page, "#country=AL&city=36&view=city");
    const cityView = page.locator(".cv-head");
    await cityView.getByText("Historical settlement population", { exact: true }).waitFor();
    assert.match(await cityView.locator(".cv-headline").innerText(), /Census 2023 · Separate count unavailable/);
    assert.equal(await cityView.locator('[data-history-year="2009"] b').innerText(), "1,176");
    assert.match(await cityView.locator('[data-history-year="2009"] a').innerText(), /Municipal observation/);

    await open(page, "#country=AL&place=osm-712337375");
    const history = panel.locator('[data-history-year="2009"] b');
    await history.waitFor();
    assert.equal(await history.innerText(), "382");
    assert.equal(await panel.locator("[data-place-residents] b").innerText(), "—");

    await open(page, "#country=AL&city=39");
    const kukes = panel.locator('[data-history-year="1989"] b');
    await kukes.waitFor();
    assert.equal(await kukes.innerText(), "≈13,500");
    assert.match(await panel.locator('[data-history-year="1989"] a').getAttribute("href"), /#page=56$/);

    const summary = page.locator(".adv-summary");
    const filterName = async name => {
      await page.getByRole("combobox", { name: "Filter", exact: true }).selectOption("name");
      const value = page.getByRole("textbox", { name: "Value" });
      await value.fill(name);
      await value.press("Enter");
    };
    await open(page, "#country=AL&advisor=explorer");
    await page.getByRole("button", { name: "Settlements", exact: true }).click();
    await filterName("Kukës");
    assert.equal(await summary.innerText(), "1 of 230 settlements · Population unavailable");
    await page.getByRole("button", { name: /Remove filter/ }).click();
    assert.equal(await summary.innerText(), "230 of 230 settlements · 997K people (data for 33 of 230)");
    await filterName("Tiranë");
    assert.equal(await summary.innerText(), "1 of 230 settlements · 389K people");
    const firstRow = page.locator(".adv-tr").first().getByRole("cell");
    assert.equal(await firstRow.nth(1).innerText(), "Tiranë", "Avoid repeating the municipality in the name column");

    await open(page, "#country=XK&advisor=explorer");
    await summary.filter({ hasText: "130 of 130 settlements" }).waitFor();
    assert.equal(await summary.innerText(), "130 of 130 settlements · 713K people (data for 123 of 130)");
    await filterName("Babiq");
    assert.match(await summary.innerText(), /0 enumerated/);
    assert.equal(await firstRow.nth(4).innerText(), "0*");
    await page.getByRole("button", { name: /Remove filter/ }).click();
    await openTool(page, "#btn-settings");
    await page.locator("#interface-language").selectOption("it");
    await page.locator("#settings [data-done]").click();
    assert.match(await summary.innerText(), /713K abitanti \(dati per 123 su 130\)/);
    assert.equal(await page.locator(".adv-tsearch input").getAttribute("placeholder"), "Cerca centri abitati");
    assert.equal(await firstRow.nth(3).innerText(), "città");
    const popHeader = page.locator('.adv-thead [data-sort="population"]');
    assert.ok(await popHeader.evaluate(el => el.scrollWidth <= el.clientWidth + 1), "Population column header is clipped");
    await page.getByRole("combobox", { name: "Filtra", exact: true }).selectOption("place");
    const value = page.getByRole("textbox", { name: "Valore" });
    await value.fill("città");
    await value.press("Enter");
    assert.match(await summary.innerText(), /^8 centri abitati su 130/);
    assert.match(await page.locator(".adv-fchip").innerText(), /Tipo = città/);
    assert.equal(await page.locator(".adv-filterbar [data-frame]").innerText(), "Inquadra sulla mappa");
    console.log(`${browser.browserType().name()} ${browser.version()}: census, history and Explorer cases passed`);
  } finally {
    await page.close();
  }
}

(async () => {
  const desktop = await launchBrowser();
  try {
    await check(desktop, { viewport: { width: 1440, height: 900 } });
  } finally {
    await desktop.close();
  }
  const phone = await webkit.launch();
  try {
    await check(phone, devices["iPhone 13"]);
  } finally {
    await phone.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
