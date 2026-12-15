"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { DocumentsTab } from "@/components/documents/documents-tab";
import { UploadPanel } from "@/components/documents/upload-panel";
import { AppShell } from "@/components/shell/app-shell";
import { QueryView } from "@/components/ui/states";
import { WorkspaceFrame } from "@/components/workspaces/workspace-frame";
import { useT } from "@/lib/i18n";
import { useDocuments } from "@/lib/queries";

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
  const tab = params.get("tab") === "documents" ? "documents" : "overview";
  return (
    <WorkspaceFrame workspaceId={id} tab={tab}>
      {tab === "documents" ? <DocumentsTab workspaceId={id} /> : <Overview workspaceId={id} />}
    </WorkspaceFrame>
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
