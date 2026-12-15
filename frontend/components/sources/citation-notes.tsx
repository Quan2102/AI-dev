"use client";

import { Link2 } from "lucide-react";
import Link from "next/link";
import { type ReactNode, useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { useT } from "@/lib/i18n";
import type { Citation } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useWideLayout } from "@/lib/use-media";
import { MarginNote } from "./margin-note";

export function CitationNote({ citation, active }: { citation: Citation; active: boolean }) {
  const t = useT();
  return (
    <MarginNote
      number={citation.number}
      title={citation.filename}
      location={citation}
      quote={citation.quote}
      active={active}
    >
      <Link
        href={`/document/?id=${citation.document_id}&chunk=${citation.chunk_id}`}
        className="mt-1 inline-block py-1 text-primary underline"
      >
        {t("source.open")}
        <span className="sr-only"> {t("source.number", { number: citation.number })}</span>
      </Link>
    </MarginNote>
  );
}

export type Selection = { owner: string; number: number };

type Props = {
  /** Citations to show beside the text, usually those of the selected or latest answer. */
  citations: Citation[];
  selected: number | null;
  children: (select: (selection: Selection, citation: Citation | undefined) => void) => ReactNode;
  onSelect: (selection: Selection) => void;
  /** Columns beside the text on wide screens, to its left and under its sources. */
  before?: ReactNode;
  after?: ReactNode;
};

/** Text with its sources: a margin column on wide screens, a bottom sheet on narrow ones. */
export function WithNotes({ citations, selected, children, onSelect, before, after }: Props) {
  const t = useT();
  const wide = useWideLayout();
  const [sheet, setSheet] = useState<Citation | null>(null);
  return (
    <div
      className={cn(
        "lg:grid lg:items-start lg:gap-4",
        before
          ? "lg:grid-cols-[minmax(0,1fr)_304px] xl:grid-cols-[264px_minmax(0,1fr)_304px]"
          : "lg:grid-cols-[minmax(0,1fr)_320px]",
      )}
    >
      {before}
      <div className="min-w-0">
        {children((selection, citation) => {
          onSelect(selection);
          if (!wide && citation) setSheet(citation);
        })}
      </div>
      {wide && (citations.length > 0 || after) && (
        <div className="sticky top-20 space-y-4">
          <section aria-labelledby="sources-panel" className="panel p-4">
            <h2 id="sources-panel" className="flex items-center gap-2 text-base">
              <Link2 className="size-5 text-primary" aria-hidden />
              {t("source.panel")}
            </h2>
            {citations.length === 0 ? (
              <p className="mt-2 text-muted">{t("source.none")}</p>
            ) : (
              <aside aria-label={t("source.heading")}>
                <ol className="mt-3 max-h-[42dvh] space-y-3 overflow-y-auto pr-1">
                  {citations.map((citation) => (
                    <CitationNote
                      key={citation.number}
                      citation={citation}
                      active={citation.number === selected}
                    />
                  ))}
                </ol>
              </aside>
            )}
          </section>
          {after}
        </div>
      )}
      <Dialog
        open={sheet !== null}
        onOpenChange={(open) => !open && setSheet(null)}
        title={t("source.heading")}
        placement="sheet"
      >
        {sheet && (
          <ol>
            <CitationNote citation={sheet} active />
          </ol>
        )}
      </Dialog>
    </div>
  );
}
