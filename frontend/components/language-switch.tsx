"use client";

import { type Locale, setLocale, useLocale } from "@/lib/preferences";
import { cn } from "@/lib/utils";

const NAMES: Record<Locale, string> = { vi: "Tiếng Việt", en: "English" };

export function LanguageSwitch({ onChange = setLocale }: { onChange?: (locale: Locale) => void }) {
  const locale = useLocale();
  return (
    <div className="flex gap-1">
      {(Object.keys(NAMES) as Locale[]).map((value) => (
        <button
          key={value}
          type="button"
          lang={value}
          aria-pressed={locale === value}
          onClick={() => onChange(value)}
          className={cn(
            "min-h-9 rounded-control px-2 text-[13px] whitespace-nowrap",
            locale === value ? "font-semibold text-ink" : "text-muted hover:text-ink",
          )}
        >
          {NAMES[value]}
        </button>
      ))}
    </div>
  );
}
