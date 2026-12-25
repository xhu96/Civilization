// Integration checks and comparison captures for the two local editions. Requires Playwright and Chrome.
const { launchBrowser, openTool } = require("./browser.cjs");
const { devices } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";
const out = process.env.ALBCIV_EVIDENCE_DIR || path.join(__dirname, "../evidence/albania");
(async () => {
  const browser = await launchBrowser();
  try {
    for (const mobile of [false,true]) {
      const label=mobile?"phone":"desktop";
      const context=await browser.newContext(mobile ? {...devices["Pixel 7"], viewport:{width:390,height:844}} : {viewport:{width:1440,height:900}});
      const p=await context.newPage();
      p.setDefaultTimeout(7500);
      const problems=[];
      p.on("pageerror",e=>problems.push(e.message));
      p.on("console",m=>{ if(["error","warning"].includes(m.type())) problems.push(m.text()); });
      await p.goto(base);
      await p.waitForSelector("#btn-advisors");
      await p.waitForFunction(()=>window.__app?.data.infrastructure && window.__app.data.trade);
      const capture=async name=>{await p.waitForTimeout(800); await p.screenshot({path:path.join(out,name+".png")});};
      const go=async hash=>{await p.goto("about:blank");await p.goto(base+hash);await p.waitForSelector("#btn-advisors");};
      const text=sel=>p.locator(sel).innerText();
      assert.match(await p.title(),/AlvaCiv/);
      await go("#country=AL");
      await p.waitForFunction(()=>!window.__app.cam.moving);
      await capture(mobile?"phone-national":"national");
      const search=p.locator("#search-input");
      for(const q of ["Durres","Durrës"]) {
        await search.fill(q);const result=p.locator(".sr-item").filter({hasText:"Durrës municipality"}).first();
        await result.waitFor();assert.match(await result.innerText(),/Durrës/i);
      }
      await p.locator(".sr-item").filter({hasText:"Durrës municipality"}).first().click();
      await p.locator(".cv-open").click();
      await p.locator(".cv-name").waitFor();
      assert.match(await text(".cv-name"),/Durrës/i); await capture(mobile?"phone-city":"city");
      await p.waitForFunction(()=>location.hash.includes("view=city"));
      const shareCity=p.url();await p.reload();await p.locator(".cv-name").waitFor();assert.match(await text(".cv-name"),/Durrës/i);
      await p.locator(".cv-close").click();
      await go("");
      await p.locator("#btn-lenses").click(); await p.locator('.lp-tile[data-id="density"]').click();
      await p.locator("#legend:not([hidden]) a[href]").first().waitFor();
      assert.match(await text("#legend"),/density/i);
      const source=p.locator("#legend a").first();
      const target=await source.getAttribute("href");
      const opened=Promise.race([
        p.waitForEvent("download",{timeout:25000}).then(d=>({url:d.url(),download:d.suggestedFilename()})),
        context.waitForEvent("page",{timeout:25000}).then(async tab=>{
          await tab.waitForURL(/^https:/,{timeout:20000});
          const url=tab.url();await tab.close();return {url};
        })
      ]);
      await source.click();const result=await opened;assert.equal(decodeURI(result.url),decodeURI(target));
      console.log(label,"opened source",result);
      await capture(mobile?"phone-lens":"lens");
      await p.locator("#btn-advisors").click();
      const card=p.locator(".adv-card[data-adv=economy]");await card.click();await p.locator(".adv-bar").first().waitFor();
      await capture(mobile?"phone-advisor":"advisor");
      await p.locator(".adv-bar").first().click();
      await p.waitForFunction(()=>window.__app.state.selectedState!=null);
      assert.match(await text("#city-panel"),/GDP/);
      if(!mobile) {
        for(const id of ["land","people","prosperity","culture","knowledge","commerce","energy","explorer"]) {
          await go("#advisor="+id);await p.locator(".adv-body").waitFor();await p.locator(".adv-loading").waitFor({state:"detached"});
          const body=await text(".adv-body");assert.doesNotMatch(body,/Something went wrong|could not load|nothing to report|NaN|undefined/);
          console.log(id,body.slice(0,85).replace(/\s+/g," "));
          if(id==="land") {
            await p.getByRole("button",{name:"Built-up lens"}).click();
            await p.waitForFunction(()=>location.hash.includes("lens=developed"));
            assert.match(await text("#legend"),/Built-up land/);
          }
          if(id==="explorer"){await p.locator(".adv-tr").first().click();await p.locator(".cv-name").waitFor();}
        }
        for(const [name,hash] of [["regional","#at=5145,2917,1.5"],["local","#at=4752,2750,3.35"]]){
          await go(hash);await capture(name);
        }
        await go("");await openTool(p, "#btn-help");
        await p.keyboard.press("Tab");assert.match(await p.locator(":focus").getAttribute("href"),/karpathy/);
        await p.keyboard.press("Tab");assert.match(await p.locator(":focus").getAttribute("class"),/help-close/);
        await p.keyboard.press("Escape");
        await go("");await openTool(p, ".yield[data-report=gold]");assert.match(await text("#yield-report"),/ALL/);
        await p.locator(".yr-row").first().click();assert.match(await text("#city-panel"),/Regional accounts/i);
      }
      await go("");await openTool(p, "#btn-pedia");await p.locator('#pedia-nav [data-page=Sources]').click();
      assert.ok(await p.locator("#pedia-body a[href^='https://']").count()>15);
      console.log(label,"city deep link",shareCity,"errors",problems);
      assert.deepEqual(problems,[]);
      await context.close();
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
