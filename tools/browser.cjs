const { existsSync } = require("node:fs");
const { chromium } = require("playwright");

function launchBrowser() {
  const executablePath = process.env.ALBCIV_CHROME;
  if (executablePath) return chromium.launch({ executablePath });
  if (existsSync(chromium.executablePath())) return chromium.launch();
  return chromium.launch({ channel: "chrome" });
}

// Secondary tools live in the menu. The indicator strip can collapse independently.
async function openTool(page, selector) {
  const button = page.locator(selector);
  await button.waitFor({ state: "attached" });
  if (!await button.isVisible()) {
    const toggle = await button.getAttribute("data-report") !== null ? "#indicator-toggle" : "#btn-menu";
    await page.locator(toggle).click();
  }
  await button.click();
}

module.exports = { launchBrowser, openTool };
