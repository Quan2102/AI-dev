/**
 * The session lives in sessionStorage: it survives a reload and ends with the tab.
 * docs/SECURITY.md explains the accepted risk and the controls around it.
 */
export type Session = { access_token: string; expires_at: string };

const KEY = "sf-session";
export const SESSION_CHANGED = "sf-session-changed";
export const HOME = "/workspaces/";

export function readSession(): Session | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Session | null;
    if (value && Date.parse(value.expires_at) > Date.now()) return value;
    if (value) sessionStorage.removeItem(KEY);
  } catch {
    // Unreadable storage means signed out.
  }
  return null;
}

export function writeSession(session: Session | null) {
  if (session) sessionStorage.setItem(KEY, JSON.stringify(session));
  else sessionStorage.removeItem(KEY);
  window.dispatchEvent(new Event(SESSION_CHANGED));
}

/** Follow only a path on this site, so a crafted link cannot send the learner elsewhere. */
export function safeNext(next: string | null): string {
  return next && /^\/(?![/\\])/.test(next) ? next : HOME;
}
