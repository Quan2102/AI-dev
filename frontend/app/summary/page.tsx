"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { SummaryView } from "@/components/summaries/summary-view";
import { EmptyState, QueryView } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useDocument } from "@/lib/queries";

function SummaryScreen() {
  const t = useT();
  const id = useSearchParams().get("document") ?? "";
  const document = useDocument(id);
  return (
    <QueryView query={document}>
      {({ filename, status }) => (
        <>
          <Link href={`/document/?id=${id}`} className="break-words text-muted underline hover:text-ink">
            {filename}
          </Link>
          <PageTitle className="mt-2 mb-6">{t("summary.title")}</PageTitle>
          {status === "ready" ? (
            <SummaryView documentId={id} />
          ) : (
            <EmptyState>{t("error.document_not_ready")}</EmptyState>
          )}
        </>
      )}
    </QueryView>
  );
}

export default function SummaryPage() {
  return (
    <AppShell>
      <Suspense>
        <SummaryScreen />
      </Suspense>
    </AppShell>
  );
}
