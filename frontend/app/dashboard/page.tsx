"use client";

import Link from "next/link";
import { MasteryScales } from "@/components/charts/mastery-scales";
import { DocumentStatus } from "@/components/documents/document-status";
import { NextStep } from "@/components/learning/next-step";
import { pickNext } from "@/components/learning/pick-next";
import { useQuizTitle } from "@/components/quiz/quiz-list";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { EmptyState, QueryView } from "@/components/ui/states";
import { useDate, useT } from "@/lib/i18n";
import { type Study, useStudies, useWorkspaces } from "@/lib/queries";

const RECENT = 5;

function Today({ studies }: { studies: Study[] }) {
  const t = useT();
  const date = useDate();
  const quizTitle = useQuizTitle();
  const next = pickNext(
    studies.flatMap(({ workspace, recommendations }) =>
      recommendations
        .slice(0, 1)
        .map((recommendation) => ({ workspaceId: workspace.id, recommendation })),
    ),
  );
  const several = studies.length > 1;
  const titles = new Map(studies.map(({ workspace }) => [workspace.id, workspace.title]));
  const documents = studies
    .flatMap((study) => study.documents)
    .toSorted((a, b) => b.created_at.localeCompare(a.created_at))
    .slice(0, RECENT);
  const attempts = studies
    .flatMap((study) => study.quizzes)
    .flatMap((quiz) => quiz.attempts.map((attempt) => ({ quiz, attempt })))
    .filter(({ attempt }) => attempt.state === "submitted")
    .toSorted((a, b) => b.attempt.submitted_at!.localeCompare(a.attempt.submitted_at!))
    .slice(0, RECENT);
  const assessed = studies.filter(({ mastery }) => mastery.length > 0);
  const first = studies[0];

  return (
    <div className="space-y-12">
      {next ? (
        <NextStep
          workspaceId={next.workspaceId}
          recommendation={next.recommendation}
          workspaceTitle={several ? titles.get(next.workspaceId) : undefined}
          featured
        />
      ) : documents.length > 0 ? (
        <p className="text-muted">{t("chat.notReady")}</p>
      ) : (
        <EmptyState
          action={
            <Button asChild>
              <Link href={first ? `/workspace/?id=${first.workspace.id}` : "/workspaces/"}>
                {t("chat.upload")}
              </Link>
            </Button>
          }
        >
          {t("dashboard.noDocuments")}
        </EmptyState>
      )}

      {assessed.length > 0 && (
        <section aria-labelledby="mastery">
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-4">
            <h2 id="mastery">{t("mastery.title")}</h2>
            <Link href="/analytics/" className="text-primary underline">
              {t("dashboard.details")}
            </Link>
          </div>
          <div className="space-y-8">
            {assessed.map(({ workspace, mastery }) => (
              <div key={workspace.id}>
                {several && (
                  <h3 className="mb-2 font-medium break-words text-muted">{workspace.title}</h3>
                )}
                <MasteryScales topics={mastery} />
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="grid items-start gap-x-8 gap-y-12 xl:grid-cols-2">
      {documents.length > 0 && (
        <section aria-labelledby="recent">
          <h2 id="recent" className="mb-3">
            {t("dashboard.documents")}
          </h2>
          <ul className="divide-y rounded-panel border bg-surface px-4 md:px-5">
            {documents.map((document) => (
              <li key={document.id} className="flex items-center justify-between gap-4 py-3.5">
                <Link
                  href={`/document/?id=${document.id}`}
                  className="min-w-0 font-medium break-words hover:text-primary hover:underline"
                >
                  {document.filename}
                </Link>
                <DocumentStatus status={document.status} />
              </li>
            ))}
          </ul>
        </section>
      )}

      {attempts.length > 0 && (
        <section aria-labelledby="quizzes">
          <h2 id="quizzes" className="mb-3">
            {t("dashboard.quizzes")}
          </h2>
          <ul className="divide-y rounded-panel border bg-surface px-4 md:px-5">
            {attempts.map(({ quiz, attempt }) => (
              <li key={attempt.id} className="flex items-center justify-between gap-4 py-3.5">
                <Link
                  href={`/results/?attempt=${attempt.id}`}
                  className="min-w-0 font-medium break-words hover:text-primary hover:underline"
                >
                  {quizTitle(quiz)}
                </Link>
                <span className="shrink-0 text-[13px] leading-5 text-muted">
                  {t("quiz.past", {
                    score: attempt.score ?? 0,
                    date: date(attempt.submitted_at!),
                  })}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      </div>
    </div>
  );
}

function Dashboard() {
  const t = useT();
  const workspaces = useWorkspaces();
  const studies = useStudies(workspaces.data ?? []);
  return (
    <div className="max-w-[1056px]">
      <PageTitle className="mb-6">{t("dashboard.title")}</PageTitle>
      <QueryView query={workspaces}>
        {(items) =>
          items.length === 0 ? (
            <EmptyState
              action={
                <Button asChild>
                  <Link href="/workspaces/">{t("workspace.create")}</Link>
                </Button>
              }
            >
              {t("dashboard.empty")}
            </EmptyState>
          ) : (
            <QueryView query={studies}>{(data) => <Today studies={data} />}</QueryView>
          )
        }
      </QueryView>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <AppShell>
      <Dashboard />
    </AppShell>
  );
}
