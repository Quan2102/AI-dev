"use client";

import { SendHorizontal } from "lucide-react";
import { type KeyboardEvent, useId } from "react";
import { Button } from "@/components/ui/button";
import { useT } from "@/lib/i18n";

export const MAX_QUESTION = 1000;

type Props = {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  pending: boolean;
};

export function Composer({ value, onChange, onSend, pending }: Props) {
  const t = useT();
  const id = useId();
  const empty = value.trim() === "";

  function send() {
    if (!empty && !pending) onSend();
  }

  function keyDown(event: KeyboardEvent) {
    // An input method may use Enter to confirm a character, so leave that one alone.
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    send();
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        send();
      }}
    >
      <label htmlFor={id} className="sr-only">
        {t("chat.question")}
      </label>
      <div className="flex items-end gap-2 rounded-panel border border-control bg-surface p-2 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary">
        <textarea
          id={id}
          rows={2}
          value={value}
          maxLength={MAX_QUESTION}
          placeholder={t("chat.placeholder")}
          aria-describedby={`${id}-hint`}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={keyDown}
          className="max-h-40 min-w-0 flex-1 resize-none bg-transparent px-2 py-1 outline-none placeholder:text-muted [field-sizing:content]"
        />
        <Button type="submit" disabled={empty} pending={pending}>
          {!pending && <SendHorizontal aria-hidden />}
          {t("chat.send")}
        </Button>
      </div>
      <p id={`${id}-hint`} className="mt-1 text-[13px] leading-5 text-muted">
        {t("chat.hint")}
      </p>
    </form>
  );
}
