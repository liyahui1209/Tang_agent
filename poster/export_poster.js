const path = require("path");
const { chromium } = require("playwright");

const root = __dirname;
const htmlPath = path.join(root, "tangce_agent_poster.html");
const pngPath = path.join(root, "tangce_agent_poster.png");
const pdfPath = path.join(root, "tangce_agent_poster.pdf");

(async () => {
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
  } catch (error) {
    browser = await chromium.launch({ headless: true, channel: "msedge" });
  }
  const page = await browser.newPage({
    viewport: { width: 800, height: 2000 },
    deviceScaleFactor: 2,
  });

  await page.goto(`file://${htmlPath.replace(/\\/g, "/")}`, { waitUntil: "networkidle" });
  await page.screenshot({ path: pngPath, fullPage: true });
  await page.pdf({
    path: pdfPath,
    printBackground: true,
    width: "80cm",
    height: "200cm",
    margin: { top: "0", right: "0", bottom: "0", left: "0" },
    preferCSSPageSize: true,
  });
  await browser.close();

  console.log(`PNG: ${pngPath}`);
  console.log(`PDF: ${pdfPath}`);
})();
