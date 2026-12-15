"use client";

import type { ReactNode } from "react";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export type SourceLocation = {
  page_start: number | null;
  page_end: number | null;
  section: string | null;
};

export function useLocationLabel() {
  const t = useT();
  return ({ page_start, page_end, section }: SourceLocation): string | null => {
    if (page_start !== null) {
      return page_end !== null && page_end !== page_start
        ? t("source.pages", { start: page_start, end: page_end })
        : t("source.page", { page: page_start });
    }
    return section ? t("source.section", { section }) : null;
  };
}

type Props = {
  number: number;
  title: string;
  location: SourceLocation;
  quote: string;
  active: boolean;
  children?: ReactNode;
};

export function MarginNote({ number, title, location, quote, active, children }: Props) {
  const label = useLocationLabel()(location);
  return (
    <li
      className={cn(
        "border-l-[3px] py-0.5 pl-4 text-[13px] leading-5",
        active ? "border-primary" : "border-line",
      )}
      aria-current={active || undefined}
    >
      <p className="font-semibold break-words">
        [{number}] {title}
        {label && `, ${label}`}
      </p>
      <blockquote className="mt-1 whitespace-pre-line break-words text-muted">
        <span className={cn(active && "box-decoration-clone bg-marker py-0.5 text-ink")}>{quote}</span>
      </blockquote>
      {children}
    </li>
  );
}
