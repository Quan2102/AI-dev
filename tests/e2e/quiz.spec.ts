import { expect, test } from "@playwright/test";
import { addSample, createWorkspace, openTab, register } from "./helpers";

test("a quiz can be interrupted, resumed, submitted once and reviewed", async ({ page }) => {
  // The key must not reach the browser before submission, whatever the screen shows.
  const early: string[] = [];
  let submitted = false;
  page.on("response", async (response) => {
    if (submitted || !/\/(quizzes|attempts)/.test(response.url())) return;
    const body = await response.text().catch(() => "");
    if (/"(correct_answer|correct|explanation)":(?!null)/.test(body)) early.push(response.url());
  });

  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);
  await openTab(page, "Bài kiểm tra");
  await page.getByRole("button", { name: "Tạo bài kiểm tra" }).click();
  await expect(page.getByText("Câu 1 trên 5")).toBeVisible();

  // The keyboard alone can answer: arrow keys move between native radio buttons.
  await page.getByRole("radio").first().focus();
  await page.keyboard.press("Space");
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("radio").nth(1)).toBeChecked();
  await expect(page.getByText("Đã lưu câu trả lời")).toBeVisible();

  await page.reload();
  await expect(page.getByText("Câu 2 trên 5")).toBeVisible();
  await page.getByRole("button", { name: "Câu 1, đã trả lời" }).click();
  await expect(page.getByRole("radio").nth(1)).toBeChecked();

  await page.getByRole("button", { name: "Câu 5, chưa trả lời" }).click();
  await page.getByRole("button", { name: "Nộp bài" }).click();
  await expect(page.getByRole("alertdialog")).toContainText("Còn 4 câu chưa trả lời");
  expect(early).toEqual([]);
  submitted = true;
  await page.getByRole("alertdialog").getByRole("button", { name: "Nộp bài" }).click();

  await expect(page.getByText(/điểm, đúng [01] trên 5 câu/)).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(5);
  await expect(page.getByText("Đáp án đúng").first()).toBeVisible();
  const results = page.url();

  // Going back to the attempt opens the results again instead of the questions.
  const attempt = new URL(results).searchParams.get("attempt");
  await page.goto(`/quiz/?attempt=${attempt}`);
  await expect(page.getByText(/điểm, đúng [01] trên 5 câu/)).toBeVisible();
  await page.getByRole("link", { name: /Xem trong tài liệu/ }).first().click();
  await expect(page.locator("mark")).toBeVisible();
});
