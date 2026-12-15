"use client";

import { useT } from "@/lib/i18n";
import type { TopicMastery } from "@/lib/types";
import { EvidenceScale } from "./evidence-scale";

export function useScoreText() {
  const t = useT();
  return ({ score, band }: Pick<TopicMastery, "score" | "band">) =>
    score === null || band === null
      ? t("mastery.unknown")
      : t("mastery.value", { score, band: t(`band.${band}`).toLowerCase() });
}

/** One row per topic. All rows share the same scale, explained once below them. */
export function MasteryScales({ topics }: { topics: TopicMastery[] }) {
  const t = useT();
  const scoreText = useScoreText();
  return (
    <>
      <ul className="divide-y rounded-panel border bg-surface px-4 md:px-5">
        {topics.map((item) => (
          <li
            key={item.topic.id}
            className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-1 py-4 md:grid-cols-[200px_minmax(0,1fr)_200px]"
          >
            <span className="min-w-0 font-medium break-words">{item.topic.label}</span>
            <EvidenceScale
              score={item.score}
              className="order-3 col-span-2 md:order-none md:col-span-1"
            />
            <span className="text-right text-[13px] leading-5 md:text-left">
              <span className={item.score === null ? "text-muted" : undefined}>
                {scoreText(item)}
              </span>
              {item.score !== null && (
                <span className="block text-muted">
                  {t(item.low_confidence ? "mastery.fewQuestions" : "mastery.questions", {
                    count: item.evidence_count,
                  })}
                </span>
              )}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-[13px] leading-5 text-muted">{t("mastery.legend")}</p>
    </>
  );
}
