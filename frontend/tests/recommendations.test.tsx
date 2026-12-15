import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import QuizPage from "@/app/quiz/page";
import { NextStep } from "@/components/learning/next-step";
import type { Recommendation } from "@/lib/types";
import { mockApi, page, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/quiz/",
}));

export const recommendation = (changes: Partial<Recommendation> = {}): Recommendation => ({
  topic: { id: "t1", label: "RSA" },
  kind: "review",
  score: 45,
  evidence_count: 6,
  low_confidence: false,
  assessed_at: "2026-12-15T00:00:00Z",
  reading: {
    chunk_id: "k1",
    document_id: "d1",
    filename: "a.pdf",
    page_start: 4,
    page_end: 6,
    section: null,
  },
  quiz: { topic_id: "t1", difficulty: "easy", count: 5 },
  ...changes,
});

describe("next step", () => {
  it("explains a weak topic with its evidence and links to the source and a quiz", () => {
    mockApi({});
    renderPage(<NextStep workspaceId="w1" recommendation={recommendation()} />);
    expect(screen.getByRole("heading", { name: "Ôn lại RSA" })).toBeVisible();
    expect(screen.getByText(/45 điểm sau 6 câu hỏi khác nhau/)).toBeVisible();
    expect(screen.queryByText(/chưa chắc chắn/)).toBeNull();
    expect(screen.getByRole("link", { name: /Đọc nguồn.*a\.pdf, trang 4–6/ })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/document\/?\?id=d1&chunk=k1$/),
    );
    expect(screen.getByRole("link", { name: /Làm 5 câu/ })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/quiz\/?\?workspace=w1&topic=t1&difficulty=easy$/),
    );
  });

  it("does not present an unknown topic as a zero", () => {
    mockApi({});
    renderPage(
      <NextStep
        workspaceId="w1"
        recommendation={recommendation({ kind: "diagnose", score: null, evidence_count: 0, low_confidence: true })}
      />,
    );
    expect(screen.getByRole("heading", { name: "Kiểm tra thử RSA" })).toBeVisible();
    expect(screen.getByText(/chưa được kiểm tra/)).toBeVisible();
    expect(screen.queryByText(/điểm sau/)).toBeNull();
  });

  it("warns when little evidence supports the score", () => {
    mockApi({});
    renderPage(
      <NextStep
        workspaceId="w1"
        recommendation={recommendation({ evidence_count: 2, low_confidence: true })}
      />,
    );
    expect(screen.getByText(/chưa chắc chắn/)).toBeVisible();
  });
});

describe("targeted quiz", () => {
  it("starts from the suggested topic and difficulty", async () => {
    query = new URLSearchParams({ workspace: "w1", topic: "t1", difficulty: "easy" });
    let body: unknown;
    mockApi({
      "GET /workspaces/w1": () => ({ id: "w1", title: "Mật mã học", created_at: "" }),
      "GET /workspaces/w1/documents": () => page([{ id: "d1", status: "ready" }]),
      "GET /workspaces/w1/quizzes": () => page([]),
      "GET /workspaces/w1/mastery": () => ({
        items: [
          { topic: { id: "t2", label: "AES" }, score: null },
          { topic: { id: "t1", label: "RSA" }, score: 45 },
        ],
      }),
      "POST /workspaces/w1/quizzes": (init) => {
        body = JSON.parse(init.body as string);
        return { id: "z1" };
      },
      "POST /quizzes/z1/attempts": () => ({ id: "a1" }),
    });
    renderPage(<QuizPage />);
    const select = await screen.findByLabelText("Chủ đề");
    await waitFor(() => expect(select).toHaveDisplayValue("RSA"));
    expect(screen.getByRole("radio", { name: "Dễ" })).toBeChecked();
    await userEvent.click(screen.getByRole("button", { name: "Tạo bài kiểm tra" }));
    await waitFor(() => expect(router.push).toHaveBeenCalled());
    expect(body).toEqual({
      topic_id: "t1",
      difficulty: "easy",
      count: 5,
      types: ["mcq", "true_false"],
    });
  });
});
