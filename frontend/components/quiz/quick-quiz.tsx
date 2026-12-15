"use client";

import { ClipboardCheck } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import {
  useAttempt,
  useMastery,
  useQuizzes,
  useRecommendations,
  useSaveAnswers,
} from "@/lib/queries";
import type { Attempt } from "@/lib/types";
import { cn } from "@/lib/utils";

/** The open quiz of this workspace, or an invitation to start one, above the current scores. */
export function QuickQuiz({ workspaceId, className }: { workspaceId: string; className?: string }) {
  const t = useT();
  const quizzes = useQuizzes(workspaceId).data ?? [];
  const next = useRecommendations(workspaceId).data?.[0];
  const open = quizzes
    .flatMap(({ attempts }) => attempts)
    .find(({ state }) => state === "in_progress");
  return (
    <section aria-labelledby="quick-quiz" className={cn("panel p-4", className)}>
      <h2 id="quick-quiz" className="flex items-center gap-2 text-base">
        <ClipboardCheck className="size-5 text-primary" aria-hidden />
        {t("quick.title")}
      </h2>
      <div className="mt-3 rounded-control border bg-raised p-4">
        {open ? (
          <OpenQuiz key={open.id} workspaceId={workspaceId} attemptId={open.id} />
        ) : (
          <>
            <p className="text-muted">{t("quick.invite")}</p>
            {next && <p className="mt-2 font-medium break-words">{next.topic.label}</p>}
            <Button asChild size="small" className="mt-3">
              <Link
                href={
                  next
                    ? `/quiz/?workspace=${workspaceId}&topic=${next.quiz.topic_id}&difficulty=${next.quiz.difficulty}`
                    : `/quiz/?workspace=${workspaceId}`
                }
              >
                {next ? t("next.quiz", { count: next.quiz.count }) : t("chip.quiz")}
              </Link>
            </Button>
          </>
        )}
        <Understanding workspaceId={workspaceId} />
      </div>
    </section>
  );
}

function OpenQuiz({ workspaceId, attemptId }: { workspaceId: string; attemptId: string }) {
  const attempt = useAttempt(attemptId).data;
  if (attempt?.state !== "in_progress") return null;
  return <OpenQuestion workspaceId={workspaceId} attempt={attempt} />;
}

function OpenQuestion({ workspaceId, attempt }: { workspaceId: string; attempt: Attempt }) {
  const t = useT();
  const save = useSaveAnswers(attempt.id);
  const { questions } = attempt;
  // The first open question stays here after it is answered, so the choice can be changed.
  const [index] = useState(() =>
    Math.max(
      0,
      questions.findIndex((q) => q.response === null),
    ),
  );
  const question = questions[index];
  const [chosen, setChosen] = useState(question?.response ?? null);
  if (!question) return null;
  return (
    <>
      <fieldset>
        <legend className="font-medium break-words whitespace-pre-line">{question.prompt}</legend>
        <div className="mt-2 space-y-1">
          {question.options.map((option) => (
            <label key={option.id} className="flex items-start gap-2.5 rounded-control py-1.5">
              <input
                type="radio"
                name={`quick-${question.id}`}
                checked={chosen === option.id}
                onChange={() => {
                  setChosen(option.id);
                  save.mutate({ [question.id]: option.id });
                }}
                className="mt-1 size-4 shrink-0 accent-primary"
              />
              <span className="min-w-0 break-words">{option.text}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {save.isError ? (
        <Notice tone="error" className="mt-2">
          {t("quiz.saveFailed")} {errorText(t, save.error)}
        </Notice>
      ) : (
        <p role="status" className="min-h-5 text-[13px] leading-5 text-muted">
          {save.isPending ? t("quiz.saving") : save.isSuccess ? t("quiz.saved") : ""}
        </p>
      )}
      <Button asChild size="small" variant="outline" className="mt-2">
        <Link href={`/quiz/?workspace=${workspaceId}&attempt=${attempt.id}`}>
          {t("quiz.continue")}
        </Link>
      </Button>
    </>
  );
}

/** The mean of the tested topics. Untested topics are counted in the text, never as zero. */
function Understanding({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const topics = useMastery(workspaceId).data ?? [];
  const scores = topics.flatMap(({ score }) => (score === null ? [] : [score]));
  if (topics.length === 0) return null;
  const mean = scores.length
    ? Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length)
    : null;
  return (
    <div className="mt-4 border-t pt-3">
      <p className="flex justify-between gap-3 text-[13px] leading-5">
        <span className="text-muted">{t("quick.understanding")}</span>
        <span className="font-semibold text-primary">
          {mean === null ? t("mastery.unknown") : `${mean}%`}
        </span>
      </p>
      <div aria-hidden className="mt-2 h-2 overflow-hidden rounded-full bg-line">
        <div className="bg-brand h-full rounded-full" style={{ width: `${mean ?? 0}%` }} />
      </div>
      {mean !== null && (
        <p className="mt-2 text-[13px] leading-5 text-muted">
          {t("quick.basis", { assessed: scores.length, total: topics.length })}
        </p>
      )}
    </div>
  );
}
