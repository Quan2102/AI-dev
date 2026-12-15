import { CircleAlert, CircleCheck, Info } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

const ICONS = { error: CircleAlert, success: CircleCheck, info: Info };
const COLORS = { error: "text-bad", success: "text-ok", info: "text-primary" };

type Props = { tone: keyof typeof ICONS; children: ReactNode; className?: string };

export function Notice({ tone, children, className }: Props) {
  const Icon = ICONS[tone];
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn("flex gap-3 rounded-control border bg-surface p-3", className)}
    >
      <Icon className={cn("mt-0.5 size-5 shrink-0", COLORS[tone])} aria-hidden />
      <div className="min-w-0 flex-1 break-words">{children}</div>
    </div>
  );
}
