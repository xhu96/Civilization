// Exercise both country profiles, search aliases, shared views and the illustrated terrain.
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs/promises");
const { launchBrowser, openTool } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";
const out = path.resolve(__dirname, "../evidence/kosovo");

async function check(browser, mobile) {
  const width = mobile ? 390 : 1440;
  const ctx = await browser.newContext({ viewport: { width, height: mobile ? 844 : 900 }, isMobile:mobile, hasTouch:mobile });
  const p = await ctx.newPage();
  p.setDefaultTimeout(10000);
  const errors = [];
  p.on("pageerror", e => errors.push(String(e)));
  p.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  const go = async hash => {
    await p.goto("about:blank");
    await p.goto(base + hash);
    await p.waitForFunction(() => window.__app?.data.infrastructure && window.__app?.data.trade);
  };
  const shot = async name => {
    await p.waitForFunction(() => !window.__app.cam.moving);
    await p.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    await p.screenshot({ path:path.join(out, (mobile ? "phone-" : "") + name + ".png") });
  };
  await go("");
  await shot("atlas");
  await p.locator("#country").selectOption("XK");
  const report = p.locator("#yield-report");
  await openTool(p, '.yield[data-report="population"]');
  assert.match(await report.innerText(),/Kosovo/i);
  assert.match(await report.innerText(),/2024/);
  await report.locator('.yr-row[data-kind="state"]').first().click();
  assert.equal(await p.evaluate(() => window.__app.w.raw.states[window.__app.state.selectedState].country), "XK");
  assert.match(await p.locator("#city-panel").innerText(),/District/i);
  await go("#country=XK");
  await shot("kosovo");
  const search=p.locator("#search-input");
  for(const alias of ["Prishtine","Prishtinë","Prishtina","Pristina","Приштина"]) {
    await search.fill(alias);
    await p.locator(".sr-item").filter({hasText:"Prishtinë"}).first().waitFor();
  }
  await p.locator(".sr-item").filter({hasText:"Prishtinë"}).first().click();
  await p.locator(".cv-open").click();
  await p.waitForFunction(() => window.__app.cityView?.model?.city?.id==="XK-19");
  assert.match(await p.locator(".cv-headline").innerText(),/227,466/);
  await shot("prishtine");
  await p.waitForFunction(() => location.hash.includes("view=city"));
  await p.reload();
  await p.locator(".cv-name").waitFor();
  assert.equal(await p.locator("#country").inputValue(),"XK");
  await go("#country=XK&lens=density");
  await p.locator("#legend a").first().waitFor();
  assert.ok((await p.locator("#legend a").evaluateAll(as=>as.map(a=>a.href))).some(url=>url.includes("rks-gov.net")));
  if(!mobile) {
    await shot("density");
    for(const id of ["people","knowledge","economy","prosperity","land","energy","culture","commerce","explorer"]) {
      await go("#country=XK&advisor="+id);
      await p.locator(".adv-body").waitFor();
      await p.locator(".adv-loading").waitFor({state:"detached"});
      assert.doesNotMatch(await p.locator(".adv-body").innerText(),/NaN|undefined|could not load|Something went wrong/i);
      const data=await p.evaluate(async()=>{const d=await window.__app.advisors.ensureData();return [d.levels.states.rows.length,d.levels.counties.rows.length];});
      assert.deepEqual(data,[7,38]);
      if(id==="people") await shot("people");
    }
    for (const [name, at] of [["rugova","5580,294,3"],["kosovo-plain","6819,507,3"],["ujman","6162,-125,3"]]) {
      await go("#country=XK&at="+at);
      await shot(name);
    }
    await go("#country=XK&advisor=people");
    await p.locator(".adv-bar").first().waitFor();
    await p.locator("#country").selectOption("AL");
    await p.waitForFunction(()=>window.__app.advisors.data()?.levels.counties.rows.length===61);
    await p.locator("#country").selectOption("XK");
    await p.waitForFunction(()=>window.__app.advisors.data()?.levels.counties.rows.length===38);
    await p.locator("#atlas-home").click();
    await p.waitForFunction(()=>!window.__app.mode && window.__app.country==="XK" && !window.__app.cam.moving);
    await go("#at=4675,2793,5");
    const fixed = await p.evaluate(()=>({x:window.__app.cam.x,y:window.__app.cam.y-window.__app.w.raw.projection.shareOffsetY}));
    assert.equal(fixed.x,4675);
    assert.equal(fixed.y,2793);
  }
  if (!mobile) await p.route("**/js/ext/cityView/index.js", async route => {
    await new Promise(resolve=>setTimeout(resolve,1000));
    await route.continue();
  });
  await go("#city=50&view=city");
  await p.locator(".cv-name").waitFor();
  assert.equal(await p.locator("#country").inputValue(),"AL");
  assert.match(await p.locator(".cv-headline").innerText(),/598,176/);
  assert.deepEqual(errors,[]);
  console.log(width,"country reports, city counts, aliases, links and map verified");
  await ctx.close();
}
(async()=>{
  await fs.mkdir(out,{recursive:true});
  const b=await launchBrowser();
  try { await check(b,false); await check(b,true); }
  finally { await b.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
