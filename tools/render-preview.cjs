// Build the social preview using the real atlas renderer and the header SVG.
// No screenshot of the HUD and no dependency on a trailer or a remote asset.
const fs = require("node:fs/promises");
const path = require("node:path");
const { launchBrowser } = require("./browser.cjs");

async function render(page) {
  await page.goto(process.env.ALBCIV_URL || "http://127.0.0.1:8770/");
  await page.waitForFunction(() => window.__app?.data.trade && !window.__app.cam.moving);
  return page.evaluate(async () => {
    const app = window.__app, crest = document.querySelector("#atlas-home .brand-eagle");
    const name = document.querySelector(".brand-text strong").textContent;
    const [tagline, countries] = document.querySelector(".brand-text .sr-only").textContent.split(" · ");
    await Promise.all([document.fonts.ready, crest.decode()]);
    if (name !== "AlvaCiv" || app.mode || app.state.lens || app.country !== "AL")
      throw new Error("Expected the AlvaCiv terrain overview");

    const card = document.createElement("canvas"), map = document.createElement("canvas");
    const width = card.width = 1600, height = card.height = map.height = 838;
    map.width = 1180;
    if (!app.shareInfo().renderMap(map,map.width,height)) throw new Error("No base map");
    const ctx = card.getContext("2d");
    ctx.fillStyle = "#071421";
    ctx.fillRect(0,0,width,height);
    ctx.drawImage(map,width-map.width,0);
    const coast = ctx.createLinearGradient(430,0,870,0);
    coast.addColorStop(0,"#071421");
    coast.addColorStop(.5,"rgba(7,20,33,.85)");
    coast.addColorStop(1,"rgba(7,20,33,0)");
    ctx.fillStyle = coast;
    ctx.fillRect(0,0,870,height);
    const light = ctx.createRadialGradient(363,308,15,363,337,485);
    light.addColorStop(0,"rgba(58,99,126,.43)");
    light.addColorStop(1,"rgba(21,42,67,0)");
    ctx.fillStyle = light;
    ctx.fillRect(0,0,875,height);

    const x = 368;
    ctx.fillStyle = "#d9ad61";
    ctx.fillRect(83,272,148,2);
    ctx.fillRect(505,272,148,2);
    ctx.shadowColor = "#000b";
    ctx.shadowBlur = 20;
    ctx.shadowOffsetY = 7;
    ctx.drawImage(crest,x-112,161,224,224);
    ctx.textAlign = "center";
    ctx.shadowBlur = 8;
    ctx.shadowOffsetY = 4;
    ctx.fillStyle = "#ffda8b";
    ctx.font = "bold 113px Palatino, Georgia, serif";
    ctx.letterSpacing = "6px";
    ctx.fillText(name.toUpperCase(),x,525,638);
    ctx.font = "34px Palatino, Georgia, serif";
    ctx.fillStyle = "#fff2d4";
    ctx.letterSpacing = "0px";
    ctx.fillText(tagline,x,591);
    ctx.font = "bold 22px system-ui";
    ctx.letterSpacing = "4px";
    ctx.fillStyle = "#efc87b";
    ctx.fillText(countries.toUpperCase(),x,646);
    ctx.letterSpacing = "0px";
    ctx.font = "18px system-ui";
    ctx.fillStyle = "#e5d8bd";
    ctx.fillText("Inspired by USciv by Andrej Karpathy",x,754);
    ctx.font = "14px system-ui";
    ctx.fillText("© OpenStreetMap contributors · INSTAT · ASK · ESA WorldCover · Copernicus DEM",x,780);
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "#e4b55e";
    ctx.lineWidth = 2;
    ctx.strokeRect(10,10,width-20,height-20);
    return card.toDataURL("image/png").split(",")[1];
  });
}
(async () => {
  const browser = await launchBrowser();
  try {
    const page = await browser.newPage({viewport:{width:1024,height:852},locale:"en-US"});
    const png = await render(page);
    await fs.writeFile(path.resolve(__dirname,"../web/og-image.png"),Buffer.from(png,"base64"));
    console.log("Created web/og-image.png (1600 × 838)");
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
