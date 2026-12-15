import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SettingsPage from "@/app/settings/page";
import { readSession } from "@/lib/auth/session";
import { Failure, mockApi, PROFILE, renderPage } from "./helpers";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/settings/",
}));

function server(changes: Parameters<typeof mockApi>[0] = {}) {
  let profile: Record<string, unknown> = { ...PROFILE };
  const patches: unknown[] = [];
  mockApi({
    "GET /me": () => profile,
    "PATCH /me": (init) => {
      const body = JSON.parse(init.body as string) as Record<string, unknown>;
      patches.push(body);
      const { consent, ...rest } = body;
      profile = {
        ...profile,
        ...rest,
        ...(consent !== undefined && { consent_at: consent ? "2026-12-15T00:00:00Z" : null }),
      };
      return profile;
    },
    ...changes,
  });
  return patches;
}

beforeEach(() => localStorage.clear());

describe("settings", () => {
  it("changes the theme and language at once and stores them in the profile", async () => {
    const patches = server();
    renderPage(<SettingsPage />);
    await userEvent.click(await screen.findByRole("radio", { name: "Tối" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    const main = screen.getByRole("main");
    await userEvent.click(within(main).getByRole("radio", { name: "English" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Settings" })).toBeVisible();
    await waitFor(() => expect(patches).toEqual([{ theme: "dark" }, { locale: "en" }]));
  });

  it("withdraws and gives consent, and says what that means", async () => {
    const patches = server();
    renderPage(<SettingsPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Rút lại đồng ý" }));
    const accept = await screen.findByRole("button", { name: "Đồng ý và tiếp tục" });
    await userEvent.click(accept);
    expect(await screen.findByRole("button", { name: "Rút lại đồng ý" })).toBeVisible();
    expect(patches).toEqual([{ consent: false }, { consent: true }]);
  });

  it("downloads the export as a file", async () => {
    server({ "GET /me/export": () => ({ format: "studyflow-export-1" }) });
    const createObjectURL = vi.fn((_blob: Blob) => "blob:export");
    Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPage(<SettingsPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Tải dữ liệu của tôi" }));
    await waitFor(() => expect(click).toHaveBeenCalledOnce());
    expect(await createObjectURL.mock.calls[0]![0].text()).toContain("studyflow-export-1");
  });

  it("deletes the account only after the email is typed, then signs out", async () => {
    const remove = vi.fn(() => undefined);
    server({ "DELETE /me": remove });
    renderPage(<SettingsPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Xóa tài khoản" }));
    const dialog = await screen.findByRole("dialog");
    const confirm = within(dialog).getByRole("button", { name: "Xóa vĩnh viễn" });
    expect(confirm).toBeDisabled();
    await userEvent.type(within(dialog).getByLabelText(/Nhập an@example.com/), "an@example.com");
    await userEvent.click(confirm);
    await waitFor(() => expect(remove).toHaveBeenCalledOnce());
    await waitFor(() => expect(readSession()).toBeNull());
  });

  it("stays signed in when deletion fails, so it can be repeated", async () => {
    server({ "DELETE /me": () => new Failure(503, "storage_unavailable") });
    renderPage(<SettingsPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Xóa tài khoản" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.type(within(dialog).getByLabelText(/Nhập an@example.com/), "an@example.com");
    await userEvent.click(within(dialog).getByRole("button", { name: "Xóa vĩnh viễn" }));
    expect(await within(dialog).findByRole("alert")).toBeVisible();
    expect(readSession()).not.toBeNull();
  });
});
