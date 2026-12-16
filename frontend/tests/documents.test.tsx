import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import DocumentPage from "@/app/document/page";
import WorkspacePage from "@/app/workspace/page";
import { ApiError } from "@/lib/http";
import type { StudyDocument } from "@/lib/types";
import * as upload from "@/lib/upload";
import { mockApi, page, PROFILE, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/workspace/",
}));

const workspace = { id: "w1", title: "Mật mã học", created_at: "2026-12-15T00:00:00Z" };
const doc = (changes: Partial<StudyDocument> = {}): StudyDocument => ({
  id: "d1",
  workspace_id: "w1",
  filename: "bài giảng.pdf",
  mime: "application/pdf",
  size: 1_258_291,
  status: "ready",
  error_code: null,
  page_count: 24,
  created_at: "2026-12-15T00:00:00Z",
  ...changes,
});

beforeEach(() => {
  vi.restoreAllMocks();
  query = new URLSearchParams({ id: "w1", tab: "documents" });
});

describe("documents tab", () => {
  it("asks for consent before the upload form appears", async () => {
    let consent: string | null = null;
    mockApi({
      "GET /me": () => ({ ...PROFILE, consent_at: consent }),
      "PATCH /me": () => ({ ...PROFILE, consent_at: (consent = "2026-12-15T00:00:00Z") }),
      "GET /workspaces/w1": () => workspace,
      "GET /workspaces/w1/documents": () => page([]),
    });
    renderPage(<WorkspacePage />);
    const accept = await screen.findByRole("button", { name: "Đồng ý và tiếp tục" });
    expect(screen.queryByLabelText("Chọn tệp")).toBeNull();
    await userEvent.click(accept);
    expect(await screen.findByLabelText("Chọn tệp")).toBeInTheDocument();
  });

  it("uploads a chosen file and lists it", async () => {
    const items: StudyDocument[] = [];
    mockApi({
      "GET /workspaces/w1": () => workspace,
      "GET /workspaces/w1/documents": () => page(items),
    });
    vi.spyOn(upload, "uploadDocument").mockImplementation(async () => {
      items.push(doc({ status: "ready" }));
      return { document: items[0]!, job_id: "j1" };
    });
    renderPage(<WorkspacePage />);
    const file = new File(["x"], "bài giảng.pdf");
    await userEvent.upload(await screen.findByLabelText("Chọn tệp"), file);
    const link = await screen.findByRole("link", { name: "bài giảng.pdf" });
    expect(link).toHaveAttribute("href", expect.stringMatching(/^\/document\/?\?id=d1$/));
    expect(screen.getByText("1,2 MB, 24 trang")).toBeVisible();
    expect(screen.getByText("Sẵn sàng")).toBeVisible();
  });

  it("names the file that was rejected", async () => {
    mockApi({
      "GET /workspaces/w1": () => workspace,
      "GET /workspaces/w1/documents": () => page([]),
    });
    vi.spyOn(upload, "uploadDocument").mockRejectedValue(new ApiError(413, "file_too_large"));
    renderPage(<WorkspacePage />);
    await userEvent.upload(await screen.findByLabelText("Chọn tệp"), new File(["x"], "to.pdf"));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("to.pdf");
    expect(alert).toHaveTextContent("5 MB");
  });

  it("explains a failed document and retries it", async () => {
    let current = doc({ status: "failed", error_code: "ai_unavailable" });
    mockApi({
      "GET /workspaces/w1": () => workspace,
      "GET /workspaces/w1/documents": () => page([current]),
      "POST /documents/d1/retry": () => {
        current = doc();
        return { document: current, job_id: "j2" };
      },
    });
    renderPage(<WorkspacePage />);
    expect(await screen.findByText(/Dịch vụ AI đang tạm ngưng/)).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Thử lại bài giảng.pdf" }));
    expect(await screen.findByText("Sẵn sàng")).toBeVisible();
  });

  it("does not offer a retry that cannot succeed", async () => {
    mockApi({
      "GET /workspaces/w1": () => workspace,
      "GET /workspaces/w1/documents": () =>
        page([doc({ status: "failed", error_code: "no_text_layer" })]),
    });
    renderPage(<WorkspacePage />);
    expect(await screen.findByText(/bản quét/)).toBeVisible();
    expect(screen.queryByRole("button", { name: /Thử lại/ })).toBeNull();
  });
});

