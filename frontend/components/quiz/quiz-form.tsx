"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { controlStyles, Field } from "@/components/ui/field";
import { ErrorState } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useCreateQuiz, useMastery } from "@/lib/queries";
import { DIFFICULTIES, type Difficulty, QUESTION_TYPES, type QuestionType } from "@/lib/types";
import { cn } from "@/lib/utils";

const COUNTS = [5, 6, 7, 8, 9, 10];

type Props = {
  workspaceId: string;
  /** Preselected by a recommendation. */
  suggestion: { topic: string | null; difficulty: string | null };
  onReady: (attemptId: string) => void;
};

export function QuizForm({ workspaceId, suggestion, onReady }: Props) {
  const t = useT();
  const create = useCreateQuiz(workspaceId);
  const [difficulty, setDifficulty] = useState<Difficulty>(
    DIFFICULTIES.find((value) => value === suggestion.difficulty) ?? "medium",
  );
  const mastery = useMastery(workspaceId);
  const topics = mastery.data ?? [];
  const [chosenTopic, setTopic] = useState(suggestion.topic ?? "");
  // A suggested topic may have been deleted since the link was made.
  const topic = topics.some((item) => item.topic.id === chosenTopic) ? chosenTopic : "";
  const [count, setCount] = useState(5);
  const [types, setTypes] = useState<QuestionType[]>([...QUESTION_TYPES]);

  const submit = () =>
    create.mutate(
      { ...(topic && { topic_id: topic }), difficulty, count, types },
      { onSuccess: ({ id }) => onReady(id) },
    );

  return (
    <form
      className="space-y-5 rounded-panel border bg-surface p-4 md:p-6"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <h2>{t("quiz.new")}</h2>
      <div className="max-w-[480px]">
        <Field label={t("results.topic")}>
          {(control) => (
            <select
              {...control}
              value={topic}
              disabled={create.isPending || mastery.isPending}
              onChange={(event) => setTopic(event.target.value)}
              className={cn(controlStyles, "h-11 md:h-10")}
            >
              <option value="">{t("quiz.everyTopic")}</option>
              {topics.map((item) => (
                <option key={item.topic.id} value={item.topic.id}>
                  {item.topic.label}
                </option>
              ))}
            </select>
          )}
        </Field>
      </div>
      <ChoiceGroup
        legend={t("quiz.difficulty")}
        value={difficulty}
        onChange={setDifficulty}
        disabled={create.isPending}
        choices={DIFFICULTIES.map((value) => ({
          value,
          label: t(`difficulty.${value}`),
          hint: t(`difficulty.${value}.hint`),
        }))}
      />
      <div className="max-w-[160px]">
        <Field label={t("quiz.count")}>
          {(control) => (
            <select
              {...control}
              value={count}
              disabled={create.isPending}
              onChange={(event) => setCount(Number(event.target.value))}
              className={cn(controlStyles, "h-11 md:h-10")}
            >
              {COUNTS.map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          )}
        </Field>
      </div>
      <fieldset disabled={create.isPending}>
        <legend className="mb-1 font-medium">{t("quiz.types")}</legend>
        <div className="flex flex-wrap gap-x-6 gap-y-1">
          {QUESTION_TYPES.map((type) => (
            <label key={type} className="flex min-h-11 items-center gap-2 md:min-h-8">
              <input
                type="checkbox"
                className="size-4 accent-primary"
                checked={types.includes(type)}
                onChange={(event) =>
                  setTypes(
                    QUESTION_TYPES.filter((item) =>
                      item === type ? event.target.checked : types.includes(item),
                    ),
                  )
                }
              />
              {t(`quiz.${type}`)}
            </label>
          ))}
        </div>
        {types.length === 0 && (
          <p role="status" className="text-[13px] leading-5 text-bad">
            {t("quiz.typeMissing")}
          </p>
        )}
      </fieldset>
      {create.isError && <ErrorState error={create.error} onRetry={submit} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="submit" pending={create.isPending} disabled={types.length === 0 || mastery.isPending}>
          {t("quiz.create")}
        </Button>
        {create.isPending && (
          <p role="status" className="text-muted">
            {t("quiz.creating")}
          </p>
        )}
      </div>
    </form>
  );
}
