"use client";

import { CircleAlert, CircleCheck, Clock3, LoaderCircle } from "lucide-react";
import { type MessageKey, useT } from "@/lib/i18n";
import { vi } from "@/lib/i18n/vi";
import { useLocale } from "@/lib/preferences";
import { hasSlides } from "@/lib/text";
import type { StudyDocument } from "@/lib/types";
import { cn } from "@/lib/utils";

const STATUS = {
  queued: { icon: Clock3, color: "text-muted" },
  processing: { icon: LoaderCircle, color: "text-primary" },
  ready: { icon: CircleCheck, color: "text-ok" },
  failed: { icon: CircleAlert, color: "text-bad" },
} as const;

export function DocumentStatus({ status }: Pick<StudyDocument, "status">) {
  const t = useT();
  const { icon: Icon, color } = STATUS[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-[13px] whitespace-nowrap", color)}>
      <Icon className={cn("size-4", status === "processing" && "animate-spin")} aria-hidden />
      {t(`document.${status}`)}
    </span>
  );
}

/** Failures that the same file will hit again. Only a different file helps. */
const PERMANENT = new Set([
  "no_text_layer",
  "empty_text",
  "encrypted_file",
  "malformed_file",
  "too_many_pages",
  "too_much_text",
]);

export const canRetry = (document: StudyDocument) =>
  document.status === "failed" && !PERMANENT.has(document.error_code ?? "");

export function FailureReason({ code }: { code: string | null }) {
  const t = useT();
  const key = `error.${code}`;
  return (
    <p className="text-[13px] leading-5 text-bad">
      {t((key in vi ? key : "error.processing_failed") as MessageKey)}
    </p>
  );
}

export function useFileFacts() {
  const t = useT();
  const locale = useLocale();
  return ({ filename, size, page_count }: StudyDocument) => {
    const kilobytes = size / 1024;
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 });
    const text =
      kilobytes < 1000
        ? `${number.format(Math.max(1, Math.round(kilobytes)))} KB`
        : `${number.format(kilobytes / 1024)} MB`;
    const unit = hasSlides(filename) ? "document.slides" : "document.pages";
    return page_count ? `${text}, ${t(unit, { count: page_count })}` : text;
  };
}
