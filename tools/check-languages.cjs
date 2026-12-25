// Uses a static practice game so exercising all five rounds never adds a test score to the shared board.
const assert = require("node:assert/strict");
const { webkit, devices } = require("playwright");
const { launchBrowser, openTool } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";

async function run(phone) {
  const browser = phone ? await webkit.launch() : await launchBrowser();
  const dimensions = phone ? {...devices["iPhone 13"], viewport:{width:390,height:844}} : {viewport:{width:1440,height:900}};
  const errors = [];
  try {
    const ctx = await browser.newContext(dimensions);
    await ctx.route("**/challenge-service.json",r=>r.fulfill({contentType:"application/json",body:'{"api":null}'}));
    const page = await ctx.newPage();
    page.on("pageerror",error=>errors.push(error.message));
    page.on("console",message=>{if(message.type()==="error")errors.push(message.text());});
    async function choose(code) {
      await openTool(page, "#btn-settings");
      const select=page.locator("#interface-language");
      assert.deepEqual(await select.locator("option").evaluateAll(opts=>opts.map(o=>o.value)),["sq-AL","sq-XK","en","it"]);
      await select.selectOption(code);
      await page.waitForFunction(c=>document.documentElement.lang===c,code);
      const hint = {en:"Your choice is saved in this browser.",it:"La scelta viene salvata in questo browser.",
        "sq-AL":"Zgjedhja ruhet në këtë shfletues.","sq-XK":"Zgjedhja jote ruhet në këtë shfletues."};
      assert.equal(await page.locator("#language-hint").innerText(),hint[code]);
      await page.locator("#settings [data-done]").click();
    }
    await page.goto(base+"#challenge=daily");
    await page.locator("[data-do=start]").waitFor();
    assert.equal(await page.locator("html").getAttribute("lang"),"en");
    await choose("it");
    await page.getByRole("button",{name:"Inizia la sfida"}).click();
    await page.locator(".ch-clock").waitFor();
    const place=await page.locator(".ch-content h3").innerText();
    await page.getByRole("button",{name:"Usa il centro della mappa"}).click();
    await choose("sq-XK");
    assert.equal(await page.locator(".ch-content h3").innerText(),place);
    await page.getByRole("button",{name:"Konfirmo shenjën"}).click();
    await page.locator(".ch-result").waitFor();
    assert.match(await page.locator(".ch-result").innerText(),/pikë/);
    await page.reload();
    await page.locator(".ch-result").waitFor();
    assert.match(await page.locator(".ch-content").innerText(),/Vendi tjetër/);
    await choose("sq-AL");
    for(let step=2;step<=5;step++) {
      await page.getByRole("button",{name:"Vendi tjetër"}).click();
      await page.locator(".ch-clock").waitFor();
      await page.locator("[data-do=center]").click();
      await page.locator("[data-do=guess]").click();
      await page.locator(".ch-result").waitFor();
    }
    await page.getByRole("button",{name:"Shiko rezultatet"}).click();
    assert.equal(await page.locator(".ch-recap li").count(),5);
    await page.goto(base+"#country=XK&advisor=explorer");
    await page.getByRole("button",{name:"100 mijë banorë e lart"}).click();
    await page.locator(".adv-summary").filter({hasText:"3 nga 38 komuna"}).waitFor();
    await choose("it");
    await page.locator(".adv-summary").filter({hasText:"3 comuni su 38"}).waitFor();
    const value=page.getByRole("textbox",{name:"Valore"});
    await value.fill("100.000");
    await value.press("Enter");
    await page.locator(".adv-fchip button").nth(1).waitFor();
    assert.match(await page.locator(".adv-summary").innerText(),/3 comuni su 38/);
    assert.equal(await page.evaluate(async()=> {
      const {parseNum}=await import("./js/ext/advisors/core/fmt.js");
      return parseNum("12,5%", "pct", document.documentElement.lang);
    }),.125);
    await page.goto(base+"#country=AL&city=50&view=city");
    await page.locator(".cv-name").filter({hasText:"Tiranë"}).waitFor();
    await page.locator(".cv-tabs").getByText("Cittadini",{exact:true}).waitFor();
    await page.goto(base+"#lens=density-1975");
    await page.locator("#legend").getByText("Densità di popolazione dal 1975",{exact:true}).waitFor();
    assert.equal(await page.locator("#legend .lg-play").innerText(),"Avvia");
    assert.match(await page.locator("#legend .src a").getAttribute("href"),/copernicus/);
    await choose("en");
    await page.locator("#legend").getByText("Population density since 1975",{exact:true}).waitFor();
    assert.deepEqual(errors,[]);
    console.log(phone?"WebKit iPhone 13 390×844":"Chrome 1440×900","four locales, five rounds, live pin, reload, Explorer, City View and lens passed");
  } finally {await browser.close();}
}
(async()=>{await run(false);await run(true);})().catch(error=>{console.error(error);process.exit(1);});
