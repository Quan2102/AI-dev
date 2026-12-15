"use client";

import Link from "next/link";
import { useLocationLabel } from "@/components/sources/margin-note";
import { Button } from "@/components/ui/button";
import { useDate, useT } from "@/lib/i18n";
import type { Recommendation } from "@/lib/types";
import { cn } from "@/lib/utils";

type Props = { workspaceId: string; recommendation: Recommendation; workspaceTitle?: string; featured?: boolean };

/** One activity with the evidence behind it, a place to read and a matching quiz. */
export function NextStep({ workspaceId, recommendation, workspaceTitle, featured }: Props) {
  const t = useT();
  const date = useDate();
  const location = useLocationLabel();
  const { topic, kind, score, evidence_count, low_confidence, assessed_at, reading, quiz } =
    recommendation;
  const place = location(reading);
  const readFirst = kind === "review";
  return (
    <section
      aria-labelledby={`next-${topic.id}`}
      className={cn(
        "rounded-panel border p-5 md:p-6",
        featured ? "border-transparent bg-band md:p-8" : "bg-surface",
      )}
    >
      {workspaceTitle && (
        <p className="text-[13px] leading-5 break-words text-muted">{workspaceTitle}</p>
      )}
      <h2 id={`next-${topic.id}`} className={cn("break-words", featured && "md:text-[22px] md:leading-8")}>
        {t(`next.${kind}`, { topic: topic.label })}
      </h2>
      <p className="mt-1 text-muted">
        {t(`next.${kind}.reason`, {
          score: score ?? "",
          count: evidence_count,
          date: assessed_at ? date(assessed_at) : "",
        })}
        {score !== null && low_confidence && ` ${t("mastery.lowConfidence")}`}
      </p>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button asChild variant={readFirst ? "primary" : "outline"}>
          <Link href={`/document/?id=${reading.document_id}&chunk=${reading.chunk_id}`}>
            {t("next.read")}
            <span className="sr-only">
              : {reading.filename}
              {place && `, ${place}`}
            </span>
          </Link>
        </Button>
        <Button asChild variant={readFirst ? "outline" : "primary"}>
          <Link
            href={`/quiz/?workspace=${workspaceId}&topic=${quiz.topic_id}&difficulty=${quiz.difficulty}`}
          >
            {t("next.quiz", { count: quiz.count })}
            <span className="sr-only">: {topic.label}</span>
          </Link>
        </Button>
      </div>
    </section>
  );
}
