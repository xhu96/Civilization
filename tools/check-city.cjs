// Exercise the City View on desktop and phone using the local static server.
const { launchBrowser } = require("./browser.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, width, height) {
  const base = process.env.ALBCIV_URL || "http://127.0.0.1:8770/";
  const phone = width < 600;
  const page = await browser.newPage({viewport:{width,height},deviceScaleFactor:1,isMobile:phone,hasTouch:phone});
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  async function open(id) {
    await page.goto("about:blank");
    await page.goto(base + "#city="+id+"&view=city");
    await page.locator(".cv-name").waitFor();
  }
  await page.goto(base);
  await page.waitForSelector("#btn-advisors");
  await page.locator("#search-input").fill("Tirane");
  const option = page.getByRole("option").filter({hasText:"Tiranë municipality · Tiranë qark"}).first();
  await option.click();
  await page.getByRole("button",{name:"Open City View"}).click();
  await page.waitForSelector(".cv-fig canvas");
  const heading=await page.locator(".cv-headline").innerText();
  assert.match(heading,/389,323/);assert.match(heading,/598,176/);
  assert.equal(await page.locator(".cv-fig canvas").count(),20);
  await page.locator(".cv-fig[data-k='child']").first().click();
  assert.match(await page.locator("[data-row=age] .cv-cz-out").innerText(),/municipality/);
  assert.equal(await page.locator(".cv-cmp-n[data-peer]").count(),5);
  await page.locator(".cv-dock").evaluate(d => d.scrollTo(0,0));
  await page.waitForTimeout(1100);
  await page.screenshot({path:path.resolve(__dirname,"../evidence/albania/city-"+width+".png")});
  await page.locator("[data-tab=districts]").click();
  await page.getByText("Tertiary attainment",{exact:true}).last().waitFor();
  const peer=page.locator(".cv-cmp-n[data-peer]").first();
  const id=await peer.getAttribute("data-peer");
  await peer.click();
  await page.waitForFunction(id=>window.__app.cityView.model.city.id===id,id);
  await open("10");
  await page.locator("button[data-landmark]").filter({hasText:"Porti i Durrësit"}).click();
  assert.match(await page.locator(".cv-dock").innerText(),/7,750,100 tonnes handled/);
  await open("39");
  assert.match(await page.locator(".cv-headline").innerText(),/Separate count unavailable/);
  await open("46");
  const site=page.locator("button[data-site]").filter({hasText:"Koman"});await site.click();
  assert.match(await site.innerText(),/600 MW/);
  const source=await page.locator(".cv-dock a").filter({hasText:"Koman Hydroelectric Power Station · source"}).getAttribute("href");
  assert.match(source,/^https:\/\/ere\.gov\.al\/.*RAPORTI_VJETOR_2025\.pdf#page=31$/);
  const village=await page.evaluate(()=>window.__app.data.cities.find(c=>c.country==="AL"&&c.placeType==="village"&&!c.isMunicipalSeat&&c.population==null));
  await open(village.id);
  assert.match(await page.locator(".cv-headline").innerText(),/Separate count unavailable/);
  const seat=page.locator(".cv-headline [data-peer]");
  assert.equal(await seat.getAttribute("data-peer"),village.municipality_id);await seat.click();
  await page.waitForFunction(id=>window.__app.cityView.model.city.id===id,village.municipality_id);
  await open("XK-19");
  await page.locator(".cv-fig canvas").first().waitFor();
  const kosovoHead = await page.locator(".cv-headline").innerText();
  assert.match(kosovoHead, /143,469/);
  assert.match(kosovoHead, /227,466/);
  assert.match(kosovoHead, /2024/);
  assert.equal(await page.locator("#country").inputValue(), "XK");
  assert.equal(await page.locator(".cv-cz-us span").first().innerText(), "XK");
  assert.equal(await page.locator(".cv-fig canvas").count(), 20);
  assert.match(await page.locator(".cv-headline a").getAttribute("href"), /askdata.rks-gov.net/);
  await open("XK-38");
  const northern = await page.locator(".cv-head").innerText();
  assert.match(northern, /7,920/);
  assert.match(northern, /2,089/);
  assert.match(northern, /northern estimates/i);
  await page.screenshot({path:path.resolve(__dirname,"../evidence/albania/kosovo-city-"+width+".png")});
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(width,"passed city search, figures, peer navigation, districts, source links, site focus, missing city population and village-to-municipality navigation");
}
(async()=>{
  const browser=await launchBrowser();
  try {await Promise.all([check(browser,1440,900),check(browser,390,844)]);} finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
