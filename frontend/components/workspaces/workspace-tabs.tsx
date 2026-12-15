"use client";

import Link from "next/link";
import { type MessageKey, useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export type WorkspaceTab = "overview" | "documents" | "chat" | "study" | "quizzes";

const TABS: { id: WorkspaceTab; label: MessageKey; href: (id: string) => string }[] = [
  { id: "overview", label: "tab.overview", href: (id) => `/workspace/?id=${id}` },
  { id: "documents", label: "tab.documents", href: (id) => `/workspace/?id=${id}&tab=documents` },
  { id: "chat", label: "tab.chat", href: (id) => `/chat/?workspace=${id}` },
  { id: "study", label: "tab.study", href: (id) => `/workspace/?id=${id}&tab=study` },
  { id: "quizzes", label: "tab.quizzes", href: (id) => `/quiz/?workspace=${id}` },
];

type Props = { workspaceId: string; current: WorkspaceTab };

export function WorkspaceTabs({ workspaceId, current }: Props) {
  const t = useT();
  return (
    <nav aria-label={t("tab.label")} className="mt-6 overflow-x-auto border-b">
      <ul className="flex gap-6">
        {TABS.map(({ id, label, href }) => (
          <li key={id}>
            <Link
              href={href(workspaceId)}
              aria-current={id === current ? "page" : undefined}
              className={cn(
                "-mb-px block border-b-[3px] py-3 whitespace-nowrap outline-offset-[-2px]",
                id === current
                  ? "border-primary font-semibold text-primary"
                  : "border-transparent text-muted hover:border-control hover:text-ink",
              )}
            >
              {t(label)}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
