import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ChatPage from "@/app/chat/page";
import type { Citation, Message } from "@/lib/types";
import { Failure, mockApi, page, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/chat/",
}));

let wide = true;
const workspace = { id: "w1", title: "Mật mã học", created_at: "2026-12-15T00:00:00Z" };
const ready = { id: "d1", workspace_id: "w1", filename: "a.pdf", status: "ready" };
const conversation = { id: "c1", workspace_id: "w1", title: "RSA", created_at: "2026-12-15T00:00:00Z" };
const cite = (number: number, text: string): Citation => ({
  number,
  chunk_id: `k${number}`,
  document_id: "d1",
  filename: "mat-ma.pdf",
  page_start: number + 3,
  page_end: number + 3,
  section: null,
  quote: text,
});
const message = (changes: Partial<Message>): Message => ({
  id: "m",
  role: "user",
  text: "",
  status: "answered",
  created_at: "2026-12-15T00:00:00Z",
  citations: [],
  ...changes,
});
const question = message({ id: "m1", text: "RSA là gì?" });
const answer = message({
  id: "m2",
  role: "assistant",
  text: "RSA là hệ mật mã [1]. Khóa gồm n và e [2].",
  citations: [cite(1, "Đoạn một"), cite(2, "Đoạn hai")],
});
const base = {
  "GET /workspaces/w1": () => workspace,
  "GET /workspaces/w1/documents": () => page([ready]),
  "GET /workspaces/w1/conversations": () => page([conversation]),
  "GET /conversations/c1/messages": () => page([answer, question]),
};

beforeEach(() => {
  vi.clearAllMocks();
  wide = true;
  query = new URLSearchParams({ workspace: "w1" });
  vi.stubGlobal("matchMedia", (media: string) => ({
    matches: media.includes("1024") && wide,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
});

describe("chat", () => {
  it("shows notes beside the answer and highlights the chosen one", async () => {
    mockApi(base);
    renderPage(<ChatPage />);
    const notes = await screen.findByRole("complementary", { name: "Nguồn" });
    expect(within(notes).getAllByRole("listitem")).toHaveLength(2);
    await userEvent.click(screen.getByRole("button", { name: "Nguồn 2" }));
    const current = within(notes).getAllByRole("listitem").find((item) => item.ariaCurrent)!;
    expect(current).toHaveTextContent("mat-ma.pdf, trang 5");
    expect(within(current).getByRole("link", { name: /Xem trong tài liệu/ })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/document\/?\?id=d1&chunk=k2$/),
    );
  });

  it("opens a sheet on a narrow screen", async () => {
    wide = false;
    mockApi(base);
    renderPage(<ChatPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Nguồn 1" }));
    const sheet = await screen.findByRole("dialog");
    expect(sheet).toHaveTextContent("Đoạn một");
  });

  it("starts a conversation with the first question", async () => {
    const sent: string[] = [];
    let messages: Message[] = [];
    mockApi({
      ...base,
      "GET /workspaces/w1/conversations": () => page([]),
      "POST /workspaces/w1/conversations": () => conversation,
      "GET /conversations/c1/messages": () => page([...messages].reverse()),
      "POST /conversations/c1/messages": (init) => {
        sent.push((JSON.parse(init.body as string) as { text: string }).text);
        messages = [question, answer];
        return { question, answer };
      },
    });
    renderPage(<ChatPage />);
    const box = await screen.findByLabelText("Câu hỏi của bạn");
    await userEvent.type(box, "RSA là gì?{Enter}");
    expect(await screen.findByText(/RSA là hệ mật mã/)).toBeVisible();
    expect(sent).toEqual(["RSA là gì?"]);
    expect(router.replace).toHaveBeenCalledWith("/chat/?workspace=w1&conversation=c1");
    expect(box).toHaveValue("");
  });

  it("keeps the question after a failure and sends it again", async () => {
    let healthy = false;
    let messages: Message[] = [];
    mockApi({
      ...base,
      "GET /conversations/c1/messages": () => page([...messages].reverse()),
      "POST /conversations/c1/messages": () => {
        if (!healthy) return new Failure(503, "ai_unavailable");
        messages = [question, answer];
        return { question, answer };
      },
    });
    renderPage(<ChatPage />);
    const box = await screen.findByLabelText("Câu hỏi của bạn");
    await userEvent.type(box, "RSA là gì?{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent("Dịch vụ AI đang tạm ngưng");
    expect(box).toHaveValue("RSA là gì?");
    healthy = true;
    await userEvent.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByText(/RSA là hệ mật mã/)).toBeVisible();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("says clearly when the documents do not answer, and when a source was deleted", async () => {
    mockApi({
      ...base,
      "GET /conversations/c1/messages": () =>
        page([
          message({ id: "m4", role: "assistant", status: "source_deleted" }),
          message({ id: "m3", role: "assistant", status: "abstained" }),
        ]),
    });
    renderPage(<ChatPage />);
    expect(await screen.findByText(/không có đủ thông tin để trả lời/)).toBeVisible();
    expect(screen.getByText(/nguồn của nó không còn/)).toBeVisible();
  });

  it("points to the documents tab when nothing is ready", async () => {
    mockApi({ ...base, "GET /workspaces/w1/documents": () => page([]) });
    renderPage(<ChatPage />);
    expect(await screen.findByRole("link", { name: "Tải tài liệu lên" })).toBeVisible();
    expect(screen.queryByLabelText("Câu hỏi của bạn")).toBeNull();
  });

  it("switches conversations", async () => {
    mockApi({
      ...base,
      "GET /workspaces/w1/conversations": () =>
        page([conversation, { ...conversation, id: "c0", title: "AES" }]),
    });
    renderPage(<ChatPage />);
    await userEvent.selectOptions(await screen.findByLabelText("Cuộc trò chuyện"), "AES");
    await waitFor(() =>
      expect(router.replace).toHaveBeenCalledWith("/chat/?workspace=w1&conversation=c0"),
    );
  });
});
