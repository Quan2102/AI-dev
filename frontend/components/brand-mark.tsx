import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export function BrandMark({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        "bg-brand grid size-9 shrink-0 place-items-center rounded-control text-white shadow-lift",
        className,
      )}
    >
      <Sparkles className="size-5" />
    </span>
  );
}
