import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { API, Learner } from "./api";
import { addSample, alert, ask, createWorkspace, openTab, register } from "./helpers";

test("a provider outage keeps the question, and repeating it answers once", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);
  await openTab(page, "Hỏi đáp");

  const keys: (string | undefined)[] = [];
  let outage = true;
  await page.route("**/conversations/*/messages", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    keys.push(route.request().headers()["idempotency-key"]);
    // The answer is stored, but the connection breaks before it arrives.
    if (!outage) return route.continue();
    outage = false;
    await route.fetch();
    return route.abort("connectionreset");
  });

  const question = "Khóa công khai của RSA gồm gì?";
  const input = page.getByLabel("Câu hỏi của bạn");
  await input.fill(question);
  await page.keyboard.press("Enter");
  await expect(alert(page)).toContainText("Không kết nối được");
  await expect(input).toHaveValue(question);

  await ask(page, question);
  await expect(page.getByRole("heading", { name: question })).toHaveCount(1);
  expect(keys).toHaveLength(2);
  expect(keys[1]).toBe(keys[0]);
});

test("an exhausted quota says when to come back", async ({ page }) => {
  await register(page);
  await createWorkspace(page, "Mật mã học");
  await addSample(page);
  await openTab(page, "Bài kiểm tra");
  await page.route("**/workspaces/*/quizzes", (route) =>
    route.request().method() === "POST"
      ? route.fulfill({
          status: 429,
          headers: {
            "Retry-After": "7200",
            "Access-Control-Allow-Origin": new URL(page.url()).origin,
            "Access-Control-Expose-Headers": "Retry-After",
          },
          json: { code: "quota_exceeded", message: "", request_id: "r" },
        })
      : route.continue(),
  );
  await page.getByRole("button", { name: "Tạo bài kiểm tra" }).click();
  await expect(alert(page)).toContainText("hết lượt AI hôm nay");
  await expect(alert(page)).toContainText("khoảng 2 giờ");
});

test("data and waiting work survive a restart of the API", async ({ request }) => {
  const learner = await Learner.create(request);
  const { id: workspace } = await learner.json("POST", "/workspaces", { title: "Khởi động lại" });
  const { document } = await (await learner.upload(workspace)).json();

  execFileSync("docker", ["compose", "restart", "backend"], {
    cwd: path.resolve(import.meta.dirname, "../.."),
    stdio: "ignore",
  });
  await expect
    .poll(() => request.get(`${API}/health/ready`).then((r) => r.status(), () => 0), {
      timeout: 60_000,
    })
    .toBe(200);
  expect((await learner.json("GET", `/workspaces/${workspace}`)).title).toBe("Khởi động lại");
  await learner.waitUntilReady(document.id);
});
