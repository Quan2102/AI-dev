import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import QuizPage from "@/app/quiz/page";
import ResultsPage from "@/app/results/page";
import type { Attempt, Question, Quiz } from "@/lib/types";
import { Failure, type Handler, mockApi, page, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/quiz/",
}));

const topic = { id: "t1", label: "RSA" };
const question = (n: number, changes: Partial<Question> = {}): Question => ({
  id: `q${n}`,
  type: "mcq",
  topic,
  prompt: `Câu hỏi ${n}?`,
  options: ["a", "b", "c", "d"].map((id) => ({ id, text: `Lựa chọn ${id}` })),
  response: null,
  correct_answer: null,
  correct: null,
  explanation: null,
  citations: null,
  ...changes,
});
const attempt = (changes: Partial<Attempt> = {}): Attempt => ({
  id: "a1",
  quiz_id: "z1",
  workspace_id: "w1",
  title: "RSA",
  difficulty: "medium",
  state: "in_progress",
  started_at: "2026-12-15T00:00:00Z",
  submitted_at: null,
  score: null,
  questions: [question(1), question(2)],
  ...changes,
});
const quiz = (changes: Partial<Quiz> = {}): Quiz => ({
  id: "z1",
  workspace_id: "w1",
  title: "RSA",
  difficulty: "medium",
  question_count: 5,
  topics: [topic],
  created_at: "2026-12-15T00:00:00Z",
  attempts: [],
  ...changes,
});
const workspaceRoutes: Record<string, Handler> = {
  "GET /workspaces/w1": () => ({ id: "w1", title: "Mật mã học", created_at: "" }),
  "GET /workspaces/w1/mastery": () => ({ items: [] }),
  "GET /workspaces/w1/documents": () => page([{ id: "d1", status: "ready", filename: "a.pdf" }]),
};

beforeEach(() => {
  vi.clearAllMocks();
  query = new URLSearchParams({ workspace: "w1" });
});

