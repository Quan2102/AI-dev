"use client";

import { ExternalLink, RotateCw, ScrollText, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useMutation } from "@tanstack/react-query";
import { DocumentReader } from "@/components/documents/document-reader";
import {
  canRetry,
  DocumentStatus,
  FailureReason,
  useFileFacts,
} from "@/components/documents/document-status";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Notice } from "@/components/ui/notice";
import { QueryView } from "@/components/ui/states";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import {
  sourceLink,
  useDeleteDocument,
  useDocument,
  useRetryDocument,
  useWorkspace,
} from "@/lib/queries";
import type { StudyDocument } from "@/lib/types";

function DocumentHeader({ document }: { document: StudyDocument }) {
  const t = useT();
  const router = useRouter();
  const facts = useFileFacts();
  const workspace = useWorkspace(document.workspace_id);
  const retry = useRetryDocument();
  const remove = useDeleteDocument();
  const open = useMutation({
    mutationFn: () => sourceLink(document.id),
    onSuccess: ({ url }) => window.open(url, "_blank", "noopener"),
  });
  const back = `/workspace/?id=${document.workspace_id}&tab=documents`;
  const failure = open.error ?? retry.error;

  return (
    <header>
      <Link href={back} className="text-muted underline hover:text-ink">
        {workspace.data?.title ?? t("tab.documents")}
      </Link>
      <PageTitle className="mt-2 break-words">{document.filename}</PageTitle>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1" aria-live="polite">
        <DocumentStatus status={document.status} />
        <span className="text-[13px] leading-5 text-muted">{facts(document)}</span>
      </div>
      {document.error_code && <FailureReason code={document.error_code} />}
      <div className="mt-4 flex flex-wrap gap-2">
        {canRetry(document) && (
          <Button pending={retry.isPending} onClick={() => retry.mutate(document.id)}>
            <RotateCw aria-hidden />
            {t("common.retry")}
          </Button>
        )}
        {document.status === "ready" && (
          <Button asChild>
            <Link href={`/summary/?document=${document.id}`}>
              <ScrollText aria-hidden />
              {t("summary.title")}
            </Link>
          </Button>
        )}
        <Button variant="outline" pending={open.isPending} onClick={() => open.mutate()}>
          <ExternalLink aria-hidden />
          {t("document.openOriginal")}
        </Button>
        <ConfirmDialog
          trigger={
            <Button variant="danger">
              <Trash2 aria-hidden />
              {t("common.delete")}
            </Button>
          }
          title={t("document.deleteTitle", { name: document.filename })}
          description={t("document.deleteText")}
          action={t("document.delete")}
          onConfirm={async () => {
            await remove.mutateAsync(document.id);
            router.replace(back);
          }}
        />
      </div>
      {failure && (
        <Notice tone="error" className="mt-4">
          {errorText(t, failure)}
        </Notice>
      )}
    </header>
  );
}

function DocumentView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "";
  const document = useDocument(id);
  return (
    <div className="mx-auto max-w-[760px]">
      <QueryView query={document}>
        {(data) => (
          <>
            <DocumentHeader document={data} />
            {data.status === "ready" && (
              <DocumentReader id={id} filename={data.filename} citedChunk={params.get("chunk")} />
            )}
          </>
        )}
      </QueryView>
    </div>
  );
}

export default function DocumentPage() {
  return (
    <AppShell>
      <Suspense>
        <DocumentView />
      </Suspense>
    </AppShell>
  );
}
