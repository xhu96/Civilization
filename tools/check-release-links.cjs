const assert = require("node:assert/strict");
const { launchBrowser, openTool } = require("./browser.cjs");

const base = new URL(process.env.ALBCIV_URL || "http://127.0.0.1:8770/");
const preferenceKey = "albciv.explorer.v1";
const cityLink = "#country=XK&city=XK-19&view=city";
const explorerLink = "#country=XK&advisor=explorer";

function open(page, hash) {
  return page.goto(new URL(hash, base).href);
}

async function checkSearch(page) {
  await open(page, "#country=XK");
  await page.waitForFunction(() => window.__app?.search);
  const input = page.locator("#search-input");
  const result = page.locator("#search-results [role=option]").first();

  for (const [query, label, country] of [
    ["Albania", "Albania", "AL"], ["Shqipëria", "Albania", "AL"],
    ["Kosovo", "Kosovo", "XK"], ["Kosova", "Kosovo", "XK"], ["Косово", "Kosovo", "XK"],
  ]) {
    await input.fill(query);
    assert.deepEqual(await result.locator(".sr-main > *").allTextContents(), [label, "Country"], query);
    assert.equal(await result.getAttribute("aria-selected"), "true", query);
    await input.press("Enter");
    assert.equal(await page.locator("#country").inputValue(), country, query);
  }

  for (const [query, label] of [
    ["Durrës", "Durrës"], ["Durres", "Durrës"],
    ["Prishtinë", "Prishtinë"], ["Prishtine", "Prishtinë"], ["Приштина", "Prishtinë"],
  ]) {
    await input.fill(query);
    assert.equal(await result.locator("b").textContent(), label, query);
  }
  await result.click();
  await page.locator(".cv-open").click();
  assert.match(await page.locator(".cv-name").innerText(), /Prishtinë/i);
}

async function explorerState(page) {
  const summary = page.locator(".adv-summary");
  await summary.waitFor();
  return {
    level: await page.getByRole("group", { name: "Level" }).locator('[aria-pressed="true"]').innerText(),
    summary: await summary.innerText(),
    filters: await page.locator(".adv-filterbar [data-rm]:not([data-rm=all])").evaluateAll(
      buttons => buttons.map(button => button.getAttribute("aria-label")),
    ),
    axes: await page.locator(".adv-axes select").evaluateAll(selects => selects.map(select => select.value)),
    logs: await page.locator(".adv-axes [data-log]").evaluateAll(inputs => inputs.map(input => input.checked)),
    columns: await page.locator(".adv-cols input:checked").evaluateAll(inputs => inputs.map(input => input.value)),
  };
}

async function copyLink(page) {
  await openTool(page, "#btn-share");
  await page.getByRole("button", { name: "Copy link", exact: true }).click();
  await page.locator("#share-pop .sp-status").filter({ hasText: /copied|Copy this link/ }).waitFor();
  const fallback = page.getByRole("textbox", { name: "Link to this view" });
  const link = await fallback.isVisible() ? await fallback.inputValue() : await page.evaluate(() => navigator.clipboard.readText());
  await page.keyboard.press("Escape");
  return link;
}

async function checkCityCamera(page) {
  const settled = id => page.waitForFunction(id =>
    window.__app?.cityView?.city?.id === id && !window.__app.cam.moving, id);
  const camera = link => new URLSearchParams(new URL(link).hash.slice(1)).get("at");
  await open(page, cityLink);
  await settled("XK-19");
  const initial = camera(await copyLink(page));
  assert.ok(initial, "City links without a camera should frame the municipality");

  // Zoom off-centre so both the position and scale differ from the automatic fit.
  const { width, height } = page.viewportSize();
  const scale = await page.evaluate(() => window.__app.cam.scale);
  await page.mouse.move(width * 0.35, height * 0.3);
  await page.mouse.wheel(0, -240);
  await page.waitForFunction(scale => window.__app.cam.scale > scale && !window.__app.cam.moving, scale);
  const shared = await copyLink(page);
  assert.notEqual(camera(shared), initial);

  await page.reload();
  await settled("XK-19");
  assert.equal(camera(await copyLink(page)), camera(shared), "Reload should keep the shared City View camera");
  await open(page, "#city=50&view=city");
  await settled("50");
  await page.goto(shared);
  await settled("XK-19");
  assert.equal(camera(await copyLink(page)), camera(shared), "Changing cities in place should restore the shared camera");
}

