"use client";

import { Pencil, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { type ReactNode, useState } from "react";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { QueryView } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useDeleteWorkspace, useWorkspace } from "@/lib/queries";
import type { Workspace } from "@/lib/types";
import { WorkspaceDialog } from "./workspace-dialog";
import { WorkspaceMark } from "./workspace-mark";
import { type WorkspaceTab, WorkspaceTabs } from "./workspace-tabs";

function WorkspaceHeader({ workspace }: { workspace: Workspace }) {
  const t = useT();
  const router = useRouter();
  const [renaming, setRenaming] = useState(false);
  const remove = useDeleteWorkspace(workspace.id);
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="flex min-w-0 items-start gap-4">
        <WorkspaceMark id={workspace.id} className="hidden sm:grid" />
        <PageTitle className="min-w-0 break-words">{workspace.title}</PageTitle>
      </div>
      <div className="flex gap-2">
        <Button variant="outline" onClick={() => setRenaming(true)}>
          <Pencil aria-hidden />
          {t("workspace.rename")}
        </Button>
        <ConfirmDialog
          trigger={
            <Button variant="danger">
              <Trash2 aria-hidden />
              {t("common.delete")}
            </Button>
          }
          title={t("workspace.deleteTitle", { title: workspace.title })}
          description={t("workspace.deleteText")}
          action={t("workspace.delete")}
          onConfirm={async () => {
            await remove.mutateAsync();
            router.replace("/workspaces/");
          }}
        />
      </div>
      <WorkspaceDialog open={renaming} onOpenChange={setRenaming} workspace={workspace} />
    </div>
  );
}

type Props = { workspaceId: string; tab: WorkspaceTab; children: ReactNode };

/** Title and tabs shared by every page of one workspace. */
export function WorkspaceFrame({ workspaceId, tab, children }: Props) {
  const workspace = useWorkspace(workspaceId);
  return (
    <QueryView query={workspace}>
      {(data) => (
        <>
          <WorkspaceHeader workspace={data} />
          <WorkspaceTabs workspaceId={workspaceId} current={tab} />
          <div className="mt-4">{children}</div>
        </>
      )}
    </QueryView>
  );
}
