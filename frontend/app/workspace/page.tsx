"use client";

import { Pencil, Trash2 } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AppShell } from "@/components/shell/app-shell";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { QueryView } from "@/components/ui/states";
import { WorkspaceDialog } from "@/components/workspaces/workspace-dialog";
import { useT } from "@/lib/i18n";
import { useDeleteWorkspace, useWorkspace } from "@/lib/queries";
import type { Workspace } from "@/lib/types";

function WorkspaceHeader({ workspace }: { workspace: Workspace }) {
  const t = useT();
  const router = useRouter();
  const [renaming, setRenaming] = useState(false);
  const remove = useDeleteWorkspace(workspace.id);
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <h1 className="min-w-0 break-words">{workspace.title}</h1>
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

function WorkspaceView() {
  const id = useSearchParams().get("id") ?? "";
  const workspace = useWorkspace(id);
  return (
    <QueryView query={workspace}>{(data) => <WorkspaceHeader workspace={data} />}</QueryView>
  );
}

export default function WorkspacePage() {
  return (
    <AppShell>
      <Suspense>
        <WorkspaceView />
      </Suspense>
    </AppShell>
  );
}