async function checkExplorer(browser, page, contextOptions) {
  await open(page, explorerLink);
  const initial = await explorerState(page);
  assert.match(initial.summary, /38 of 38 municipalities/i);
  const defaultUrl = await copyLink(page);

  const axes = page.locator(".adv-axes");
  const axis = name => axes.locator("label").filter({ has: page.getByText(name, { exact: true }) }).locator("select");
  await axis("X").selectOption("population");
  await axis("Y").selectOption("density");
  const log = axes.locator('[data-log="x"]');
  const initialLog = await log.isChecked();
  await log.setChecked(!initialLog);
  await axis("Size").selectOption("");
  await axis("Colour").selectOption("education");
  const columnChooser = page.locator(".adv-cols summary");
  await columnChooser.click();
  await page.locator('.adv-cols input[value="unemployment"]').check();
  await columnChooser.click();
  await page.getByRole("button", { name: "100K+ people" }).click();
  const municipalities = await explorerState(page);
  assert.match(municipalities.summary, /3 of 38 municipalities/i);
  assert.deepEqual(municipalities.axes, ["population", "density", "", "education"]);
  assert.equal(municipalities.logs[0], !initialLog);
  assert.ok(municipalities.columns.includes("unemployment"));
  const municipalityUrl = await copyLink(page);

  const profiles = [
    { cookies: [], origins: [] },
    { cookies: [], origins: [{ origin: base.origin, localStorage: [{ name: preferenceKey, value: JSON.stringify({
      level: "metros", cols: { counties: ["population"] }, xy: { counties: { x: "education", y: "seniors", s: "population", c: "density" } },
    }) }] }] },
  ];
  for (const storageState of profiles) {
    const context = await browser.newContext({ ...contextOptions, storageState });
    try {
      const receiver = await context.newPage();
      if (storageState.origins.length) {
        await open(receiver, explorerLink);
        assert.match((await explorerState(receiver)).summary, /130 of 130 settlements/i, "Legacy links still use local preferences");
      }
      await receiver.goto(defaultUrl);
      await receiver.locator(".adv-summary").filter({ hasText: /38 of 38 municipalities/i }).waitFor();
      assert.deepEqual(await explorerState(receiver), initial, "A newly shared default view overrides profile preferences");
      await receiver.goto(municipalityUrl);
      await receiver.locator(".adv-summary").filter({ hasText: /3 of 38 municipalities/i }).waitFor();
      assert.deepEqual(await explorerState(receiver), municipalities, "The copied link must restore the view across profiles");
    } finally {
      await context.close();
    }
  }

  await page.getByRole("button", { name: /Remove filter/ }).click();
  assert.match((await explorerState(page)).summary, /38 of 38 municipalities/i);
  await page.getByRole("group", { name: "Level" }).getByRole("button", { name: "Districts" }).click();
  const districts = await explorerState(page);
  assert.match(districts.summary, /7 of 7 districts/i);
  const districtUrl = await copyLink(page);
  await page.goto(municipalityUrl);
  await page.locator(".adv-summary").filter({ hasText: /3 of 38 municipalities/i }).waitFor();
  assert.deepEqual(await explorerState(page), municipalities, "An in-page hash navigation must restore filters");
  await page.goto(districtUrl);
  await page.locator(".adv-summary").filter({ hasText: /7 of 7 districts/i }).waitFor();
  assert.deepEqual(await explorerState(page), districts, "The level and clearing of filters must survive sharing");

  await open(page, cityLink);
  assert.match(await page.locator(".cv-name").innerText(), /Prishtinë/i);
  await open(page, "#country=XK&lens=density");
  await page.locator("#legend:not([hidden])").waitFor();
  assert.match(await page.locator("#legend").innerText(), /population density/i);
}

async function checkEditorialData(page) {
  for (const [id, name, notes] of [
    ["32", "Jorgucat", ["Dropull municipality identifies Jorgucat", "Sofratikë"]],
    ["osm-728427924", "Sofratikë", ["Dropull i Poshtëm", "Law 100/2026"]],
    ["60", "Finiq", ["provisional seat", "Dermish"]],
    ["osm-728425275", "Dermish", ["Law 100/2026", "Finiq as its provisional seat"]],
  ]) {
    await open(page, `#city=${id}&view=city`);
    await page.locator(".cv-name").filter({ hasText: name }).waitFor();
    const geography = page.locator(".cv-head [data-seat-geography]");
    const text = await geography.innerText();
    for (const note of notes) assert.ok(text.includes(note), `${name}: ${note}`);
    assert.equal(await geography.locator("a[href^='https://']").count(), 2);
    assert.match(await page.locator(".cv-headline").innerText(), /Separate count unavailable/);
  }
  await open(page, "#city=32");
  const geography = page.locator("#city-panel [data-seat-geography]");
  assert.match(await geography.innerText(), /Jorgucat.*Sofratikë/);

  await open(page, "#country=XK&advisor=culture");
  const culture = page.locator(".adv-body");
  await culture.getByText("40,500", { exact: true }).waitFor();
  const counts = /35,000[\s\S]*5,500/;
  assert.match(await culture.innerText(), counts);
  assert.ok(await culture.locator('a[href*="cultura02.px"]').count() > 0);

  await openTool(page, '[data-report="culture"]');
  const report = page.locator("#yield-report");
  assert.match(await report.locator(".yr-def").innerText(), counts);
  assert.ok(await report.locator('a[href*="cultura02.px"]').count() > 0);
  await page.keyboard.press("Escape");

  await openTool(page, "#btn-pedia");
  await page.locator('#pedia-nav [data-page="Yields"]').click();
  const pediaCulture = page.locator("#pedia-body").getByRole("row", { name: /^Culture\b/ });
  assert.match(await pediaCulture.innerText(), counts);
  assert.ok(await pediaCulture.locator('a[href*="cultura02.px"]').count() > 0);
}

(async () => {
  const browser = await launchBrowser();
  const flows = process.argv.slice(2);
  try {
    for (const [width, height] of [[1440, 900], [390, 844]]) {
      const contextOptions = { viewport: { width, height }, isMobile: width < 600, hasTouch: width < 600 };
      const context = await browser.newContext(contextOptions);
      try {
        await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: base.origin });
        const page = await context.newPage();
        page.setDefaultTimeout(10000);
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        if (!flows.length || flows.includes("search")) await checkSearch(page);
        if (!flows.length || flows.includes("city")) await checkCityCamera(page);
        if (!flows.length || flows.includes("explorer")) await checkExplorer(browser, page, contextOptions);
        if (!flows.length || flows.includes("data")) await checkEditorialData(page);
        assert.deepEqual(errors, []);
        console.log(`${width}×${height} ${flows.join(" + ") || "search + city + explorer + legacy links + data"}: passed`);
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
