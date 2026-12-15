import { cn } from "@/lib/utils";

/**
 * A position on a ruled 0–100 line with marks at 50 and 80. An unknown score has a dashed
 * line and no position, so it never looks like a zero. The text beside it carries the value.
 */
export function EvidenceScale({ score, className }: { score: number | null; className?: string }) {
  return (
    <div aria-hidden className={cn("relative h-5", className)}>
      <div
        className={cn(
          "absolute inset-x-0 top-[9px] border-t-2 border-control",
          score === null && "border-dashed",
        )}
      />
      {[50, 80].map((mark) => (
        <div
          key={mark}
          className="absolute top-1 h-3 border-l border-control"
          style={{ left: `${mark}%` }}
        />
      ))}
      {score !== null && (
        <div
          className="absolute top-2 left-0 h-1 rounded-full bg-primary"
          style={{ width: `${score}%` }}
        />
      )}
      {score !== null && (
        <div
          className="absolute top-0.5 -ml-2 size-4 rounded-full border-[3px] border-surface bg-primary"
          style={{ left: `${score}%` }}
        />
      )}
    </div>
  );
}