describe("document page", () => {
  it("opens the original through a fresh signed link and deletes after confirmation", async () => {
    query = new URLSearchParams({ id: "d1" });
    const open = vi.spyOn(window, "open").mockReturnValue(null);
    mockApi({
      "GET /documents/d1": () => doc(),
      "GET /workspaces/w1": () => workspace,
      "GET /documents/d1/source": () => ({ url: "http://files.test/x", expires_at: "x" }),
      "DELETE /documents/d1": () => undefined,
    });
    renderPage(<DocumentPage />);
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("bài giảng.pdf");
    await userEvent.click(screen.getByRole("button", { name: "Mở tệp gốc" }));
    await waitFor(() => expect(open).toHaveBeenCalledWith("http://files.test/x", "_blank", "noopener"));
    await userEvent.click(screen.getByRole("button", { name: "Xóa" }));
    const dialog = await screen.findByRole("alertdialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Xóa tài liệu" }));
    await waitFor(() =>
      expect(router.replace).toHaveBeenCalledWith("/workspace/?id=w1&tab=documents"),
    );
  });
});

describe("document reader", () => {
  const passages = [
    { chunk_id: "c1", page: 1, section: null, text: "RSA là hệ mật mã khóa công khai." },
    { chunk_id: "c2", page: 2, section: null, text: "<b>AES</b> là mã hóa khối." },
  ];

  it("shows the text by page and marks the cited passage", async () => {
    query = new URLSearchParams({ id: "d1", chunk: "c2" });
    const scroll = vi.fn();
    Element.prototype.scrollIntoView = scroll;
    mockApi({
      "GET /documents/d1": (_init, url) => ({
        ...doc(),
        content: url.searchParams.get("include") === "content" ? passages : null,
      }),
      "GET /workspaces/w1": () => workspace,
    });
    renderPage(<DocumentPage />);
    expect(await screen.findByRole("heading", { name: "Trang 1" })).toBeVisible();
    const cited = screen.getByText(/là mã hóa khối/).closest("mark");
    expect(cited).toHaveTextContent("<b>AES</b> là mã hóa khối.");
    expect(scroll).toHaveBeenCalled();
    expect(screen.getByText(/RSA là hệ/).closest("mark")).toBeNull();
  });

  it("counts and labels slides instead of pages in a presentation", async () => {
    query = new URLSearchParams({ id: "d1" });
    mockApi({
      "GET /documents/d1": (_init, url) => ({
        ...doc({ filename: "bai-1.pptx", page_count: 12 }),
        content: url.searchParams.get("include") === "content" ? passages : null,
      }),
      "GET /workspaces/w1": () => workspace,
    });
    renderPage(<DocumentPage />);
    expect(await screen.findByRole("heading", { name: "Slide 1" })).toBeVisible();
    expect(screen.getByText(/12 slide/)).toBeVisible();
    expect(screen.queryByText(/trang/i)).toBeNull();
  });

  it("has no reader until the document is ready", async () => {
    query = new URLSearchParams({ id: "d1" });
    mockApi({
      "GET /documents/d1": () => doc({ status: "failed", error_code: "no_text_layer" }),
      "GET /workspaces/w1": () => workspace,
    });
    renderPage(<DocumentPage />);
    expect(await screen.findByText(/bản quét/)).toBeVisible();
    expect(screen.queryByRole("region", { name: "Nội dung tài liệu" })).toBeNull();
  });
});

describe("local file checks", () => {
  it("rejects the wrong type, empty and oversized files", () => {
    const codeOf = (file: File) => {
      try {
        upload.checkFile(file);
      } catch (error) {
        return (error as ApiError).code;
      }
    };
    expect(codeOf(new File(["x"], "a.exe"))).toBe("unsupported_file");
    expect(codeOf(new File([], "a.txt"))).toBe("empty_file");
    expect(codeOf(new File([new Uint8Array(upload.MAX_UPLOAD_BYTES + 1)], "a.txt"))).toBe(
      "file_too_large",
    );
    expect(codeOf(new File(["x"], "A.PDF"))).toBeUndefined();
    expect(codeOf(new File(["x"], "Bài 1.PPTX"))).toBeUndefined();
    expect(codeOf(new File(["x"], "cu.ppt"))).toBe("unsupported_file");
    expect(upload.ACCEPTED.split(",")).toContain(".pptx");
  });
});
