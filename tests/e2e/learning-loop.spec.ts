import { expect, test } from "@playwright/test";
import { addSample, ask, createWorkspace, fitsWidth, openTab, register } from "./helpers";

test.use({ viewport: { width: 360, height: 740 } });

test("upload, ask, practice, see mastery and follow the next suggestion on a phone", async ({
  page,
}) => {
  await register(page);
  await expect(page.getByText(/Tạo không gian cho môn học đầu tiên/)).toBeVisible();
  const workspace = await createWorkspace(page, "Mật mã học");
  await addSample(page);

  await openTab(page, "Hỏi đáp");
  await ask(page, "Khóa công khai của RSA gồm gì?");
  await page.getByRole("button", { name: "Nguồn 1" }).click();
  // Below 1024 px the source opens as a sheet that Escape closes.
  await expect(page.getByRole("dialog")).toContainText("modulus n");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await fitsWidth(page);

  // Nothing is known yet, so the dashboard suggests a first quiz and shows no score.
  await page.goto("/dashboard/");
  await expect(page.getByRole("heading", { name: /^Kiểm tra thử/ })).toBeVisible();
  await expect(page.getByText(/\d+, (cần ôn lại|đang tiến bộ|vững)/)).toHaveCount(0);
  await fitsWidth(page);

  await page.getByRole("link", { name: "Làm 5 câu" }).click();
  await page.getByRole("button", { name: "Tạo bài kiểm tra" }).click();
  for (let question = 1; question <= 5; question++) {
    await expect(page.getByText(`Câu ${question} trên 5`)).toBeVisible();
    await page.getByRole("radio").first().check();
    if (question < 5) await page.getByRole("button", { name: "Câu tiếp theo" }).click();
  }
  await page.getByRole("button", { name: "Nộp bài" }).click();
  const result = page.getByText(/\d+ điểm, đúng \d trên 5 câu/);
  await expect(result).toBeVisible();
  const score = /\d+/.exec((await result.textContent())!)![0];
  await fitsWidth(page);

  // The dashboard, the progress page and the table agree with the graded result.
  await page.goto("/dashboard/");
  await expect(page.getByText(new RegExp(`^${score}, `))).toBeVisible();
  await expect(page.getByText(`${score} điểm, ngày`)).toBeVisible();
  await page.goto(`/analytics/?workspace=${workspace}`);
  const table = page.getByRole("table");
  await expect(table.getByRole("cell", { name: score, exact: true }).first()).toBeVisible();
  await fitsWidth(page);

  await openSuggestion(page, workspace);
});

async function openSuggestion(page: import("@playwright/test").Page, workspace: string) {
  await page.goto(`/workspace/?id=${workspace}&tab=study`);
  await page.getByRole("link", { name: "Đọc nguồn" }).first().click();
  await expect(page.locator("mark")).toBeVisible();
  await fitsWidth(page);
}

test("a summary cites the document and survives a reload", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);
  await openTab(page, "Học");
  await page.getByRole("main").getByRole("link", { name: /\.txt$/ }).click();
  await page.getByRole("button", { name: "Tạo tóm tắt" }).click();
  await expect(page.getByRole("button", { name: "Nguồn 1", exact: true }).first()).toBeVisible();
  await page.reload();
  await expect(page.getByText(/Bản này đã được lưu/)).toBeVisible();
  await fitsWidth(page);
});
