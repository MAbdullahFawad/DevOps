const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({channel:process.env.DEMO_CHROME});
  try {
    const base = process.env.SIGNAL_URL || 'http://localhost:4200';
    const page = await browser.newPage();
    page.on("pageerror", (e) => console.error(e));
    page.on("console", (msg) => console.log(msg.text()));
    await page.goto(base);
    const alias='demo_'+Date.now();
    const password=require('crypto').randomBytes(16).toString('hex');
    const click = name => page.getByRole('button',{name,exact:true}).click();
    async function credentials(name) {
      await page.locator('[name=username]').fill(name);
      await page.locator('[name=secret]').fill(password);
    }
    await page.locator('summary').filter({hasText:'Research notebook'}).click();
    await credentials(alias);
    for (const name of ['Register','Sign in']) {
      const button = page.getByRole('button',{name,exact:true});
      await button.hover();
      assert.notEqual(...await button.evaluate(el=>[getComputedStyle(el).color,getComputedStyle(el).backgroundColor]));
    }
    await click('Register');
    const logout = page.getByRole('button',{name:'Sign out',exact:true});
    assert.equal(await logout.evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(22, 87, 205)');
    await click('Sign out');
    await credentials(alias);
    await click('Sign in');
    await page.getByText('Sign out',{exact:true}).waitFor();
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
    await click('Save result');
    await page.locator('.entry').first().click();
    await page.getByText('Saved prediction · password').waitFor();
    const id=(await page.locator('.entry').first().innerText()).match(/#(\d+)/)[1];
    await page.screenshot({ path: "flow.png", fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      390,
    );
    await page.locator("input[name=duration]").fill("0.51");
    await page.locator(".prob-row").first().waitFor({ state: "detached" });
    await click('Sign out');
    await credentials(alias+'_b');
    await click('Register');
    await page.getByText('Sign out',{exact:true}).waitFor();
    assert.equal((await page.request.get(base+'/api/records/'+id)).status(),404);
    await click('Sign out');
    await page.locator('[name=username]').waitFor();
    assert.equal((await page.request.get(base+'/api/records')).status(),401);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});

