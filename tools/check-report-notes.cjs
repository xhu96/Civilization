// Checks the prose carried by each published dataset and a selection of live, interactive dossiers.
const assert = require("node:assert/strict");
const { webkit,devices } = require("playwright");
const { launchBrowser, openTool } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";

async function verify(engine, options, name) {
  const browser = await engine();
  try {
    const page = await browser.newPage(options);
    const errors = [];
    page.on("pageerror",e=>errors.push(e.message));
    await page.goto(base+"#country=AL&city=50&view=city");
    await page.locator(".cv-name").waitFor();
    const select = async code => {
      await openTool(page, "#btn-settings");
      await page.locator("#interface-language").selectOption(code);
      await page.waitForFunction(c=>document.documentElement.lang===c,code);
      await page.locator("#settings [data-done]").click();
    };
    for (const code of ["it","sq-AL","sq-XK"]) {
      await select(code);
      const result=await page.evaluate(async()=>{
        const { translate }=await import("./js/i18n/index.js");
        const read=async file=>(await fetch("./data/"+file+".json")).json();
        const [cities,places,counties,resources,wonders,sources,nation,admin,trade]=await Promise.all(
          ["cities","gazetteer","counties","resources","wonders","sources","nation","admin-2027","trade"].map(read));
        const notes=new Map();
        function add(s,cc="AL"){if(typeof s==="string" && s.length>20) notes.set(cc+"|"+s,[s,cc]);}
        for(const c of cities) {
          for(const s of [c.populationNote,c.seatGeography?.note,c.missingPopulationNote?.text,
            ...(c.specializations||[]).map(v=>v.description)]) add(s,c.country);
        }
        for(const p of places.places)add(p.settlementPopulation?.identity?.note,"XK");
        for(const f of counties.fields) for(const code of ["AL","XK"])add(f.descriptionByCountry?.[code]||f.description,code);
        for(const r of resources.items){add(r.detail,r.country);add(r.locationNote,r.country);}
        for(const r of sources)add(r.description);
        for(const w of wonders.wonders)add(w.detail,w.country);
        for(const r of admin.limits)add(r);
        for(const c of ["AL","XK"])for(const y of nation.countryYields[c])add(y.description,c);
        add(trade.path_note);
        const misses=[...notes.values()].filter(([s,c])=>translate(s,c)===s).map(([s])=>s);
        return {count:notes.size,misses};
      });
      assert.deepEqual(result.misses,[],code+" untranslated data notes (first three): "+JSON.stringify(result.misses.slice(0,3)));
      await page.goto(base+"#country=AL&city=50&view=city");
      // The city header appears before the district data has loaded.
      await page.locator("[data-districts] article").first().waitFor({state:"attached"});
      const info=await page.locator('[data-districts]').innerText();
      assert.ok(!/national share|completed tertiary education/.test(info),info);
      assert.match(info,/35,7%/);
      assert.match(info,/1,83/);
      await page.goto(base+"#country=AL&city=32");
      const seat=await page.locator("[data-seat-geography]").innerText();
      assert.ok(["Sofratik","Jorgucat","100/2026","2027"].every(s=>seat.includes(s)),seat);
      assert.doesNotMatch(seat,/taking office|identifies Jorgucat/);
      await page.goto(base+"#country=XK&site=resource:osm-w186896649");
      const energy=page.locator('[data-site-key="resource:osm-w186896649"] .cp-section p');
      await energy.waitFor();
      const power=await energy.innerText();
      assert.ok(["ERO","ASK","2025","Ujmani","Ibër-Lepenc"].every(s=>power.includes(s)),power);
      assert.doesNotMatch(power,/the ranking|The marker|publish different|project assessment/);
      await page.goto(base+"#country=XK&site=passengers:BKPR:LFSB");
      const pair=page.locator('[data-site-key="passengers:BKPR:LFSB"] .cp-section');
      await pair.waitFor();
      const air=await pair.innerText();
      assert.match(air,/468[.,\s\u00a0\u202f]?333/);
      assert.match(air,/200[.,\s\u00a0\u202f]?039/);
      assert.doesNotMatch(air,/both flight directions|countries publish|passengers may connect/i);
      await page.goto(base+"#country=XK&advisor=culture");
      await page.locator(".adv-caveats").first().waitFor();
      const caveats=await page.locator(".adv-caveats").first().innerText();
      assert.match(caveats,/40[.,\s\u00a0\u202f]?500/);
      assert.match(caveats,/35[.,\s\u00a0\u202f]?000/);
      assert.match(caveats,/5[.,\s\u00a0\u202f]?500/);
      assert.match(caveats,/42[.,\s\u00a0\u202f]?600/);
      assert.ok(caveats.includes("Culture Statistics 2025"));
      assert.doesNotMatch(caveats,/the national total|each reporting country/i);
      const list=await page.locator(".adv-sources ul a[translate=no]").evaluateAll(es=>es.map(e=>[e.href,e.textContent.replace(/ ↗$/u,"")]));
      assert.ok(list.length>0);
      const refs=await page.evaluate(async()=>JSON.parse(await (await fetch("./data/sources.json")).text()).map(s=>[s.homepage,s.title]));
      for(const [url,title] of list)assert.ok(refs.some(([u,t])=>u===url && title===t),title);
      await page.goto(base);
      await openTool(page, "#btn-pedia");
      await page.locator('#pedia-nav button[data-page="Sources"]').click();
      const titles=await page.locator("#pedia-body h4").allTextContents();
      assert.deepEqual(titles,refs.map(([,title])=>title));
      await page.keyboard.press("Escape");
      console.log(name,code,result.count,"data notes translated; original source titles and live figures verified");
    }
    await select("en");
    await page.goto(base+"#country=AL&city=50&view=city");
    await page.locator("[data-districts]").getByText(/national share/).first().waitFor({state:"attached"});
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
}
(async()=>{
  await verify(launchBrowser,{viewport:{width:1440,height:900}},"Chrome");
  await verify(()=>webkit.launch(),{...devices["iPhone 13"],viewport:{width:390,height:844}},"WebKit iPhone 13");
})().catch(err=>{console.error(err);process.exitCode=1;});
