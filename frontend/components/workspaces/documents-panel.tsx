"use client";

import { FileText, Plus, Search } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useFileFacts } from "@/components/documents/document-status";
import { useT } from "@/lib/i18n";
import { useDocuments, useMastery } from "@/lib/queries";
import { fold } from "@/lib/text";
import type { StudyDocument } from "@/lib/types";
import { cn } from "@/lib/utils";

const TOPICS = 6;

/** A closed ring when the document is ready. The API reports no percentage, so none is shown. */
function StatusRing({ status }: Pick<StudyDocument, "status">) {
  const t = useT();
  const waiting = status === "queued" || status === "processing";
  return (
    <span title={t(`document.${status}`)}>
      <span
        aria-hidden
        className={cn(
          "block size-4 rounded-full border-2",
          status === "ready" && "border-ok",
          status === "failed" && "border-bad",
          waiting && "animate-spin border-line border-t-primary",
        )}
      />
      <span className="sr-only">{t(`document.${status}`)}</span>
    </span>
  );
}

/** The documents and topics of one workspace, beside the main activity. */
export function DocumentsPanel({
  workspaceId,
  className,
}: {
  workspaceId: string;
  className?: string;
}) {
  const t = useT();
  const facts = useFileFacts();
  const documents = useDocuments(workspaceId).data ?? [];
  const topics = useMastery(workspaceId).data ?? [];
  const [search, setSearch] = useState("");
  const shown = documents.filter(({ filename }) => fold(filename).includes(fold(search.trim())));
  const ready = documents.filter(({ status }) => status === "ready").length;
  return (
    <section aria-labelledby="documents-panel" className={cn("panel p-4", className)}>
      <h2 id="documents-panel" className="text-base">
        {t("panel.documents")}
      </h2>
      <Link
        href={`/workspace/?id=${workspaceId}&tab=documents`}
        className="edge-answer mt-3 flex min-h-11 items-center justify-center gap-2 rounded-control font-semibold transition-shadow duration-150 hover:shadow-lift md:min-h-10"
      >
        <Plus className="size-4" aria-hidden />
        {t("chat.upload")}
      </Link>
      <div className="relative mt-4 border-t pt-4">
        <Search className="absolute bottom-3 left-3 size-4 text-muted" aria-hidden />
        <input
          type="search"
          aria-label={t("panel.search")}
          placeholder={t("panel.search")}
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          className="h-10 w-full rounded-control border border-control bg-raised pr-3 pl-9 placeholder:text-muted"
        />
      </div>
      <p className="mt-4 inline-block rounded-full border border-ok/40 bg-ok/10 px-2.5 text-[13px] leading-6 text-ok">
        {t("panel.ready", { ready, total: documents.length })}
      </p>
      {shown.length === 0 ? (
        <p role="status" className="mt-2 text-[13px] text-muted">
          {t("panel.noMatch")}
        </p>
      ) : (
        <ul className="mt-2 space-y-1">
          {shown.map((document) => (
            <li key={document.id}>
              <Link
                href={`/document/?id=${document.id}`}
                className="flex items-center gap-3 rounded-control px-2 py-2 hover:bg-soft"
              >
                <FileText
                  aria-hidden
                  className={cn(
                    "size-5 shrink-0",
                    document.filename.toLowerCase().endsWith(".pdf") ? "text-bad" : "text-cite",
                  )}
                />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium" title={document.filename}>
                    {document.filename}
                  </span>
                  <span className="block text-[13px] leading-5 text-muted">{facts(document)}</span>
                </span>
                <StatusRing status={document.status} />
              </Link>
            </li>
          ))}
        </ul>
      )}
      {topics.length > 0 && (
        <div className="mt-4 border-t pt-4">
          <h3 className="font-semibold">{t("panel.topics")}</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] leading-5 text-muted marker:text-primary">
            {topics.slice(0, TOPICS).map(({ topic }) => (
              <li key={topic.id} className="break-words">
                {topic.label}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
