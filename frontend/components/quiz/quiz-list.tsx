"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useDate, useT } from "@/lib/i18n";
import { useStartAttempt } from "@/lib/queries";
import type { Quiz } from "@/lib/types";

export function useQuizTitle() {
  const t = useT();
  return (quiz: { title: string }) => quiz.title || t("quiz.allTopics");
}

type Props = { quizzes: Quiz[]; onReady: (attemptId: string) => void };

export function QuizList({ quizzes, onReady }: Props) {
  const t = useT();
  const date = useDate();
  const title = useQuizTitle();
  const start = useStartAttempt();
  if (quizzes.length === 0) return <p className="text-muted">{t("quiz.empty")}</p>;
  return (
    <>
      {start.isError && (
        <Notice tone="error" className="mb-3">
          {errorText(t, start.error)}
        </Notice>
      )}
      <ul className="divide-y rounded-panel border bg-surface px-4 md:px-5">
        {quizzes.map((quiz) => {
          const open = quiz.attempts.some(({ state }) => state === "in_progress");
          const finished = quiz.attempts.filter(({ state }) => state === "submitted");
          return (
            <li key={quiz.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-4">
              <div className="min-w-0 flex-1 basis-[240px]">
                <p className="font-semibold break-words">{title(quiz)}</p>
                <p className="text-[13px] leading-5 text-muted">
                  {t("quiz.facts", {
                    count: quiz.question_count,
                    difficulty: t(`difficulty.${quiz.difficulty}`).toLowerCase(),
                    date: date(quiz.created_at),
                  })}
                </p>
                {finished.length > 0 && (
                  <ul className="mt-1 flex flex-wrap gap-x-4 text-[13px] leading-6">
                    {finished.map((attempt) => (
                      <li key={attempt.id}>
                        <Link
                          href={`/results/?attempt=${attempt.id}`}
                          className="text-primary underline"
                        >
                          {t("quiz.past", {
                            score: attempt.score ?? 0,
                            date: date(attempt.submitted_at ?? attempt.started_at),
                          })}
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <Button
                variant="outline"
                pending={start.isPending && start.variables === quiz.id}
                onClick={() => start.mutate(quiz.id, { onSuccess: ({ id }) => onReady(id) })}
              >
                {t(open ? "quiz.continue" : finished.length ? "quiz.again" : "quiz.start")}
                <span className="sr-only">: {title(quiz)}</span>
              </Button>
            </li>
          );
        })}
      </ul>
    </>
  );
}
