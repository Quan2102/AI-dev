import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AnalyticsPage from "@/app/analytics/page";
import DashboardPage from "@/app/dashboard/page";
import { pickNext } from "@/components/learning/pick-next";
import type { Recommendation, TopicMastery } from "@/lib/types";
import { Failure, type Handler, mockApi, page, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/dashboard/",
}));

const at = (day: number) => `2026-12-${String(day).padStart(2, "0")}T03:00:00Z`;
const reading = {
  chunk_id: "k1",
  document_id: "d1",
  filename: "a.pdf",
  page_start: 4,
  page_end: 4,
  section: null,
};
const mastery = (label: string, scores: number[]): TopicMastery => {
  const score = scores.at(-1) ?? null;
  return {
    topic: { id: label, label },
    score,
    band: score === null ? null : score < 50 ? "needs_review" : score < 80 ? "developing" : "strong",
    evidence_count: scores.length * 5,
    low_confidence: scores.length === 0,
    assessed_at: scores.length ? at(scores.length) : null,
    sources: [reading],
    history: scores.map((value, index) => ({
      attempt_id: `a${index + 1}`,
      assessed_at: at(index + 1),
      score: value,
    })),
  };
};
const next = (
  label: string,
  kind: Recommendation["kind"],
  score: number | null,
  day = 1,
): Recommendation => ({
  topic: { id: label, label },
  kind,
  score,
  evidence_count: 6,
  low_confidence: false,
  assessed_at: score === null ? null : at(day),
  reading,
  quiz: { topic_id: label, difficulty: "easy", count: 5 },
});

const workspace = (id: string, title: string) => ({ id, title, created_at: at(1) });
const routes = (changes: Record<string, Handler> = {}): Record<string, Handler> => ({
  "GET /workspaces": () => page([workspace("w1", "Mật mã học")]),
  "GET /workspaces/w1/documents": () =>
    page([
      { id: "d1", workspace_id: "w1", filename: "a.pdf", status: "ready", created_at: at(2), size: 1 },
    ]),
  "GET /workspaces/w1/mastery": () => ({ items: [mastery("RSA", [30, 45]), mastery("AES", [])] }),
  "GET /workspaces/w1/recommendations": () => ({ items: [next("RSA", "review", 45)] }),
  "GET /workspaces/w1/quizzes": () =>
    page([
      {
        id: "z1",
        workspace_id: "w1",
        title: "RSA",
        difficulty: "easy",
        question_count: 5,
        topics: [],
        created_at: at(1),
        attempts: [
          { id: "a2", state: "submitted", score: 80, started_at: at(2), submitted_at: at(2) },
          { id: "a1", state: "submitted", score: 30, started_at: at(1), submitted_at: at(1) },
        ],
      },
    ]),
  ...changes,
});

beforeEach(() => {
  vi.clearAllMocks();
  query = new URLSearchParams();
});

describe("choosing the next activity across workspaces", () => {
  it("uses the same order as the server", () => {
    const options = [
      { workspaceId: "w1", recommendation: next("strong", "refresh", 90) },
      { workspaceId: "w2", recommendation: next("weak", "review", 40) },
      { workspaceId: "w3", recommendation: next("weaker", "review", 20) },
    ];
    expect(pickNext(options)?.recommendation.topic.label).toBe("weaker");
    expect(pickNext(options.slice(0, 1))?.workspaceId).toBe("w1");
    expect(pickNext([])).toBeUndefined();
  });

  it("breaks ties by the oldest assessment", () => {
    const options = [
      { workspaceId: "w1", recommendation: next("new", "refresh", 80, 9) },
      { workspaceId: "w2", recommendation: next("old", "refresh", 99, 2) },
    ];
    expect(pickNext(options)?.recommendation.topic.label).toBe("old");
  });
});

describe("dashboard", () => {
  it("puts the next activity first, then real scores, documents and quizzes", async () => {
    mockApi(routes());
    renderPage(<DashboardPage />);
    expect(await screen.findByRole("heading", { name: "Ôn lại RSA" })).toBeVisible();
    const scores = screen.getByRole("region", { name: "Mức độ nắm vững" });
    expect(within(scores).getByText("45, cần ôn lại")).toBeVisible();
    expect(within(scores).getByText("Chưa kiểm tra")).toBeVisible();
    expect(screen.getByRole("link", { name: "a.pdf" })).toBeVisible();
    const history = screen.getByRole("region", { name: "Bài kiểm tra gần đây" });
    const rows = within(history).getAllByRole("link");
    expect(rows.map((row) => row.getAttribute("href")?.split("=")[1])).toEqual(["a2", "a1"]);
  });

  it("invites a new learner to create a workspace and shows no numbers", async () => {
    mockApi(routes({ "GET /workspaces": () => page([]) }));
    renderPage(<DashboardPage />);
    expect(await screen.findByRole("link", { name: "Tạo không gian học" })).toBeVisible();
    expect(screen.queryByText(/điểm/)).toBeNull();
    expect(screen.queryByText("Mức độ nắm vững")).toBeNull();
  });

  it("points to the first upload when a workspace is empty", async () => {
    mockApi(
      routes({
        "GET /workspaces/w1/documents": () => page([]),
        "GET /workspaces/w1/mastery": () => ({ items: [] }),
        "GET /workspaces/w1/recommendations": () => ({ items: [] }),
        "GET /workspaces/w1/quizzes": () => page([]),
      }),
    );
    renderPage(<DashboardPage />);
    expect(await screen.findByRole("link", { name: "Tải tài liệu lên" })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/workspace\/?\?id=w1$/),
    );
  });

  it("reports a failure instead of showing partial scores", async () => {
    mockApi(routes({ "GET /workspaces/w1/mastery": () => new Failure(500, "internal_error") }));
    renderPage(<DashboardPage />);
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(screen.getByRole("button", { name: "Thử lại" })).toBeVisible();
  });
});

describe("analytics", () => {
  it("has a table with every number in the charts", async () => {
    mockApi(routes());
    renderPage(<AnalyticsPage />);
    const table = await screen.findByRole("table", { name: "Bảng số liệu" });
    expect(within(table).getByRole("row", { name: /^RSA 45 Cần ôn lại 10/ })).toBeVisible();
    expect(within(table).getByRole("row", { name: /^AES Chưa kiểm tra/ })).toBeVisible();
  });

  it("shows the history of a topic, readable point by point", async () => {
    mockApi(routes());
    renderPage(<AnalyticsPage />);
    const chart = await screen.findByRole("figure", { name: /RSA qua từng lần kiểm tra/ });
    const points = within(chart).getAllByRole("link");
    expect(points).toHaveLength(2);
    expect(points[1]).toHaveAccessibleName(/Lần 2.*45 điểm/);
    await userEvent.hover(points[0]!);
    expect(within(chart).getByRole("status")).toHaveTextContent("30 điểm");
  });

  it("explains itself before the first quiz", async () => {
    mockApi(routes({ "GET /workspaces/w1/mastery": () => ({ items: [mastery("AES", [])] }) }));
    renderPage(<AnalyticsPage />);
    expect(await screen.findByText(/Chưa có lần kiểm tra nào/)).toBeVisible();
    expect(screen.queryByRole("figure")).toBeNull();
  });
});
