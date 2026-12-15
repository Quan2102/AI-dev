import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SummaryPage from "@/app/summary/page";
import type { Summary } from "@/lib/types";
import { Failure, mockApi, renderPage } from "./helpers";

let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => query,
  usePathname: () => "/summary/",
}));

const document = { id: "d1", workspace_id: "w1", filename: "mat-ma.pdf", status: "ready", size: 10 };
const summary = (mode: Summary["mode"], point: string): Summary => ({
  id: mode,
  document_id: "d1",
  mode,
  created_at: "2026-12-15T00:00:00Z",
  sections: [{ heading: "Khóa RSA", points: [point] }],
  citations: [
    {
      number: 1,
      chunk_id: "k1",
      document_id: "d1",
      filename: "mat-ma.pdf",
      page_start: 4,
      page_end: 4,
      section: null,
      quote: "Trích",
    },
  ],
});

function server(saved: Summary[], create: (mode: string) => unknown = () => null) {
  let summaries = saved;
  mockApi({
    "GET /workspaces/w1": () => ({ id: "w1", title: "Mật mã học", created_at: "" }),
    "GET /documents/d1": (_init, url) => ({
      ...document,
      summaries: url.searchParams.get("include") === "summaries" ? summaries : null,
    }),
    "POST /documents/d1/summaries": (init) => {
      const { mode } = JSON.parse(init.body as string) as { mode: string };
      const result = create(mode);
      if (!(result instanceof Failure)) summaries = [result as Summary, ...summaries];
      return result;
    },
  });
}

beforeEach(() => {
  query = new URLSearchParams({ document: "d1" });
  vi.stubGlobal("matchMedia", (media: string) => ({
    matches: media.includes("1024"),
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
});

describe("summary", () => {
  it("shows the saved summary of the chosen mode with its sources", async () => {
    server([summary("quick", "Ý nhanh [1]."), summary("detailed", "Ý chi tiết [1].")]);
    renderPage(<SummaryPage />);
    expect(await screen.findByText(/Ý nhanh/)).toBeVisible();
    expect(screen.getByRole("heading", { name: "Khóa RSA" })).toBeVisible();
    const notes = screen.getByRole("complementary", { name: "Nguồn" });
    expect(within(notes).getByText(/mat-ma\.pdf, trang 4/)).toBeVisible();
    await userEvent.click(screen.getByRole("radio", { name: "Chi tiết" }));
    expect(screen.getByText(/Ý chi tiết/)).toBeVisible();
    expect(screen.queryByText(/Ý nhanh/)).toBeNull();
  });

  it("creates the missing mode on request", async () => {
    server([], (mode) => summary(mode as Summary["mode"], "Ôn tập RSA [1]."));
    renderPage(<SummaryPage />);
    await userEvent.click(await screen.findByRole("radio", { name: "Ôn thi" }));
    await userEvent.click(screen.getByRole("button", { name: "Tạo tóm tắt" }));
    expect(await screen.findByText(/Ôn tập RSA/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Tạo lại" })).toBeVisible();
  });

  it("keeps the saved summary when a new one fails", async () => {
    server([summary("quick", "Ý nhanh [1].")], () => new Failure(503, "ai_unavailable"));
    renderPage(<SummaryPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Tạo lại" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Dịch vụ AI đang tạm ngưng");
    expect(screen.getByText(/Ý nhanh/)).toBeVisible();
  });
});
