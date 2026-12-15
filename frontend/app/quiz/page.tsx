"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ConsentGate } from "@/components/consent-gate";
import { QuizForm } from "@/components/quiz/quiz-form";
import { QuizList } from "@/components/quiz/quiz-list";
import { QuizSession } from "@/components/quiz/quiz-session";
import { AppShell } from "@/components/shell/app-shell";
import { Button } from "@/components/ui/button";
import { EmptyState, QueryView } from "@/components/ui/states";
import { WorkspaceFrame } from "@/components/workspaces/workspace-frame";
import { useT } from "@/lib/i18n";
import { useDocuments, useQuizzes } from "@/lib/queries";

function Quizzes({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const router = useRouter();
  const params = useSearchParams();
  const documents = useDocuments(workspaceId);
  const quizzes = useQuizzes(workspaceId);
  const open = (id: string) => router.push(`/quiz/?workspace=${workspaceId}&attempt=${id}`);
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_440px]">
      <QueryView query={documents}>
        {(items) =>
          items.some(({ status }) => status === "ready") ? (
            <ConsentGate>
              <QuizForm
                key={params.toString()}
                workspaceId={workspaceId}
                suggestion={{ topic: params.get("topic"), difficulty: params.get("difficulty") }}
                onReady={open}
              />
            </ConsentGate>
          ) : (
            <EmptyState
              action={
                <Button asChild>
                  <Link href={`/workspace/?id=${workspaceId}&tab=documents`}>
                    {t("chat.upload")}
                  </Link>
                </Button>
              }
            >
              {t(items.length ? "chat.notReady" : "quiz.noDocuments")}
            </EmptyState>
          )
        }
      </QueryView>
      <section>
        <h2 className="mb-3">{t("quiz.yours")}</h2>
        <QueryView query={quizzes}>
          {(items) => <QuizList quizzes={items} onReady={open} />}
        </QueryView>
      </section>
    </div>
  );
}

function QuizScreen() {
  const params = useSearchParams();
  const workspaceId = params.get("workspace") ?? "";
  const attempt = params.get("attempt");
  if (attempt) return <QuizSession key={attempt} attemptId={attempt} />;
  return (
    <WorkspaceFrame workspaceId={workspaceId} tab="quizzes">
      <Quizzes workspaceId={workspaceId} />
    </WorkspaceFrame>
  );
}

export default function QuizPage() {
  return (
    <AppShell>
      <Suspense>
        <QuizScreen />
      </Suspense>
    </AppShell>
  );
}
