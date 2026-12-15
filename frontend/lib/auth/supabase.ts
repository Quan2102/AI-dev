import { type AuthError, createClient } from "@supabase/supabase-js";
import { SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL } from "@/lib/env";
import { ApiError } from "@/lib/http";
import type { AuthClient } from "./client";
import { SESSION_CHANGED } from "./session";

const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
  auth: { storage: window.sessionStorage, flowType: "implicit" },
});

supabase.auth.onAuthStateChange(() => window.dispatchEvent(new Event(SESSION_CHANGED)));

const CODES: Record<string, string> = {
  invalid_credentials: "invalid_credentials",
  email_not_confirmed: "email_not_confirmed",
  user_already_exists: "email_taken",
  weak_password: "weak_password",
  over_email_send_rate_limit: "rate_limited",
  over_request_rate_limit: "rate_limited",
};

function check(error: AuthError | null) {
  if (error) throw new ApiError(error.status ?? 0, CODES[error.code ?? ""] ?? "auth_unavailable");
}

export const supabaseAuth: AuthClient = {
  async signIn(email, password) {
    check((await supabase.auth.signInWithPassword({ email, password })).error);
  },
  async signUp(email, password) {
    const { data, error } = await supabase.auth.signUp({ email, password });
    check(error);
    return data.session ? "signed_in" : "confirm_email";
  },
  async signOut() {
    await supabase.auth.signOut();
  },
  async requestReset(email) {
    const redirectTo = `${window.location.origin}/reset/`;
    check((await supabase.auth.resetPasswordForEmail(email, { redirectTo })).error);
    return { path: null };
  },
  async resetPassword(_token, password) {
    // The emailed link has already opened a recovery session in this tab.
    check((await supabase.auth.updateUser({ password })).error);
    await supabase.auth.signOut();
  },
  async accessToken() {
    return (await supabase.auth.getSession()).data.session?.access_token ?? null;
  },
};
