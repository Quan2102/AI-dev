import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import WorkspacePage from "@/app/workspace/page";
import WorkspacesPage from "@/app/workspaces/page";
import { writeSession } from "@/lib/auth/session";
import { Failure, mockApi, page, renderPage } from "./helpers";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/workspaces/",
}));

const crypto = { id: "w1", title: "Mật mã học", created_at: "2026-12-15T00:00:00Z" };
const network = { id: "w2", title: "Mạng máy tính", created_at: "2026-12-14T00:00:00Z" };

beforeEach(() => {
  vi.clearAllMocks();
  query = new URLSearchParams();
});

describe("workspace list", () => {
  it("sends a signed-out visitor to sign in and back", async () => {
    writeSession(null);
    renderPage(<WorkspacesPage />);
    await waitFor(() =>
      expect(router.replace).toHaveBeenCalledWith("/login/?next=%2Fworkspaces%2F"),
    );
  });

  it("invites a new learner to create a workspace, then opens it", async () => {
    const fetch = mockApi({
      "GET /workspaces": () => page([]),
      "POST /workspaces": () => crypto,
    });
    renderPage(<WorkspacesPage />);
    expect(await screen.findByText(/Chưa có không gian học nào/)).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Tạo không gian học" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.type(within(dialog).getByLabelText("Tên"), "Mật mã học{Enter}");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/workspace/?id=w1"));
    const post = fetch.mock.calls.find(([, init]) => init?.method === "POST")!;
    expect(JSON.parse(post[1]!.body as string)).toEqual({ title: "Mật mã học" });
  });

  it("searches without diacritics", async () => {
    mockApi({ "GET /workspaces": () => page([crypto, network]) });
    renderPage(<WorkspacesPage />);
    await userEvent.type(await screen.findByLabelText("Tìm theo tên"), "mat ma");
    expect(screen.getByRole("link", { name: /Mật mã học/ })).toBeVisible();
    expect(screen.queryByRole("link", { name: /Mạng máy tính/ })).toBeNull();
  });

  it("shows a failure with a retry that works", async () => {
    let healthy = false;
    mockApi({
      "GET /workspaces": () => (healthy ? page([crypto]) : new Failure(500, "internal_error")),
    });
    renderPage(<WorkspacesPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("req-1");
    healthy = true;
    await userEvent.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByRole("link", { name: /Mật mã học/ })).toBeVisible();
  });
});

describe("one workspace", () => {
  it("is renamed in place", async () => {
    query = new URLSearchParams({ id: "w1" });
    let title = crypto.title;
    mockApi({
      "GET /workspaces/w1/documents": () => page([]),
      "GET /workspaces/w1": () => ({ ...crypto, title }),
      "PATCH /workspaces/w1": (init) => {
        title = (JSON.parse(init.body as string) as { title: string }).title;
        return { ...crypto, title };
      },
    });
    renderPage(<WorkspacePage />);
    await userEvent.click(await screen.findByRole("button", { name: "Đổi tên" }));
    const input = within(await screen.findByRole("dialog")).getByLabelText("Tên");
    await userEvent.clear(input);
    await userEvent.type(input, "An toàn thông tin{Enter}");
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("An toàn thông tin");
  });

  it("asks before deleting and then returns to the list", async () => {
    query = new URLSearchParams({ id: "w1" });
    const fetch = mockApi({
      "GET /workspaces/w1/documents": () => page([]),
      "GET /workspaces/w1": () => crypto,
      "DELETE /workspaces/w1": () => undefined,
    });
    renderPage(<WorkspacePage />);
    await userEvent.click(await screen.findByRole("button", { name: "Xóa" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(fetch.mock.calls.some(([, init]) => init?.method === "DELETE")).toBe(false);
    await userEvent.click(within(dialog).getByRole("button", { name: "Xóa không gian học" }));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/workspaces/"));
  });

  it("explains a missing or foreign workspace", async () => {
    query = new URLSearchParams({ id: "nope" });
    mockApi({ "GET /workspaces/nope": () => new Failure(404, "not_found") });
    renderPage(<WorkspacePage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Không tìm thấy");
  });
});
