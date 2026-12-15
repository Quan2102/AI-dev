"use client";

import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type Props = {
  text: string;
  /** Citation numbers that have a source. Any other marker is dropped. */
  numbers: number[];
  active?: number | null;
  onSelect: (number: number) => void;
  className?: string;
};

/** Text with [n] markers as buttons. Everything else is a plain text node, never HTML. */
export function CitedText({ text, numbers, active, onSelect, className }: Props) {
  const t = useT();
  return (
    <p className={cn("whitespace-pre-line break-words", className)}>
      {text.split(/(\s*\[\d+\])/g).map((part, index) => {
        const marker = /^(\s*)\[(\d+)\]$/.exec(part);
        if (!marker) return part;
        const number = Number(marker[2]);
        if (!numbers.includes(number)) return null;
        return (
          <span key={index} className="whitespace-nowrap">
            {" "}
            <button
              type="button"
              onClick={() => onSelect(number)}
              aria-label={t("source.number", { number })}
              aria-pressed={active === number}
              className="min-w-6 rounded-md bg-soft px-1 text-[0.875em] font-semibold text-cite hover:outline-1 hover:outline-cite aria-pressed:outline-1 aria-pressed:outline-cite"
            >
              [{number}]
            </button>
          </span>
        );
      })}
    </p>
  );
}
