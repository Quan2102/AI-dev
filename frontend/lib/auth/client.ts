import { API_BASE_URL, IS_DEMO } from "@/lib/env";
import { request } from "@/lib/http";
import { readSession, type Session, writeSession } from "./session";

export interface AuthClient {
  signIn(email: string, password: string): Promise<void>;
  /** Supabase may require email confirmation before the first sign-in. */
  signUp(email: string, password: string): Promise<"signed_in" | "confirm_email">;
  signOut(): Promise<void>;
  /** Demo mode sends no email and returns the reset path directly. */
  requestReset(email: string): Promise<{ path: string | null }>;
  resetPassword(token: string | null, password: string): Promise<void>;
  accessToken(): Promise<string | null>;
}

const post = <T>(path: string, body: unknown) =>
  request<T>(`${API_BASE_URL}/demo/auth${path}`, { method: "POST", json: body });

export const demoAuth: AuthClient = {
  async signIn(email, password) {
    writeSession(await post<Session>("/sign-in", { email, password }));
  },
  async signUp(email, password) {
    writeSession(await post<Session>("/sign-up", { email, password }));
    return "signed_in";
  },
  async signOut() {
    writeSession(null);
  },
  async requestReset(email) {
    const { reset_token } = await post<{ reset_token: string | null }>("/request-reset", { email });
    return { path: reset_token && `/reset/?token=${encodeURIComponent(reset_token)}` };
  },
  async resetPassword(token, password) {
    await post("/reset", { token: token ?? "", password });
    writeSession(null);
  },
  async accessToken() {
    return readSession()?.access_token ?? null;
  },
};

/** The Supabase library is loaded only by builds that use it. */
export const authClient = async (): Promise<AuthClient> =>
  IS_DEMO ? demoAuth : (await import("./supabase")).supabaseAuth;
