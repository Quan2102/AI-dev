import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { vi } from "vitest";
import { writeSession } from "@/lib/auth/session";

export type Handler = (init: RequestInit, url: URL) => unknown;

export class Failure {
  constructor(
    readonly status: number,
    readonly code: string,
  ) {}
}

export const PROFILE = {
  user_id: "u1",
  email: "an@example.com",
  locale: "vi",
  theme: "system",
  consent_at: "2026-12-15T00:00:00Z",
  demo: true,
  quota: { limit: 20, used: 1, remaining: 19, resets_at: "2026-12-16T00:00:00Z" },
};

/** Signs in and answers API calls from a table such as {"GET /workspaces": () => ...}. */
export function mockApi(routes: Record<string, Handler>) {
  writeSession({
    access_token: "token",
    expires_at: new Date(Date.now() + 3_600_000).toISOString(),
  });
  const table: Record<string, Handler> = { "GET /me": () => PROFILE, ...routes };
  const fetch = vi.fn(async (input: string, init: RequestInit = {}) => {
    const url = new URL(input);
    const key = `${init.method ?? "GET"} ${url.pathname.replace("/api/v1", "")}`;
    const handler = table[key];
    if (!handler) throw new Error(`Unexpected request: ${key}`);
    const result = await handler(init, url);
    if (result instanceof Failure) {
      return Response.json({ code: result.code, request_id: "req-1" }, { status: result.status });
    }
    return result === undefined ? new Response(null, { status: 204 }) : Response.json(result);
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

export function renderPage(node: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{node}</QueryClientProvider>);
}

export const page = (items: unknown[]) => ({ items, next_cursor: null });
