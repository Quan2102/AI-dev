import { expect, test } from "@playwright/test";
import { addSample, ask, createWorkspace, openTab, register, SAMPLE } from "./helpers";

test("from a new account to a cited answer", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);

  await openTab(page, "Hỏi đáp");
  await ask(page, "Khóa công khai của RSA gồm gì?");
  await expect(page.getByText(/modulus n và số mũ công khai e/).first()).toBeVisible();

  await page.getByRole("button", { name: "Nguồn 1" }).click();
  const note = page.getByRole("complementary", { name: "Nguồn" }).locator("[aria-current=true]");
  await expect(note).toContainText(SAMPLE);

  await ask(page, "Thủ đô của nước Pháp là gì?");
  await expect(page.getByText(/không có đủ thông tin để trả lời/)).toBeVisible();

  await page.reload();
  await expect(page.getByRole("heading", { name: "Khóa công khai của RSA gồm gì?" })).toBeVisible();
  await page.getByRole("link", { name: /Xem trong tài liệu/ }).click();
  await expect(page.locator("mark")).toContainText("modulus n và số mũ công khai e");
});

/** One empty page: what a scanned document looks like to a text reader. */
const SCAN = `%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj
trailer<</Root 1 0 R/Size 4>>
%%EOF`;

test("a scanned PDF explains why it cannot be used and can be deleted", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Bản quét");
  await page.getByRole("button", { name: "Đồng ý và tiếp tục" }).click();
  await page
    .locator("input[type=file]")
    .setInputFiles({ name: "scan.pdf", mimeType: "application/pdf", buffer: Buffer.from(SCAN) });
  await openTab(page, "Tài liệu");
  await expect(page.getByText(/bản quét/)).toBeVisible({ timeout: 30_000 });

  await page.getByRole("link", { name: "scan.pdf" }).click();
  await page.getByRole("button", { name: /^Xóa/ }).click();
  await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: /^Xóa/ }).click();
  await page.waitForURL(/\/workspace\//);
  await expect(page.getByText("scan.pdf")).toHaveCount(0);
});

test("another account cannot open a workspace by its address", async ({ page, browser }) => {
  await register(page);
  const id = await createWorkspace(page, "Bí mật của An");

  const other = await (await browser.newContext()).newPage();
  await register(other);
  for (const path of [`/workspace/?id=${id}`, `/chat/?workspace=${id}`]) {
    await other.goto(path);
    await expect(other.getByRole("alert")).toBeVisible();
    await expect(other.getByText("Bí mật của An")).toHaveCount(0);
  }
});
