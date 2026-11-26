// Run against an isolated local stack with a seeded administrator.
const assert = require("node:assert/strict");
const { randomBytes } = require("node:crypto");
const { chromium } = require(
  process.env.PLAYWRIGHT_MODULE ?? "playwright-core",
);

async function signIn(page, base, credentials) {
  await page.goto(base + "/login", { waitUntil: "domcontentloaded" });
  await page.getByLabel("Email address").fill(credentials.email);
  await page.getByLabel("Password", { exact: true }).fill(credentials.password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/account");
}

async function main() {
  const base = process.env.VIGILON_BROWSER_BASE;
  const administrator = {
    email: process.env.VIGILON_BROWSER_EMAIL,
    password: process.env.VIGILON_BROWSER_PASSWORD,
  };
  assert(base && administrator.email && administrator.password);
  assert(
    ["127.0.0.1", "localhost", "[::1]"].includes(new URL(base).hostname),
    "Use an isolated local VIGILON stack",
  );
  const browser = await chromium.launch({
    executablePath: process.env.VIGILON_CHROME,
    headless: true,
  });

  try {
    const stamp = randomBytes(6).toString("hex");
    const applications = [];
    for (const status of ["approved", "rejected"]) {
      const context = await browser.newContext();
      context.setDefaultTimeout(60000);
      const page = await context.newPage();
      const officialId = stamp + "-" + status;
      const department = "Authority fixture " + officialId;
      const credentials = {
        email: "authority-" + officialId + "@example.com",
        password: randomBytes(24).toString("hex"),
      };
      await page.goto(base + "/register", { waitUntil: "domcontentloaded" });
      await page
        .getByRole("link", { name: "Apply for authority access" })
        .click();
      const form = page.locator("form");
      await form.locator("button[type=submit]:enabled").waitFor();
      await page.getByLabel("Full name").fill(department);
      await page.getByLabel("Email address").fill(credentials.email);
      await page.getByLabel("Contact phone").fill("+12025550118");
      await page.getByLabel("Department").fill(department);
      await page.getByLabel("Official ID").fill(officialId);
      await page.getByLabel("Jurisdiction").fill("Test jurisdiction");
      await page
        .getByLabel("Password (at least 12 characters)")
        .fill(credentials.password);
      assert.deepEqual(
        await form
          .locator("input:invalid")
          .evaluateAll((fields) => fields.map((field) => field.name)),
        [],
        "All application fields should satisfy browser validation",
      );
      await page
        .getByRole("button", { name: "Submit authority application" })
        .click();
      await page
        .getByText("Application submitted for administrator review.")
        .waitFor();
      await signIn(page, base, credentials);
      await page
        .getByText("Authority verification: pending", { exact: true })
        .waitFor();
      await page.goto(base + "/authority-applications", {
        waitUntil: "domcontentloaded",
      });
      await page.getByText("Permission denied", { exact: true }).waitFor();
      assert.equal(
        await page.getByText(officialId, { exact: true }).count(),
        0,
      );
      applications.push({ context, officialId, status });
    }

    const page = await browser.newPage();
    page.setDefaultTimeout(60000);
    await signIn(page, base, administrator);
    await page.goto(base + "/command-centre", {
      waitUntil: "domcontentloaded",
    });
    await page.getByRole("link", { name: "Authority Applications" }).click();
    await page.getByRole("heading", { name: "Pending applications" }).waitFor();

    let reviewUrl;
    for (const { context, officialId, status } of applications) {
      const row = page.getByRole("listitem").filter({ hasText: officialId });
      const approve = status === "approved";
      const button = row.getByRole("button", {
        name: approve ? "Approve" : "Reject",
        exact: true,
      });
      await button.click();
      if (approve) {
        await row.getByRole("button", { name: "Cancel" }).click();
        await button.click();
      }
      const review = page.waitForRequest(
        (request) =>
          request.method() === "PUT" && request.url().endsWith("/review"),
      );
      await row
        .getByRole("button", {
          name: approve ? "Confirm approval" : "Confirm rejection",
        })
        .click();
      reviewUrl = (await review).url();
      await page
        .getByText("Application " + status + ".", { exact: true })
        .waitFor();
      await row.waitFor({ state: "detached" });
      const response = await context.request.get(base + "/api/auth/me");
      assert.equal(response.status(), 200);
      const account = await response.json();
      assert.equal(account.authority_status, status);
      assert.equal(account.role, approve ? "authority" : "applicant");
    }

    await page.reload();
    for (const { officialId } of applications) {
      assert.equal(
        await page.getByText(officialId, { exact: true }).count(),
        0,
      );
    }

    const rejected = applications[1].context;
    const me = await rejected.request.get(base + "/api/auth/me");
    const { csrf_token } = await me.json();
    const forbidden = await rejected.request.put(reviewUrl, {
      headers: { Origin: base, "X-CSRF-Token": csrf_token },
      data: { approved: true },
    });
    assert.equal(forbidden.status(), 403);
    console.log(
      "Authority submission, approval, rejection, persistence and access isolation passed.",
    );
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
