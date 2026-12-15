export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly requestId: string | null = null,
    readonly retryAfter: number | null = null,
  ) {
    super(code);
    this.name = "ApiError";
  }
}

export type RequestOptions = Omit<RequestInit, "headers"> & {
  json?: unknown;
  headers?: Record<string, string>;
};

/** Fetch JSON and turn every failure into an ApiError with a stable code. */
export async function request<T>(url: string, options: RequestOptions = {}): Promise<T> {
  const { json, headers = {}, ...init } = options;
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: json === undefined ? headers : { ...headers, "Content-Type": "application/json" },
      body: json === undefined ? init.body : JSON.stringify(json),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "network");
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as Record<string, unknown>;
    const retryAfter = Number(response.headers.get("Retry-After"));
    throw new ApiError(
      response.status,
      typeof body.code === "string" ? body.code : "unknown",
      typeof body.request_id === "string" ? body.request_id : null,
      retryAfter > 0 ? retryAfter : null,
    );
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
