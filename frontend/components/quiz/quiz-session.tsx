"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Notice } from "@/components/ui/notice";
import { QueryView } from "@/components/ui/states";
import { errorText } from "@/lib/errors";
import { ApiError } from "@/lib/http";
import { useT } from "@/lib/i18n";
import { useAttempt, useSaveAnswers, useSubmitAttempt } from "@/lib/queries";
import type { Attempt } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useQuizTitle } from "./quiz-list";

export function QuizSession({ attemptId }: { attemptId: string }) {
  const router = useRouter();
  const attempt = useAttempt(attemptId);
  const submitted = attempt.data?.state === "submitted";
  useEffect(() => {
    if (submitted) router.replace(`/results/?attempt=${attemptId}`);
  }, [submitted, attemptId, router]);
  return (
    <div className="panel mx-auto max-w-[760px] p-5 md:p-8">
      <QueryView query={attempt}>
        {(data) => (data.state === "in_progress" ? <Session attempt={data} /> : null)}
      </QueryView>
    </div>
  );
}

const finished = (error: unknown) =>
  error instanceof ApiError && error.code === "already_submitted";

function Session({ attempt }: { attempt: Attempt }) {
  const t = useT();
  const title = useQuizTitle();
  const { questions } = attempt;
  const save = useSaveAnswers(attempt.id);
  const submit = useSubmitAttempt(attempt.id);
  const refetch = useAttempt(attempt.id).refetch;
  // Answers chosen here win over the stored ones, so a failed save never loses a choice.
  const [chosen, setChosen] = useState<Record<string, string>>({});
  const [unsaved, setUnsaved] = useState<Record<string, string>>({});
  const [index, setIndex] = useState(() =>
    Math.max(0, questions.findIndex(({ response }) => response === null)),
  );

  const answerOf = (id: string, stored: string | null) => chosen[id] ?? stored;
  const missing = questions.filter(({ id, response }) => answerOf(id, response) === null).length;
  const question = questions[index];
  if (!question) throw new Error("A quiz has at least one question");
  const last = index === questions.length - 1;

  async function store(answers: Record<string, string>) {
    await save.mutateAsync(answers);
    setUnsaved((current) =>
      Object.fromEntries(Object.entries(current).filter(([id, value]) => answers[id] !== value)),
    );
  }

  /** Another tab may have submitted the attempt. Loading it again opens the results. */
  const recover = (error: unknown) => finished(error) && void refetch();

  const choose = (option: string) => {
    const answers = { ...unsaved, [question.id]: option };
    setChosen({ ...chosen, [question.id]: option });
    setUnsaved(answers);
    store(answers).catch(recover);
  };

  async function finish() {
    try {
      if (Object.keys(unsaved).length) await store(unsaved);
      await submit.mutateAsync();
    } catch (error) {
      recover(error);
      throw error;
    }
  }

  const submitButton = (onClick?: () => void) => (
    <Button pending={submit.isPending} onClick={onClick}>
      {t("quiz.submit")}
    </Button>
  );

  return (
    <>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <PageTitle className="break-words">{title(attempt)}</PageTitle>
        <p className="text-muted">
          {t("quiz.position", { index: index + 1, count: questions.length })}
        </p>
      </div>
      <div aria-hidden className="mt-4 h-2 overflow-hidden rounded-full bg-line">
        <div
          className="bg-brand h-full rounded-full transition-[width] duration-150"
          style={{ width: `${((questions.length - missing) / questions.length) * 100}%` }}
        />
      </div>
      <nav aria-label={t("quiz.questions")} className="mt-4">
        <ol className="flex flex-wrap gap-2">
          {questions.map(({ id, response }, position) => {
            const answered = answerOf(id, response) !== null;
            return (
              <li key={id}>
                <button
                  type="button"
                  onClick={() => setIndex(position)}
                  aria-current={position === index ? "step" : undefined}
                  aria-label={t(answered ? "quiz.goAnswered" : "quiz.goUnanswered", {
                    index: position + 1,
                  })}
                  className={cn(
                    "size-9 rounded-control border border-control bg-raised text-[13px] hover:bg-soft",
                    answered && "bg-soft font-semibold text-primary",
                    position === index && "border-2 border-primary",
                  )}
                >
                  {position + 1}
                </button>
              </li>
            );
          })}
        </ol>
      </nav>

      <fieldset key={question.id} className="mt-8" disabled={submit.isPending}>
        <legend className="text-lg leading-7 font-semibold break-words whitespace-pre-line">
          {question.prompt}
        </legend>
        <div className="mt-4 space-y-2">
          {question.options.map((option) => (
            <label
              key={option.id}
              className="flex min-h-13 items-center gap-4 rounded-panel border border-control bg-raised px-5 py-3 has-checked:border-primary has-checked:bg-soft has-checked:shadow-[inset_0_0_0_1px_var(--primary)] has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary"
            >
              <input
                type="radio"
                name={question.id}
                value={option.id}
                checked={answerOf(question.id, question.response) === option.id}
                onChange={() => choose(option.id)}
                className="size-4 shrink-0 accent-primary"
              />
              <span className="min-w-0 break-words">{option.text}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mt-8 flex flex-wrap justify-between gap-3">
        <Button variant="outline" disabled={index === 0} onClick={() => setIndex(index - 1)}>
          {t("quiz.previous")}
        </Button>
        {!last ? (
          <Button onClick={() => setIndex(index + 1)}>{t("quiz.next")}</Button>
        ) : missing > 0 ? (
          <ConfirmDialog
            trigger={submitButton()}
            title={t("quiz.submitTitle")}
            description={t("quiz.submitMissing", { count: missing })}
            action={t("quiz.submit")}
            tone="primary"
            onConfirm={finish}
          />
        ) : (
          submitButton(() => void finish().catch(() => undefined))
        )}
      </div>

      <div className="mt-4 min-h-6">
        {save.isError && !finished(save.error) ? (
          <Notice tone="error">
            {t("quiz.saveFailed")} {errorText(t, save.error)}
          </Notice>
        ) : submit.isError && !finished(submit.error) ? (
          <Notice tone="error">{errorText(t, submit.error)}</Notice>
        ) : (
          <p role="status" className="text-[13px] leading-5 text-muted">
            {save.isPending ? t("quiz.saving") : save.isSuccess ? t("quiz.saved") : ""}
          </p>
        )}
      </div>
    </>
  );
}
