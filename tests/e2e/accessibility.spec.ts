import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import { addSample, ask, createWorkspace, fitsWidth, openTab, register } from "./helpers";

const RULES = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"];

async function scan(page: Page, where: string): Promise<string[]> {
  const { violations } = await new AxeBuilder({ page }).withTags(RULES).analyze();
  return violations.flatMap(({ id, nodes }) =>
    nodes.map(({ target, failureSummary }) => `${where}: ${id} ${target} ${failureSummary}`),
  );
}

for (const [theme, width] of [
  ["light", 1440],
  ["dark", 360],
] as const) {
  test(`every screen passes axe in ${theme} at ${width}px`, async ({ page }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width, height: 800 });
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    // The product is dark by default, so the light theme must be chosen to be scanned.
    await page.addInitScript((value) => localStorage.setItem("sf-theme-v2", value), theme);
    const problems: string[] = [];
    const titles = new Map<string, string>();
    const visit = async (path: string, ready: string | RegExp) => {
      await page.goto(path);
      await expect(page.getByText(ready).first()).toBeVisible();
      await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
      await expect(page).toHaveTitle(/.+ \| StudyFlow AI$/);
      titles.set(path, await page.title());
      problems.push(...(await scan(page, path)));
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await fitsWidth(page);
    };

    await visit("/login/", "Chưa có tài khoản?");
    await visit("/register/", "Đã có tài khoản?");
    await visit("/reset/", /Email/);
    await register(page);
    await visit("/dashboard/", /Tạo không gian cho môn học đầu tiên/);
    const workspace = await createWorkspace(page, "Mật mã học");
    await addSample(page);
    const documentLink = page.getByRole("link", { name: /\.txt$/ });
    const document = new URL((await documentLink.getAttribute("href"))!, page.url()).search;
    await openTab(page, "Hỏi đáp");
    await ask(page, "Khóa công khai của RSA gồm gì?");
    await page.getByRole("button", { name: "Nguồn 1" }).click();
    problems.push(...(await scan(page, "open source")));
    await page.keyboard.press("Escape");

    await openTab(page, "Bài kiểm tra");
    await page.getByRole("button", { name: "Tạo bài kiểm tra" }).click();
    await expect(page.getByText("Câu 1 trên 5")).toBeVisible();
    const attempt = new URL(page.url()).searchParams.get("attempt");
    await page.getByRole("radio").first().check();
    await visit(`/quiz/?attempt=${attempt}`, "Câu 2 trên 5");
    await page.getByRole("button", { name: "Câu 5, chưa trả lời" }).click();
    await page.getByRole("button", { name: "Nộp bài" }).click();
    await page.getByRole("alertdialog").waitFor();
    problems.push(...(await scan(page, "submit dialog")));
    await page.getByRole("alertdialog").getByRole("button", { name: "Nộp bài" }).click();
    await page.waitForURL(/\/results\//);

    await visit(`/results/?attempt=${attempt}`, /điểm, đúng/);
    await visit("/dashboard/", "Mức độ nắm vững");
    await visit("/analytics/", "Bảng số liệu");
    await visit("/settings/", "Lượt dùng AI");
    await visit("/workspaces/", "Mật mã học");
    for (const tab of ["", "&tab=documents", "&tab=study"]) {
      await visit(`/workspace/?id=${workspace}${tab}`, "Mật mã học");
    }
    await visit(`/document/${document}`, /Sẵn sàng|modulus/);
    await visit(`/summary/?document=${new URLSearchParams(document).get("id")}`, "Kiểu tóm tắt");

    expect(problems).toEqual([]);
    expect(new Set(["/login/", "/register/", "/dashboard/", "/analytics/", "/settings/"].map(
      (path) => titles.get(path))).size).toBe(5);
  });
}
