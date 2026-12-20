const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    page.on("pageerror", (e) => console.error(e));
    page.on("console", (msg) => console.log(msg.text()));
    await page.goto("http://localhost:4200");
    await page.locator("input[name=duration]").waitFor();
    await page.getByRole("button", { name: /Load sample/ }).click();
    await page.getByText(/Benchmark sample loaded/).waitFor();
    const response = page.waitForResponse((r) =>
      r.url().endsWith("/api/predict"),
    );
    await page.getByRole("button", { name: /Analyze flow/ }).click();
    const data = await (await response).json();
    assert.equal(data.predicted_attack_type, "password");
    assert.equal(Object.keys(data.class_probabilities).length, 10);
    await page.locator("h3").filter({ hasText: "password" }).waitFor();
    assert.equal(await page.locator(".prob-row").count(), 10);
    assert.equal(
      await page
        .locator("body")
        .evaluate((el) => getComputedStyle(el).backgroundColor),
      "rgb(255, 255, 255)",
    );
    await page.screenshot({ path: "flow.png", fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      390,
    );
    await page.locator("input[name=duration]").fill("0.51");
    await page.locator(".prob-row").first().waitFor({ state: "detached" });
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
