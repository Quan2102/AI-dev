import { randomUUID } from "node:crypto";
import { expect, type Page } from "@playwright/test";

export const SAMPLE = "mat-ma-hoc-co-ban.txt";

/** Every test uses its own account, so tests never depend on each other. */
export async function register(page: Page): Promise<string> {
  const email = `e2e-${randomUUID()}@example.com`;
  await page.goto("/register/");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Mật khẩu").fill("e2e-only-password");
  await page.getByRole("button", { name: "Tạo tài khoản" }).click();
  await expect(page.getByText(email).first()).toBeAttached();
  return email;
}

export async function createWorkspace(page: Page, title: string): Promise<string> {
  await page.goto("/workspaces/");
  await page.getByRole("button", { name: "Tạo không gian học" }).first().click();
  await page.getByLabel("Tên").fill(title);
  await page.keyboard.press("Enter");
  await page.waitForURL(/\/workspace\/\?id=/);
  return new URL(page.url()).searchParams.get("id")!;
}

/** Accept the data notice and process the sample document. */
export async function addSample(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Đồng ý và tiếp tục" }).click();
  await page.getByRole("button", { name: /tài liệu mẫu/ }).click();
  await openTab(page, "Tài liệu");
  await expect(page.getByText("Sẵn sàng")).toBeVisible({ timeout: 30_000 });
}

export async function openTab(page: Page, name: string): Promise<void> {
  await page.getByRole("main").getByRole("link", { name, exact: true }).click();
}

export async function ask(page: Page, question: string): Promise<void> {
  await page.getByLabel("Câu hỏi của bạn").fill(question);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: question })).toBeVisible();
  await expect(page.getByLabel("Câu hỏi của bạn")).toHaveValue("");
}

/** Next.js keeps an empty alert region of its own for route changes. */
export const alert = (page: Page) =>
  page.locator("[role=alert]:not(#__next-route-announcer__)");

/** Nothing may force a phone to scroll sideways. */
export async function fitsWidth(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow, page.url()).toBeLessThanOrEqual(0);
}
