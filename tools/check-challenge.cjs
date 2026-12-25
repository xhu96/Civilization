// Simulate a service outage without creating entries on the host's leaderboard.
const assert = require("node:assert/strict");
const { launchBrowser } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";

async function check(page) {
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", msg => {
    if (msg.type() === "error" && msg.text().includes("handler failed")) errors.push(msg.text());
  });
  await page.route("**/challenge-service.json", route => route.fulfill({ json: { api: "/api/challenge" } }));
  await page.route("**/api/challenge", route => {
    const { action } = route.request().postDataJSON();
    if (action === "guess") return route.fulfill({ status: 503 });
    const now = Date.now();
    const game = action === "start"
      ? { phase: "locate", step: 1, deadline: now + 30000, target: { name: "Tiranë", country: "AL", kind: "City" } }
      : { phase: "welcome", leaders: [
          { name: "Ana", points: 4000, rank: 1 }, { name: "Besa", points: 4000, rank: 1 },
          { name: "Drita", points: 3000, rank: 3 },
        ] };
    return route.fulfill({ json: { day: "2026-12-12", now, shared: true, ...game } });
  });
  const click = action => page.locator(`[data-do="${action}"]`).click();
  await page.goto(new URL("#challenge=daily", base).href);
  await page.locator("#ch-name").fill("Lira");
  const ranks = await page.locator(".ch-board li").evaluateAll(items => items.map(li => li.value));
  await click("start");
  await click("center");
  await click("guess");
  await page.getByRole("alert").waitFor();
  const consumed = await page.evaluate(() => window.__app.emit("mapclick", { x: 520, y: 220 }));
  await click("practice");
  await click("start");
  await page.locator(".ch-clock").waitFor();
  const savedName = await page.evaluate(() => localStorage.getItem("albciv.challenge.name"));

  // The first practice save succeeds. Later writes fail while the stale save is still readable.
  await page.evaluate(() => {
    const write = Storage.prototype.setItem;
    window.restoreWrites = () => { Storage.prototype.setItem = write; };
    Storage.prototype.setItem = function(key, value) {
      if (key === "albciv.challenge.practice") throw new DOMException("Full", "QuotaExceededError");
      return write.call(this, key, value);
    };
  });
  await click("center");
  await click("guess");
  await click("next");
  const round = await page.locator(".ch-meta span").innerText();
  assert.deepEqual({ ranks, consumed, errors, savedName, round },
    { ranks: [1, 1, 3], consumed: true, errors: [], savedName: "Lira", round: "Round 2 of 5" });

  // A second tab completes the stored game while this tab has unsaved answers.
  const other = await page.context().newPage();
  await other.route("**/challenge-service.json", route => route.fulfill({ json: { api: null } }));
  await other.goto(new URL("#challenge=daily", base).href);
  for (let i = 0; i < 5; i++) {
    for (const action of ["center", "guess", "next"]) {
      await other.locator(`[data-do="${action}"]`).click();
    }
  }
  await other.locator(".ch-recap").waitFor();
  const saved = () => page.evaluate(() => localStorage.getItem("albciv.challenge.practice"));
  const completed = await saved();
  assert.equal(JSON.parse(completed).phase, "finished");
  await page.evaluate(() => window.restoreWrites());
  await click("center");
  await click("guess");
  assert.equal(JSON.parse(await saved()).phase, "finished", "a stale tab overwrote a completed game");
  assert.equal(await saved(), completed);
  await page.locator(".ch-recap").waitFor();
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await launchBrowser();
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    context.setDefaultTimeout(10000);
    const page = await context.newPage();
    await check(page);
    console.log("Leaderboard ties, service outage, full browser storage and cross-tab recovery: passed");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
