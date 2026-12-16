"use client";

import type { ReactNode } from "react";
import { useT } from "@/lib/i18n";
import { hasSlides } from "@/lib/text";
import { cn } from "@/lib/utils";

export type SourceLocation = {
  filename?: string;
  page_start: number | null;
  page_end: number | null;
  section: string | null;
};

export function useLocationLabel() {
  const t = useT();
  return ({ filename, page_start, page_end, section }: SourceLocation): string | null => {
    if (page_start !== null) {
      const slides = hasSlides(filename);
      return page_end !== null && page_end !== page_start
        ? t(slides ? "source.slides" : "source.pages", { start: page_start, end: page_end })
        : t(slides ? "source.slide" : "source.page", { page: page_start });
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

/** A drawing of a page. It stands for the source and does not show its content. */
function PageThumbnail() {
  return (
    <svg viewBox="0 0 36 46" aria-hidden className="float-right mt-2 ml-3 w-9">
      <rect width="36" height="46" rx="4" fill="#f8fafc" />
      <path
        d="M7 9h14M7 15h22M7 19h22M7 23h18M7 31h22M7 35h22M7 39h12"
        stroke="#94a3b8"
        strokeWidth="1.5"
      />
      <path d="M7 27h22" stroke="#8b5cf6" strokeWidth="2.5" />
    </svg>
  );
}

export function MarginNote({ number, title, location, quote, active, children }: Props) {
  const label = useLocationLabel()(location);
  return (
    <li
      className={cn(
        "rounded-control border bg-raised p-3.5 text-[13px] leading-5",
        active && "border-primary shadow-lift",
      )}
      aria-current={active || undefined}
    >
      <p className="font-semibold break-words">
        <span className="text-cite">[{number}]</span> {title}
        {label && `, ${label}`}
      </p>
      <PageThumbnail />
      <blockquote className="mt-2 whitespace-pre-line break-words text-muted">
        <span className={cn(active && "text-ink")}>
          {quote}
        </span>
      </blockquote>
      {children}
    </li>
  );
}
