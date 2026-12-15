"use client";

import Link from "next/link";
import { useState } from "react";
import { useDate, useT } from "@/lib/i18n";
import type { TopicMastery } from "@/lib/types";
import { cn } from "@/lib/utils";

/** More points would be too close together to select on a 360 px screen. */
const MOST_RECENT = 12;
const GRID = [0, 50, 80, 100];

export function ScoreHistory({ topic }: { topic: TopicMastery }) {
  const t = useT();
  const date = useDate();
  const skipped = Math.max(0, topic.history.length - MOST_RECENT);
  const points = topic.history.slice(skipped).map((event, index, shown) => ({
    ...event,
    number: skipped + index + 1,
    x: ((index + 0.5) / shown.length) * 100,
  }));
  const [active, setActive] = useState<string | null>(null);
  const current = points.find(({ attempt_id }) => attempt_id === active) ?? points.at(-1);
  const describe = (point: (typeof points)[number]) =>
    t("history.point", {
      number: point.number,
      date: date(point.assessed_at),
      score: point.score,
    });

  return (
    <figure aria-label={t("history.title", { topic: topic.topic.label })}>
      <p role="status" className="text-[13px] leading-5">
        {current && describe(current)}
      </p>
      <div className="mt-3 grid grid-cols-[28px_minmax(0,1fr)] gap-2">
        <div className="relative h-[180px] text-right text-[13px] text-muted" aria-hidden>
          {GRID.map((value) => (
            <span key={value} className="absolute right-0 translate-y-1/2 leading-none" style={{ bottom: `${value}%` }}>
              {value}
            </span>
          ))}
        </div>
        <div className="relative h-[180px]" onPointerLeave={() => setActive(null)}>
          {GRID.map((value) => (
            <div
              key={value}
              className={cn("absolute inset-x-0 border-t", value === 0 && "border-control")}
              style={{ bottom: `${value}%` }}
            />
          ))}
          <svg
            className="absolute inset-0 size-full overflow-visible"
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            aria-hidden
          >
            <polyline
              points={points.map(({ x, score }) => `${x},${100 - score}`).join(" ")}
              fill="none"
              stroke="var(--primary)"
              strokeWidth={2}
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          {points.map((point) => (
            // The whole column is the target, which is larger than the mark.
            <Link
              key={point.attempt_id}
              href={`/results/?attempt=${point.attempt_id}`}
              aria-label={describe(point)}
              onPointerEnter={() => setActive(point.attempt_id)}
              onFocus={() => setActive(point.attempt_id)}
              onBlur={() => setActive(null)}
              className="absolute inset-y-0 -translate-x-1/2 outline-offset-[-2px]"
              style={{ left: `${point.x}%`, width: `${100 / points.length}%` }}
            >
              {active === point.attempt_id && (
                <span className="absolute inset-y-0 left-1/2 border-l border-control" />
              )}
              <span
                className="absolute left-1/2 size-3.5 -translate-x-1/2 translate-y-1/2 rounded-full border-2 border-surface bg-primary"
                style={{ bottom: `${point.score}%` }}
              />
            </Link>
          ))}
        </div>
      </div>
      <figcaption className="mt-3 pl-9 text-[13px] leading-5 text-muted">
        {t(skipped ? "history.captionRecent" : "history.caption", { count: MOST_RECENT })}
      </figcaption>
    </figure>
  );
}
