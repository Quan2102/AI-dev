"use client";

import { useId } from "react";
import { cn } from "@/lib/utils";

type Choice<Value extends string> = { value: Value; label: string; hint?: string };

type Props<Value extends string> = {
  legend: string;
  choices: Choice<Value>[];
  /** Null when nothing has been chosen yet. */
  value: Value | null;
  onChange: (value: Value) => void;
  disabled?: boolean;
  hideLegend?: boolean;
};

/** One choice out of a few. Native radios give arrow keys and grouping for free. */
export function ChoiceGroup<Value extends string>(props: Props<Value>) {
  const { legend, choices, value, onChange, disabled, hideLegend } = props;
  const name = useId();
  const hint = choices.find((choice) => choice.value === value)?.hint;
  return (
    <fieldset disabled={disabled} aria-describedby={hint ? `${name}-hint` : undefined}>
      <legend className={hideLegend ? "sr-only" : "mb-1 font-medium"}>{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {choices.map((choice) => (
          <label
            key={choice.value}
            className={cn(
              "flex min-h-11 cursor-pointer items-center gap-2 rounded-control border border-control bg-raised px-3 md:min-h-10",
              "has-checked:border-primary has-checked:bg-soft has-checked:font-semibold",
              "has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary has-disabled:cursor-default has-disabled:opacity-60",
            )}
          >
            <input
              type="radio"
              name={name}
              value={choice.value}
              checked={choice.value === value}
              onChange={() => onChange(choice.value)}
              className="size-4 accent-primary"
            />
            {choice.label}
          </label>
        ))}
      </div>
      {hint && (
        <p id={`${name}-hint`} className="mt-2 text-[13px] leading-5 text-muted">
          {hint}
        </p>
      )}
    </fieldset>
  );
}
