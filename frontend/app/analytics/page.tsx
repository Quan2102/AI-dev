"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { MasteryScales } from "@/components/charts/mastery-scales";
import { ScoreHistory } from "@/components/charts/score-history";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { controlStyles, Field } from "@/components/ui/field";
import { EmptyState, QueryView } from "@/components/ui/states";
import { useDate, useT } from "@/lib/i18n";
import { useMastery, useWorkspaces } from "@/lib/queries";
import type { TopicMastery, Workspace } from "@/lib/types";
import { cn } from "@/lib/utils";

function Analytics({ workspaces }: { workspaces: Workspace[] }) {
  const t = useT();
  const router = useRouter();
  const requested = useSearchParams().get("workspace");
  const current = workspaces.find(({ id }) => id === requested) ?? workspaces[0];
  if (!current) {
    return (
      <EmptyState
        action={
          <Button asChild>
            <Link href="/workspaces/">{t("workspace.create")}</Link>
          </Button>
        }
      >
        {t("dashboard.empty")}
      </EmptyState>
    );
  }
  return (
    <>
      {workspaces.length > 1 && (
        <div className="mb-8 max-w-[360px]">
          <Field label={t("analytics.workspace")}>
            {(control) => (
              <select
                {...control}
                value={current.id}
                onChange={(event) =>
                  router.replace(`/analytics/?workspace=${event.target.value}`)
                }
                className={cn(controlStyles, "h-11 md:h-10")}
              >
                {workspaces.map(({ id, title }) => (
                  <option key={id} value={id}>
                    {title}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>
      )}
      <WorkspaceProgress key={current.id} workspaceId={current.id} />
    </>
  );
}

function WorkspaceProgress({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const mastery = useMastery(workspaceId);
  return (
    <QueryView query={mastery}>
      {(topics) =>
        topics.length === 0 ? (
          <EmptyState
            action={
              <Button asChild>
                <Link href={`/workspace/?id=${workspaceId}`}>{t("chat.upload")}</Link>
              </Button>
            }
          >
            {t("analytics.noTopics")}
          </EmptyState>
        ) : (
          <div className="space-y-12">
            <section aria-labelledby="mastery">
              <h2 id="mastery" className="mb-3">
                {t("mastery.title")}
              </h2>
              <MasteryScales topics={topics} />
            </section>
            <History workspaceId={workspaceId} topics={topics} />
            <Numbers topics={topics} />
          </div>
        )
      }
    </QueryView>
  );
}

function History({ workspaceId, topics }: { workspaceId: string; topics: TopicMastery[] }) {
  const t = useT();
  const assessed = topics.filter(({ history }) => history.length > 0);
  const [chosen, setChosen] = useState("");
  const topic = assessed.find((item) => item.topic.id === chosen) ?? assessed[0];
  return (
    <section aria-labelledby="history">
      <h2 id="history" className="mb-3">
        {t("analytics.history")}
      </h2>
      {topic ? (
        <div className="max-w-[720px]">
          <div className="mb-4 max-w-[360px]">
            <Field label={t("results.topic")}>
              {(control) => (
                <select
                  {...control}
                  value={topic.topic.id}
                  onChange={(event) => setChosen(event.target.value)}
                  className={cn(controlStyles, "h-11 md:h-10")}
                >
                  {assessed.map((item) => (
                    <option key={item.topic.id} value={item.topic.id}>
                      {item.topic.label}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
          <ScoreHistory key={topic.topic.id} topic={topic} />
        </div>
      ) : (
        <EmptyState
          action={
            <Button asChild>
              <Link href={`/quiz/?workspace=${workspaceId}`}>{t("quiz.create")}</Link>
            </Button>
          }
        >
          {t("analytics.noHistory")}
        </EmptyState>
      )}
    </section>
  );
}

function Numbers({ topics }: { topics: TopicMastery[] }) {
  const t = useT();
  const date = useDate();
  const cell = "py-3 pr-4 align-top";
  return (
    <section>
      <h2 id="numbers" className="mb-3">
        {t("analytics.table")}
      </h2>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-labelledby="numbers">
        <table aria-labelledby="numbers" className="w-full min-w-[560px] border-t text-left">
          <thead>
            <tr className="border-b text-[13px] leading-5 text-muted">
              {(["topic", "score", "level", "questions", "date"] as const).map((column) => (
                <th key={column} scope="col" className="py-2 pr-4 font-medium">
                  {t(`analytics.${column}`)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {topics.map(({ topic, score, band, evidence_count, assessed_at }) => (
              <tr key={topic.id} className="border-b">
                <th scope="row" className={cn(cell, "font-normal break-words")}>
                  {topic.label}
                </th>
                {score === null || !band ? (
                  <td colSpan={4} className={cn(cell, "text-muted")}>
                    {t("mastery.unknown")}
                  </td>
                ) : (
                  <>
                    <td className={cn(cell, "tabular-nums")}>{score}</td>
                    <td className={cell}>{t(`band.${band}`)}</td>
                    <td className={cn(cell, "tabular-nums")}>{evidence_count}</td>
                    <td className={cell}>{assessed_at && date(assessed_at)}</td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 max-w-[720px] text-[13px] leading-5 text-muted">
        {t("analytics.method")}
      </p>
    </section>
  );
}

function AnalyticsScreen() {
  const t = useT();
  const workspaces = useWorkspaces();
  return (
    <div className="max-w-[1056px]">
      <PageTitle className="mb-6">{t("nav.analytics")}</PageTitle>
      <QueryView query={workspaces}>{(items) => <Analytics workspaces={items} />}</QueryView>
    </div>
  );
}

export default function AnalyticsPage() {
  return (
    <AppShell>
      <Suspense>
        <AnalyticsScreen />
      </Suspense>
    </AppShell>
  );
}
