"use client";

import { Sparkles } from "lucide-react";
import { useT } from "@/lib/i18n";
import { useMe } from "@/lib/queries";
import { cn } from "@/lib/utils";

/** Which AI answers here and whether it can be used now. `failed` is the last request. */
export function AiStatus({ failed }: { failed: boolean }) {
  const t = useT();
  const profile = useMe().data;
  if (!profile) return null;
  const { remaining, limit } = profile.quota;
  const state = failed ? "ai.down" : remaining > 0 ? "ai.connected" : "ai.out";
  return (
    <div className="edge-answer flex flex-wrap items-center gap-x-3 gap-y-1 rounded-control px-4 py-2.5">
      <Sparkles className="size-5 text-primary" aria-hidden />
      <span className="font-medium">{t(profile.demo ? "ai.mock" : "ai.gemini")}</span>
      <span
        className={cn(
          "flex items-center gap-2 text-[13px]",
          state === "ai.connected" ? "text-ok" : "text-warn",
        )}
      >
        <span aria-hidden className="size-1.5 rounded-full bg-current" />
        {t(state)}
      </span>
      <span className="ml-auto text-[13px] text-muted">{t("ai.left", { remaining, limit })}</span>
    </div>
  );
}
