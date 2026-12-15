"use client";

import { IS_DEMO } from "@/lib/env";
import { useT } from "@/lib/i18n";

export function DemoBar() {
  const t = useT();
  if (!IS_DEMO) return null;
  return (
    <p role="note" className="border-b bg-soft px-4 py-1.5 text-[13px] leading-5">
      {t("app.demo")}
    </p>
  );
}
