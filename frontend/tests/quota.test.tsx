import { renderHook, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import SettingsPage from "@/app/settings/page";
import { FailureReason } from "@/components/documents/document-status";
import { errorText } from "@/lib/errors";
import { ApiError } from "@/lib/http";
import { useAsk } from "@/lib/queries";
import { Failure, mockApi, PROFILE, renderPage } from "./helpers";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/settings/",
}));

describe("daily quota", () => {
  it("shows what is left and when it resets", async () => {
    mockApi({
      "GET /me": () => ({
        ...PROFILE,
        quota: { limit: 20, used: 17, remaining: 3, resets_at: "2026-12-16T00:00:00Z" },
      }),
    });
    renderPage(<SettingsPage />);
    expect(await screen.findByText(/Còn 3 trên 20 lượt/)).toBeVisible();
    expect(screen.getByText(/Làm mới lúc .*16\/12/)).toBeVisible();
  });

  it("says how long to wait when the quota is used up", () => {
    const t = (key: string, values?: Record<string, unknown>) =>
      values ? `${key} ${Object.values(values).join()}` : key;
    const error = new ApiError(429, "quota_exceeded", null, 7200);
    expect(errorText(t as never, error)).toBe("error.quota_exceeded error.waitHours 2");
  });

  it("explains why a document is waiting", () => {
    renderPage(<FailureReason code="quota_exceeded" />);
    expect(screen.getByText(/hết lượt AI hôm nay/)).toBeVisible();
  });
});

describe("repeating a failed question", () => {
  it("uses the same key and conversation until it succeeds", async () => {
    let fail = true;
    const keys: unknown[] = [];
    const create = vi.fn(() => ({ id: "c1" }));
    mockApi({
      "POST /workspaces/w1/conversations": create,
      "POST /conversations/c1/messages": (init) => {
        keys.push((init.headers as Record<string, string>)["Idempotency-Key"]);
        return fail ? new Failure(503, "ai_unavailable") : {};
      },
    });
    const client = new QueryClient();
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
    const { result } = renderHook(() => useAsk("w1"), { wrapper });
    const ask = (text: string) => result.current.mutateAsync({ conversationId: null, text });
    await expect(ask("RSA?")).rejects.toThrow();
    fail = false;
    await waitFor(() => ask("RSA?"));
    await ask("RSA?");
    expect(keys[0]).toBeTruthy();
    expect(keys[1]).toBe(keys[0]);
    expect(keys[2]).not.toBe(keys[0]);
    expect(create).toHaveBeenCalledTimes(2);
  });
});
