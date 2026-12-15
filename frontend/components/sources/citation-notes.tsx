"use client";

import Link from "next/link";
import { type ReactNode, useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { useT } from "@/lib/i18n";
import type { Citation } from "@/lib/types";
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
};

/** Text with its sources: a margin column on wide screens, a bottom sheet on narrow ones. */
export function WithNotes({ citations, selected, children, onSelect }: Props) {
  const t = useT();
  const wide = useWideLayout();
  const [sheet, setSheet] = useState<Citation | null>(null);
  return (
    <div className="lg:grid lg:grid-cols-[minmax(0,720px)_320px] lg:gap-10">
      <div className="min-w-0">
        {children((selection, citation) => {
          onSelect(selection);
          if (!wide && citation) setSheet(citation);
        })}
      </div>
      {wide && citations.length > 0 && (
        <aside aria-label={t("source.heading")}>
          <ol className="sticky top-8 max-h-[calc(100dvh-64px)] space-y-6 overflow-y-auto">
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
