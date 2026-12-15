"use client";

import { useState } from "react";
import { ConsentGate } from "@/components/consent-gate";
import { CitedText } from "@/components/sources/cited-text";
import { WithNotes } from "@/components/sources/citation-notes";
import { Button } from "@/components/ui/button";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { EmptyState, ErrorState, QueryView, Skeleton } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useCreateSummary, useSummaries } from "@/lib/queries";
import { SUMMARY_MODES, type Summary, type SummaryMode } from "@/lib/types";

export function SummaryView({ documentId }: { documentId: string }) {
  const saved = useSummaries(documentId);
  return (
    <QueryView query={saved}>
      {(summaries) => <Summaries documentId={documentId} summaries={summaries} />}
    </QueryView>
  );
}

function Summaries({ documentId, summaries }: { documentId: string; summaries: Summary[] }) {
  const t = useT();
  const [mode, setMode] = useState<SummaryMode>(summaries[0]?.mode ?? "quick");
  const create = useCreateSummary(documentId);
  const summary = summaries.find((item) => item.mode === mode);
  const generate = () => create.mutate(mode);

  return (
    <>
      <div className="max-w-[720px]">
        <ChoiceGroup
          legend={t("summary.mode")}
          value={mode}
          disabled={create.isPending}
          onChange={(value) => {
            create.reset();
            setMode(value);
          }}
          choices={SUMMARY_MODES.map((value) => ({
            value,
            label: t(`summary.${value}`),
            hint: t(`summary.${value}.hint`),
          }))}
        />
        {create.isError && (
          <div className="mt-6">
            <ErrorState error={create.error} onRetry={generate} />
          </div>
        )}
        {create.isPending && (
          <div className="mt-8">
            <p role="status" className="text-muted">
              {t("summary.creating")}
            </p>
            <Skeleton className="mt-4 h-6 w-1/2" />
            <Skeleton className="mt-3 h-24" />
          </div>
        )}
      </div>
      {!create.isPending && (
        <div className="mt-8">
          {summary ? (
            <SummaryContent key={summary.id} summary={summary} onRegenerate={generate} />
          ) : (
            <div className="max-w-[720px]">
              <ConsentGate>
                <EmptyState
                  action={<Button onClick={generate}>{t("summary.create")}</Button>}
                >
                  {t("summary.empty")}
                </EmptyState>
              </ConsentGate>
            </div>
          )}
        </div>
      )}
    </>
  );
}

type ContentProps = { summary: Summary; onRegenerate: () => void };

function SummaryContent({ summary, onRegenerate }: ContentProps) {
  const t = useT();
  const [selected, setSelected] = useState<number | null>(null);
  const numbers = summary.citations.map(({ number }) => number);
  return (
    <WithNotes
      citations={summary.citations}
      selected={selected}
      onSelect={({ number }) => setSelected(number)}
    >
      {(select) => (
        <>
          {summary.sections.map(({ heading, points }, index) => (
            <section key={index} className="mt-8 first:mt-0">
              {heading && <h2 className="break-words">{heading}</h2>}
              <ul className="mt-3 list-disc space-y-2 pl-5 marker:text-muted">
                {points.map((point, position) => (
                  <li key={position}>
                    <CitedText
                      text={point}
                      numbers={numbers}
                      active={selected}
                      onSelect={(number) =>
                        select(
                          { owner: summary.id, number },
                          summary.citations.find((citation) => citation.number === number),
                        )
                      }
                      className="text-base leading-7"
                    />
                  </li>
                ))}
              </ul>
            </section>
          ))}
          <div className="mt-8 border-t pt-4">
            <p className="mb-3 text-[13px] leading-5 text-muted">{t("summary.saved")}</p>
            <ConsentGate>
              <Button variant="outline" onClick={onRegenerate}>
                {t("summary.again")}
              </Button>
            </ConsentGate>
          </div>
        </>
      )}
    </WithNotes>
  );
}
