import { expect, test } from "@playwright/test";

const API = process.env.API_URL ?? "http://localhost:8000";

test("the packaged demo is healthy and labeled", async ({ page, request }) => {
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (message) => {
    if (/Content Security Policy/i.test(message.text())) problems.push(message.text());
  });

  expect((await request.get(`${API}/health/ready`)).status()).toBe(200);
  const home = await page.goto("/");
  expect(home?.headers()["x-frame-options"]).toBe("DENY");
  await expect(page.getByRole("note")).toContainText("Bản demo");

  await page.getByRole("button", { name: "Nguồn 2" }).click();
  await expect(page.locator("[aria-current=true]")).toContainText("trang 5");
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Learn from your own");
  expect(problems).toEqual([]);
});

for (const width of [360, 768, 1440]) {
  test(`the landing page fits ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
}
