import { cn } from "@/lib/utils";

/** The bracketed source number of an answer, reduced to a sign. Always beside the name. */
export function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 28 28" aria-hidden className={cn("size-7 shrink-0", className)}>
      <rect width="28" height="28" rx="8" className="fill-primary" />
      <path
        d="M10.5 7.5H7.5v13h3M17.5 7.5h3v13h-3"
        className="stroke-on-primary"
        fill="none"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <rect x="11.5" y="12" width="5" height="4" rx="1" className="fill-marker" />
    </svg>
  );
}
