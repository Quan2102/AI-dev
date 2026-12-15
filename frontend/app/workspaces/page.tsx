"use client";

import { ChevronRight, Plus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/field";
import { EmptyState, QueryView } from "@/components/ui/states";
import { WorkspaceDialog } from "@/components/workspaces/workspace-dialog";
import { WorkspaceMark } from "@/components/workspaces/workspace-mark";
import { useDate, useT } from "@/lib/i18n";
import { useWorkspaces } from "@/lib/queries";
import { fold } from "@/lib/text";

const MAX_WORKSPACES = 3;

function Workspaces() {
  const t = useT();
  const router = useRouter();
  const date = useDate();
  const workspaces = useWorkspaces();
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const count = workspaces.data?.length ?? 0;

  const create = (
    <Button onClick={() => setCreating(true)}>
      <Plus aria-hidden />
      {t("workspace.create")}
    </Button>
  );

  return (
    <div className="max-w-[1056px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <PageTitle>{t("nav.workspaces")}</PageTitle>
        {count > 0 && count < MAX_WORKSPACES && create}
      </div>
      {count >= MAX_WORKSPACES && (
        <p className="mt-2 text-muted">{t("workspace.limit", { max: MAX_WORKSPACES })}</p>
      )}
      <div className="mt-6">
        <QueryView query={workspaces}>
          {(items) => {
            if (items.length === 0) {
              return <EmptyState action={create}>{t("workspace.empty")}</EmptyState>;
            }
            const shown = items.filter(({ title }) => fold(title).includes(fold(search.trim())));
            return (
              <>
                {items.length > 1 && (
                  <Input
                    type="search"
                    aria-label={t("workspace.search")}
                    placeholder={t("workspace.search")}
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    className="mb-5 max-w-[400px]"
                  />
                )}
                {shown.length === 0 ? (
                  <p className="py-4 text-muted" role="status">
                    {t("workspace.noMatch", { search })}
                  </p>
                ) : (
                  <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                    {shown.map((workspace) => (
                      <li key={workspace.id}>
                        <Link
                          href={`/workspace/?id=${workspace.id}`}
                          className="group flex h-full items-center gap-4 rounded-panel border bg-surface p-5 transition-[border-color,box-shadow] duration-150 hover:border-primary hover:shadow-lift"
                        >
                          <WorkspaceMark id={workspace.id} />
                          <span className="min-w-0 flex-1">
                            <span className="block text-base font-semibold break-words">
                              {workspace.title}
                            </span>
                            <span className="text-[13px] leading-5 text-muted">
                              {t("workspace.createdOn", {
                                date: date(workspace.created_at),
                              })}
                            </span>
                          </span>
                          <ChevronRight className="size-5 shrink-0 text-muted group-hover:text-primary" aria-hidden />
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </>
            );
          }}
        </QueryView>
      </div>
      <WorkspaceDialog
        open={creating}
        onOpenChange={setCreating}
        onSaved={(workspace) => router.push(`/workspace/?id=${workspace.id}`)}
      />
    </div>
  );
}

export default function WorkspacesPage() {
  return (
    <AppShell>
      <Workspaces />
    </AppShell>
  );
}
