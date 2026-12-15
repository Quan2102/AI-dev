"use client";

import { FileText, RotateCw } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { QueryView } from "@/components/ui/states";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { useDocuments, useRetryDocument } from "@/lib/queries";
import { canRetry, DocumentStatus, FailureReason, useFileFacts } from "./document-status";
import { UploadPanel } from "./upload-panel";

export function DocumentsTab({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const facts = useFileFacts();
  const documents = useDocuments(workspaceId);
  const retry = useRetryDocument();
  return (
    <div className="grid items-start gap-4 lg:grid-cols-[400px_minmax(0,1fr)]">
      <UploadPanel workspaceId={workspaceId} offerSample={documents.data?.length === 0} />
      <div className="space-y-4">
        {retry.isError && <Notice tone="error">{errorText(t, retry.error)}</Notice>}
        <QueryView query={documents}>
          {(items) =>
            items.length === 0 ? (
              <p className="text-muted">{t("document.empty")}</p>
            ) : (
              <ul className="divide-y panel px-4 md:px-5" aria-live="polite">
                {items.map((document) => (
                  <li
                    key={document.id}
                    className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-4"
                  >
                    <FileText
                      className="hidden size-5 shrink-0 text-primary sm:block"
                      aria-hidden
                    />
                    <div className="min-w-0 flex-1 basis-[200px]">
                      <Link
                        href={`/document/?id=${document.id}`}
                        className="font-medium break-words hover:text-primary hover:underline"
                      >
                        {document.filename}
                      </Link>
                      {document.error_code ? (
                        <FailureReason code={document.error_code} />
                      ) : (
                        <p className="text-[13px] leading-5 text-muted">{facts(document)}</p>
                      )}
                    </div>
                    <DocumentStatus status={document.status} />
                    {canRetry(document) && (
                      <Button
                        variant="outline"
                        size="small"
                        aria-label={t("document.retryName", { name: document.filename })}
                        pending={retry.isPending && retry.variables === document.id}
                        onClick={() => retry.mutate(document.id)}
                      >
                        <RotateCw aria-hidden />
                        {t("common.retry")}
                      </Button>
                    )}
                  </li>
                ))}
              </ul>
            )
          }
        </QueryView>
      </div>
    </div>
  );
}
