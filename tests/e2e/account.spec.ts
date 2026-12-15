import { expect, test } from "@playwright/test";
import { addSample, alert, createWorkspace, register, SAMPLE } from "./helpers";

test("settings apply at once and the export holds the learner's data", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);
  await page.goto("/settings/");
  await page.getByRole("radio", { name: "Tối" }).check();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Tải dữ liệu của tôi" }).click();
  const chunks: Buffer[] = [];
  for await (const chunk of await (await download).createReadStream()) chunks.push(chunk as Buffer);
  const data = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  expect(data.workspaces[0].documents[0].filename).toBe(SAMPLE);
});

test("deleting the account ends the session and the password stops working", async ({ page }) => {
  const email = await register(page);
  await createWorkspace(page, "Tạm thời");
  await page.goto("/settings/");
  await page.getByRole("button", { name: "Xóa tài khoản" }).click();
  await page.getByLabel(/để xác nhận/).fill(email);
  await page.getByRole("button", { name: "Xóa vĩnh viễn" }).click();
  await page.waitForURL(/\/login\//);

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Mật khẩu").fill("e2e-only-password");
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(alert(page)).toContainText("chưa đúng");
});

test("an account, a workspace and a theme need only the keyboard", async ({ page }) => {
  const tabTo = async (name: string | RegExp, role: "link" | "button" | "radio" | "textbox") => {
    const target = page.getByRole(role, { name }).first();
    await target.waitFor();
    for (let step = 0; step < 40; step++) {
      if (await target.evaluate((node) => node === document.activeElement)) return target;
      await page.keyboard.press("Tab");
    }
    throw new Error(`not reachable by Tab: ${name}`);
  };
  await register(page);
  await page.goto("/workspaces/");
  await tabTo("Tạo không gian học", "button");
  await page.keyboard.press("Enter");
  await page.getByRole("dialog").waitFor();
  await tabTo("Tên", "textbox");
  await page.keyboard.type("Bàn phím");
  await page.keyboard.press("Enter");
  await page.waitForURL(/\/workspace\/\?id=/);

  await page.goto("/settings/");
  await tabTo("Theo thiết bị", "radio");
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("radio", { name: "Sáng" })).toBeChecked();
  const focus = await page.evaluate(() => {
    const radio = document.activeElement!;
    const label = radio.closest("label") ?? radio;
    return [radio, label].some((node) => getComputedStyle(node).outlineStyle !== "none");
  });
  expect(focus).toBe(true);
});
