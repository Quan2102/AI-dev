"use client";

import { useEffect, useRef } from "react";
import { QueryView } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useDocumentContent } from "@/lib/queries";
import { hasSlides } from "@/lib/text";
import type { Passage } from "@/lib/types";

type Props = { id: string; filename: string; citedChunk: string | null };

/** The extracted text that every answer is based on. A cited passage is highlighted. */
export function DocumentReader({ id, filename, citedChunk }: Props) {
  const t = useT();
  const content = useDocumentContent(id);
  return (
    <section aria-labelledby="content" className="mt-8 border-t pt-6">
      <h2 id="content">{t("reader.title")}</h2>
      <p className="text-[13px] leading-5 text-muted">{t("reader.hint")}</p>
      <div className="mt-4">
        <QueryView query={content}>
          {(passages) => <Passages passages={passages} slides={hasSlides(filename)} citedChunk={citedChunk} />}
        </QueryView>
      </div>
    </section>
  );
}

type PassagesProps = { passages: Passage[]; slides: boolean; citedChunk: string | null };

function Passages({ passages, slides, citedChunk }: PassagesProps) {
  const t = useT();
  const cited = useRef<HTMLDivElement>(null);
  useEffect(() => cited.current?.scrollIntoView({ block: "center" }), [citedChunk]);

  return passages.map(({ chunk_id, page, section, text }, index) => {
    const previous = passages[index - 1];
    const heading = page !== null ? t(slides ? "reader.slide" : "reader.page", { page }) : section;
    const starts = heading && (previous?.page !== page || previous?.section !== section);
    const isCited = chunk_id === citedChunk;
    return (
      <div key={chunk_id} ref={isCited ? cited : undefined}>
        {starts && <h3 className="mt-6 mb-2 font-semibold break-words">{heading}</h3>}
        <p className="text-base leading-7 break-words whitespace-pre-line">
          {isCited ? (
            <mark className="box-decoration-clone rounded bg-marker px-1 text-ink">{text}</mark>
          ) : (
            text
          )}
        </p>
      </div>
    );
  });
}
