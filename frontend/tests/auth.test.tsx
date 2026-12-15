import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import LoginPage from "@/app/login/page";
import RegisterPage from "@/app/register/page";
import ResetPage from "@/app/reset/page";
import { api, ApiError } from "@/lib/api";
import { readSession, safeNext, writeSession } from "@/lib/auth/session";

const router = { push: vi.fn(), replace: vi.fn() };
let query = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  useSearchParams: () => query,
  usePathname: () => "/login/",
}));

function respond(status: number, body: unknown, headers: Record<string, string> = {}) {
  return vi.fn(async (_url: string, _init?: RequestInit) =>
    new Response(status === 204 ? null : JSON.stringify(body), { status, headers }),
  );
}
const session = () => ({
  access_token: "token",
  expires_at: new Date(Date.now() + 3_600_000).toISOString(),
});

beforeEach(() => {
  query = new URLSearchParams();
  vi.clearAllMocks();
});
afterEach(() => vi.unstubAllGlobals());

describe("sign in", () => {
  it("validates before sending anything and focuses the first invalid field", async () => {
    const fetch = respond(200, session());
    vi.stubGlobal("fetch", fetch);
    render(<LoginPage />);
    await userEvent.click(screen.getByRole("button", { name: "Đăng nhập" }));
    const email = screen.getByLabelText("Email");
    expect(email).toHaveAccessibleDescription("Nhập email, ví dụ ten@example.com.");
    expect(email).toHaveFocus();
    expect(fetch).not.toHaveBeenCalled();
  });

  it("stores the session and continues to the requested page", async () => {
    query = new URLSearchParams({ next: "/quiz/?workspace=1" });
    vi.stubGlobal("fetch", respond(200, session()));
    render(<LoginPage />);
    await userEvent.type(screen.getByLabelText("Email"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Mật khẩu"), "long-password{Enter}");
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/quiz/?workspace=1"));
    expect(readSession()?.access_token).toBe("token");
  });

  it("explains wrong credentials", async () => {
    vi.stubGlobal("fetch", respond(401, { code: "invalid_credentials", message: "x" }));
    render(<LoginPage />);
    await userEvent.type(screen.getByLabelText("Email"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Mật khẩu"), "wrong-password{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent("Email hoặc mật khẩu chưa đúng");
    expect(readSession()).toBeNull();
  });
});

describe("register and reset", () => {
  it("requires a password of eight characters", async () => {
    render(<RegisterPage />);
    await userEvent.type(screen.getByLabelText("Email"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Mật khẩu"), "short{Enter}");
    expect(screen.getByLabelText("Mật khẩu")).toBeInvalid();
  });

  it("offers the new-password form when the link carries a token", async () => {
    query = new URLSearchParams({ token: "reset-token" });
    const fetch = respond(204, null);
    vi.stubGlobal("fetch", fetch);
    render(<ResetPage />);
    await userEvent.type(await screen.findByLabelText("Mật khẩu mới"), "another-password{Enter}");
    expect(await screen.findByText("Đã đổi mật khẩu")).toBeVisible();
    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string)).toEqual({
      token: "reset-token",
      password: "another-password",
    });
  });
});

describe("session handling", () => {
  it("only follows same-site paths after sign-in", () => {
    for (const next of ["https://evil.test", "//evil.test", "/\\evil.test", "javascript:alert(1)", null])
      expect(safeNext(next)).toBe("/dashboard/");
    expect(safeNext("/chat/?workspace=1")).toBe("/chat/?workspace=1");
  });

  it("drops an expired session", () => {
    writeSession({ access_token: "old", expires_at: new Date(Date.now() - 1000).toISOString() });
    expect(readSession()).toBeNull();
  });

  it("sends the token, and clears the session on 401", async () => {
    writeSession(session());
    const fetch = respond(401, { code: "unauthenticated", message: "x", request_id: "r1" });
    vi.stubGlobal("fetch", fetch);
    const error = await api("/me").catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 401, code: "unauthenticated", requestId: "r1" });
    expect(new Headers(fetch.mock.calls[0]![1]!.headers).get("Authorization")).toBe("Bearer token");
    expect(readSession()).toBeNull();
  });

  it("turns a network failure into a readable error", async () => {
    writeSession(session());
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("failed")));
    await expect(api("/me")).rejects.toMatchObject({ status: 0, code: "network" });
  });
});
