"use client";

import { Pencil, Trash2 } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { DocumentsTab } from "@/components/documents/documents-tab";
import { UploadPanel } from "@/components/documents/upload-panel";
import { AppShell } from "@/components/shell/app-shell";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { QueryView } from "@/components/ui/states";
import { WorkspaceDialog } from "@/components/workspaces/workspace-dialog";
import { type WorkspaceTab, WorkspaceTabs } from "@/components/workspaces/workspace-tabs";
import { useT } from "@/lib/i18n";
import { useDeleteWorkspace, useDocuments, useWorkspace } from "@/lib/queries";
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

function Overview({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const documents = useDocuments(workspaceId);
  return (
    <QueryView query={documents}>
      {(items) =>
        items.length === 0 ? (
          <div className="max-w-[720px]">
            <p className="mb-4 text-muted">{t("overview.empty")}</p>
            <UploadPanel workspaceId={workspaceId} offerSample />
          </div>
        ) : (
          <p className="text-muted">
            {t("overview.ready", {
              ready: items.filter(({ status }) => status === "ready").length,
              total: items.length,
            })}
          </p>
        )
      }
    </QueryView>
  );
}

function WorkspaceView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "";
  const tab: WorkspaceTab = params.get("tab") === "documents" ? "documents" : "overview";
  const workspace = useWorkspace(id);
  return (
    <QueryView query={workspace}>
      {(data) => (
        <>
          <WorkspaceHeader workspace={data} />
          <WorkspaceTabs workspaceId={id} current={tab} />
          <div className="mt-6">
            {tab === "documents" ? (
              <DocumentsTab workspaceId={id} />
            ) : (
              <Overview workspaceId={id} />
            )}
          </div>
        </>
      )}
    </QueryView>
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
