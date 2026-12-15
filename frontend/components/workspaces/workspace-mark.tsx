import { BookOpen } from "lucide-react";
import { cn } from "@/lib/utils";

const SPINES = [
  "bg-soft text-primary",
  "bg-sky-tint text-sky-ink",
  "bg-teal-tint text-teal-ink",
  "bg-plum-tint text-plum-ink",
];

/** A colour like the spine of a book: fixed for one workspace, with no meaning of its own. */
export function WorkspaceMark({ id, className }: { id: string; className?: string }) {
  let sum = 0;
  for (const character of id) sum += character.charCodeAt(0);
  return (
    <span
      aria-hidden
      className={cn(
        "grid size-11 shrink-0 place-items-center rounded-control",
        SPINES[sum % SPINES.length],
        className,
      )}
    >
      <BookOpen className="size-5" />
    </span>
  );
}
