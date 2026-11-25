// Run against an isolated, seeded test stack. Never use real user credentials here.
const assert = require("node:assert/strict");
const { chromium } = require(
  process.env.PLAYWRIGHT_MODULE ?? "playwright-core",
);

async function main() {
  const base = process.env.VIGILON_BROWSER_BASE;
  const email = process.env.VIGILON_BROWSER_EMAIL;
  const password = process.env.VIGILON_BROWSER_PASSWORD;
  const image = process.env.VIGILON_BROWSER_IMAGE;
  assert(
    base && email && password && image,
    "Set the four VIGILON_BROWSER_* settings",
  );
  const browser = await chromium.launch({
    executablePath: process.env.VIGILON_CHROME,
    headless: true,
  });
  try {
    const page = await browser.newPage();
    await page.goto(base + "/command-centre");
    await page.waitForURL("**/login");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/account");
    for (const width of [390, 768, 1024, 1440, 1920, 3840]) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(base + "/command-centre");
      await page.getByText("Registered cameras", { exact: true }).waitFor();
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        `overflow at ${width}`,
      );
    }
    await page.setViewportSize({ width: 1024, height: 900 });
    await page.goto(base + "/digital-twin");
    if (process.env.VIGILON_BROWSER_TWIN_PROPERTY) {
      await page.getByLabel("Show WebGL view").uncheck();
      await page
        .getByLabel("Property", { exact: true })
        .selectOption({ label: process.env.VIGILON_BROWSER_TWIN_PROPERTY });
      await page
        .getByRole("button", { name: /fixture tower \/ 2.*active/ })
        .click();
      await page.getByText(/restricted zone · notification_pending/).waitFor();
    }
    await page.goto(base + "/video-investigation");
    await page.locator('input[type="file"]').setInputFiles(image);
    await page.getByRole("button", { name: "Process media" }).click();
    await page.getByText("Annotation ready.", { exact: true }).waitFor();
    await page.getByRole("img", { name: "Annotated image" }).waitFor();
    assert(
      await page
        .getByRole("link", { name: "Download annotated output" })
        .isVisible(),
    );
    console.log(
      "PASS authenticated workspace, six widths, optional registered-floor view, real image upload and annotated download",
    );
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
