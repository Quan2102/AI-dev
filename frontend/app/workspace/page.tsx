"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { DocumentsTab } from "@/components/documents/documents-tab";
import { UploadPanel } from "@/components/documents/upload-panel";
import { NextStep } from "@/components/learning/next-step";
import { StudyTab } from "@/components/learning/study-tab";
import { AppShell } from "@/components/shell/app-shell";
import { QueryView } from "@/components/ui/states";
import { WorkspaceFrame } from "@/components/workspaces/workspace-frame";
import { useT } from "@/lib/i18n";
import { useDocuments, useRecommendations } from "@/lib/queries";

function Overview({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const documents = useDocuments(workspaceId);
  const next = useRecommendations(workspaceId).data?.[0];
  return (
    <QueryView query={documents}>
      {(items) =>
        items.length === 0 ? (
          <div className="max-w-[720px]">
            <p className="mb-4 text-muted">{t("overview.empty")}</p>
            <UploadPanel workspaceId={workspaceId} offerSample />
          </div>
        ) : (
          <div className="max-w-[720px] space-y-6">
            <p className="text-muted">
              {t("overview.ready", {
                ready: items.filter(({ status }) => status === "ready").length,
                total: items.length,
              })}
            </p>
            {next && <NextStep workspaceId={workspaceId} recommendation={next} featured />}
          </div>
        )
      }
    </QueryView>
  );
}

const TABS = ["documents", "study"] as const;

function WorkspaceView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "";
  const tab = TABS.find((name) => name === params.get("tab")) ?? "overview";
  return (
    <WorkspaceFrame workspaceId={id} tab={tab}>
      {tab === "documents" && <DocumentsTab workspaceId={id} />}
      {tab === "study" && <StudyTab workspaceId={id} />}
      {tab === "overview" && <Overview workspaceId={id} />}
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
