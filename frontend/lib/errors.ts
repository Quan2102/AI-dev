import { ApiError } from "./http";
import type { MessageKey, Translate } from "./i18n";
import { vi } from "./i18n/vi";

/** Translate an error by its stable code. The server's English message is never shown. */
export function errorText(t: Translate, error: unknown): string {
  const code = error instanceof ApiError ? error.code : "unknown";
  const key = `error.${code}`;
  const text = t((key in vi ? key : "error.unknown") as MessageKey);
  if (error instanceof ApiError && error.retryAfter && error.status === 429) {
    const minutes = Math.ceil(error.retryAfter / 60);
    const wait =
      minutes < 60
        ? t("error.waitMinutes", { minutes })
        : t("error.waitHours", { hours: Math.ceil(minutes / 60) });
    return `${text} ${wait}`;
  }
  return text;
}