describe("quiz list", () => {
  it("creates a quiz with the chosen options and opens it", async () => {
    let body: unknown;
    mockApi({
      ...workspaceRoutes,
      "GET /workspaces/w1/quizzes": () => page([]),
      "POST /workspaces/w1/quizzes": (init) => {
        body = JSON.parse(init.body as string);
        return quiz();
      },
      "POST /quizzes/z1/attempts": () => attempt(),
    });
    renderPage(<QuizPage />);
    await userEvent.click(await screen.findByRole("radio", { name: "Khó" }));
    await userEvent.selectOptions(screen.getByLabelText("Số câu"), "7");
    await userEvent.click(screen.getByRole("checkbox", { name: "Đúng hay sai" }));
    await userEvent.click(screen.getByRole("button", { name: "Tạo bài kiểm tra" }));
    await waitFor(() =>
      expect(router.push).toHaveBeenCalledWith("/quiz/?workspace=w1&attempt=a1"),
    );
    expect(body).toEqual({ difficulty: "hard", count: 7, types: ["mcq"] });
  });

  it("needs at least one question type", async () => {
    mockApi({ ...workspaceRoutes, "GET /workspaces/w1/quizzes": () => page([]) });
    renderPage(<QuizPage />);
    await userEvent.click(await screen.findByRole("checkbox", { name: "Đúng hay sai" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Nhiều lựa chọn" }));
    expect(screen.getByText("Chọn ít nhất một loại câu hỏi.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Tạo bài kiểm tra" })).toBeDisabled();
  });

  it("explains a document that is too short", async () => {
    mockApi({
      ...workspaceRoutes,
      "GET /workspaces/w1/quizzes": () => page([]),
      "POST /workspaces/w1/quizzes": () => new Failure(409, "not_enough_content"),
    });
    renderPage(<QuizPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Tạo bài kiểm tra" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("quá ngắn");
  });

  it("offers to continue an open attempt and shows past scores", async () => {
    mockApi({
      ...workspaceRoutes,
      "GET /workspaces/w1/quizzes": () =>
        page([
          quiz({ attempts: [{ ...attempt(), id: "a1" }] }),
          quiz({
            id: "z2",
            title: "",
            attempts: [{ ...attempt(), id: "a2", state: "submitted", score: 80 }],
          }),
        ]),
    });
    renderPage(<QuizPage />);
    expect(await screen.findByRole("button", { name: /Làm tiếp/ })).toBeVisible();
    expect(screen.getByText("Nhiều chủ đề")).toBeVisible();
    expect(screen.getByRole("link", { name: /80 điểm/ })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/results\/?\?attempt=a2$/),
    );
  });
});

describe("quiz session", () => {
  beforeEach(() => {
    query = new URLSearchParams({ workspace: "w1", attempt: "a1" });
  });

  it("resumes at the first unanswered question and saves each answer", async () => {
    const saved: unknown[] = [];
    mockApi({
      "GET /attempts/a1": () =>
        attempt({ questions: [question(1, { response: "b" }), question(2)] }),
      "PATCH /attempts/a1": (init) => {
        saved.push(JSON.parse(init.body as string));
        return attempt({ questions: [question(1, { response: "b" }), question(2, { response: "c" })] });
      },
    });
    renderPage(<QuizPage />);
    expect(await screen.findByRole("group", { name: "Câu hỏi 2?" })).toBeVisible();
    expect(screen.getByText("Câu 2 trên 2")).toBeVisible();
    await userEvent.click(screen.getByRole("radio", { name: "Lựa chọn c" }));
    expect(await screen.findByText("Đã lưu câu trả lời")).toBeVisible();
    expect(saved).toEqual([{ answers: { q2: "c" } }]);
    await userEvent.click(screen.getByRole("button", { name: "Câu trước" }));
    expect(screen.getByRole("radio", { name: "Lựa chọn b" })).toBeChecked();
  });

  it("keeps an answer that could not be saved and sends it again on submission", async () => {
    let offline = true;
    const saved: unknown[] = [];
    mockApi({
      "GET /attempts/a1": () => attempt({ questions: [question(1)] }),
      "PATCH /attempts/a1": (init) => {
        if (offline) return new Failure(503, "storage_unavailable");
        saved.push(JSON.parse(init.body as string));
        return attempt({ questions: [question(1, { response: "a" })] });
      },
      "POST /attempts/a1/submit": () => attempt({ state: "submitted", score: 100 }),
    });
    renderPage(<QuizPage />);
    await userEvent.click(await screen.findByRole("radio", { name: "Lựa chọn a" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Chưa lưu được câu trả lời");
    expect(screen.getByRole("radio", { name: "Lựa chọn a" })).toBeChecked();
    offline = false;
    await userEvent.click(screen.getByRole("button", { name: "Nộp bài" }));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/results/?attempt=a1"));
    expect(saved).toEqual([{ answers: { q1: "a" } }]);
  });

  it("asks before submitting with unanswered questions", async () => {
    const submit = vi.fn(() => attempt({ state: "submitted", score: 0 }));
    mockApi({
      "GET /attempts/a1": () => attempt(),
      "PATCH /attempts/a1": () => attempt(),
      "POST /attempts/a1/submit": submit,
    });
    renderPage(<QuizPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Câu tiếp theo" }));
    await userEvent.click(screen.getByRole("button", { name: "Nộp bài" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("Còn 2 câu chưa trả lời");
    expect(submit).not.toHaveBeenCalled();
    await userEvent.click(within(dialog).getByRole("button", { name: "Nộp bài" }));
    await waitFor(() => expect(submit).toHaveBeenCalledOnce());
  });

  it("opens the results of an attempt that is already submitted", async () => {
    mockApi({ "GET /attempts/a1": () => attempt({ state: "submitted", score: 50 }) });
    renderPage(<QuizPage />);
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/results/?attempt=a1"));
  });
});

describe("results", () => {
  it("shows the score, topics, and a sourced review", async () => {
    query = new URLSearchParams({ attempt: "a1" });
    const citation = {
      number: 1,
      chunk_id: "k1",
      document_id: "d1",
      filename: "a.pdf",
      page_start: 4,
      page_end: 4,
      section: null,
      quote: "Trích",
    };
    const reviewed = { correct_answer: "a", explanation: "Vì tài liệu nói vậy.", citations: [citation] };
    mockApi({
      "GET /workspaces/w1/recommendations": () => ({ items: [] }),
      "GET /attempts/a1": () =>
        attempt({
          state: "submitted",
          score: 50,
          questions: [
            question(1, { ...reviewed, response: "a", correct: true }),
            question(2, { ...reviewed, response: "b", correct: false }),
          ],
        }),
    });
    renderPage(<ResultsPage />);
    expect(await screen.findByText("50 điểm, đúng 1 trên 2 câu")).toBeVisible();
    expect(screen.getByRole("row", { name: /RSA 1 trên 2/ })).toBeVisible();
    const review = screen.getByRole("article", { name: /Câu hỏi 2\?/ });
    expect(review).toHaveTextContent("Lựa chọn aĐáp án đúng");
    expect(review).toHaveTextContent("Lựa chọn bBạn chọn");
    expect(review).toHaveTextContent("Vì tài liệu nói vậy.");
    expect(within(review).getByRole("link", { name: /Xem trong tài liệu/ })).toBeVisible();
  });
});
