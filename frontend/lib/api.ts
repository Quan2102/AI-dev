import { authClient } from "./auth/client";
import { writeSession } from "./auth/session";
import { API_BASE_URL } from "./env";
import { ApiError, request, type RequestOptions } from "./http";

export { ApiError };

/** Call the authenticated API. A rejected token ends the session and the shell asks to sign in. */
export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const auth = await authClient();
  const token = await auth.accessToken();
  try {
    return await request<T>(`${API_BASE_URL}/api/v1${path}`, {
      ...options,
      headers: { ...options.headers, ...(token && { Authorization: `Bearer ${token}` }) },
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      await auth.signOut();
      writeSession(null);
    }
    throw error;
  }
}
