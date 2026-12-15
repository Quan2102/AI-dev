"use client";

import { Check, X } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId } from "react";
import { NextStep } from "@/components/learning/next-step";
import { PageTitle } from "@/components/shell/page-title";
import { CitationNote } from "@/components/sources/citation-notes";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { useRecommendations, useStartAttempt } from "@/lib/queries";
import type { Attempt, Question } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useQuizTitle } from "./quiz-list";

function byTopic(questions: Question[]) {
  const topics = new Map<string, { label: string; right: number; total: number }>();
  for (const { topic, correct } of questions) {
    const entry = topics.get(topic.id) ?? { label: topic.label, right: 0, total: 0 };
    entry.total += 1;
    entry.right += correct ? 1 : 0;
    topics.set(topic.id, entry);
  }
  return [...topics.entries()];
}

export function ResultsView({ attempt }: { attempt: Attempt }) {
  const t = useT();
  const router = useRouter();
  const title = useQuizTitle();
  const start = useStartAttempt();
  const next = useRecommendations(attempt.workspace_id).data?.[0];
  const { questions, score } = attempt;
  const right = questions.filter(({ correct }) => correct).length;
  const list = `/quiz/?workspace=${attempt.workspace_id}`;

  return (
    <div className="mx-auto max-w-[760px]">
      <Link href={list} className="text-muted underline hover:text-ink">
        {t("tab.quizzes")}
      </Link>
      <PageTitle className="mt-2 break-words">{t("results.title", { title: title(attempt) })}</PageTitle>
      <p className="mt-2 text-lg leading-7">
        {t("results.score", { score: score ?? 0, right, total: questions.length })}
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        <Button
          variant="outline"
          pending={start.isPending}
          onClick={() =>
            start.mutate(attempt.quiz_id, {
              onSuccess: ({ id }) => router.push(`${list}&attempt=${id}`),
            })
          }
        >
          {t("quiz.again")}
        </Button>
      </div>
      {start.isError && (
        <Notice tone="error" className="mt-4">
          {errorText(t, start.error)}
        </Notice>
      )}

      {next && (
        <div className="mt-8">
          <NextStep workspaceId={attempt.workspace_id} recommendation={next} />
        </div>
      )}

      <section className="mt-10">
        <h2 id="topics">{t("results.topics")}</h2>
        <table className="mt-2 w-full border-t" aria-labelledby="topics">
          <thead className="sr-only">
            <tr>
              <th>{t("results.topic")}</th>
              <th>{t("results.right")}</th>
            </tr>
          </thead>
          <tbody>
            {byTopic(questions).map(([id, { label, right: correct, total }]) => (
              <tr key={id} className="border-b">
                <th scope="row" className="py-3 pr-4 text-left font-normal break-words">
                  {label}
                </th>
                <td className="py-3 text-right whitespace-nowrap">
                  {t("results.of", { right: correct, total })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="mt-10">
        <h2>{t("results.review")}</h2>
        {questions.map((question, index) => (
          <Review key={question.id} question={question} number={index + 1} />
        ))}
      </section>
    </div>
  );
}

function Review({ question, number }: { question: Question; number: number }) {
  const t = useT();
  const id = useId();
  const Icon = question.correct ? Check : X;
  return (
    <article aria-labelledby={id} className="panel mt-4 p-5">
      <p
        className={cn(
          "flex items-center gap-1 text-[13px] leading-5 font-semibold",
          question.correct ? "text-ok" : "text-bad",
        )}
      >
        <Icon className="size-4" aria-hidden />
        {t(question.correct ? "results.correct" : "results.wrong", { number })}
      </p>
      <h3 id={id} className="mt-1 font-semibold break-words whitespace-pre-line">
        {question.prompt}
      </h3>
      <ul className="mt-3 space-y-1">
        {question.options.map((option) => {
          const isCorrect = option.id === question.correct_answer;
          const isChosen = option.id === question.response;
          return (
            <li
              key={option.id}
              className={cn(
                "flex flex-wrap justify-between gap-x-4 rounded-control border px-3 py-2",
                isCorrect ? "border-ok" : isChosen ? "border-bad" : "border-transparent text-muted",
              )}
            >
              <span className="min-w-0 break-words">{option.text}</span>
              {(isCorrect || isChosen) && (
                <span
                  className={cn("text-[13px] font-medium", isCorrect ? "text-ok" : "text-bad")}
                >
                  {t(
                    isCorrect && isChosen
                      ? "results.yourCorrect"
                      : isCorrect
                        ? "results.correctAnswer"
                        : "results.yourAnswer",
                  )}
                </span>
              )}
            </li>
          );
        })}
      </ul>
      {question.response === null && <p className="mt-2 text-muted">{t("results.blank")}</p>}
      <p className="mt-3 break-words whitespace-pre-line">{question.explanation}</p>
      <ol className="mt-3 space-y-3" aria-label={t("source.heading")}>
        {question.citations?.map((citation) => (
          <CitationNote key={citation.number} citation={citation} active={false} />
        ))}
      </ol>
    </article>
  );
}
