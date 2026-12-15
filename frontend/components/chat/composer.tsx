"use client";

import { SendHorizontal } from "lucide-react";
import Link from "next/link";
import { type KeyboardEvent, useId, useRef } from "react";
import { Button } from "@/components/ui/button";
import { useT } from "@/lib/i18n";

export const MAX_QUESTION = 1000;

type Props = {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  pending: boolean;
  /** Where the shortcuts lead. */
  links: { href: string; label: string }[];
};

export function Composer({ value, onChange, onSend, pending, links }: Props) {
  const t = useT();
  const id = useId();
  const box = useRef<HTMLTextAreaElement>(null);
  const chip =
    "inline-flex min-h-8 shrink-0 items-center rounded-full border border-control px-3 text-[13px] text-muted transition-colors duration-150 hover:border-primary hover:text-ink";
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
      <div className="rounded-panel border border-control bg-raised p-2.5 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary">
        <textarea
          ref={box}
          id={id}
          rows={2}
          value={value}
          maxLength={MAX_QUESTION}
          placeholder={t("chat.placeholder")}
          aria-describedby={`${id}-hint`}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={keyDown}
          className="block max-h-40 w-full resize-none bg-transparent px-2 py-1 outline-none placeholder:text-muted [field-sizing:content]"
        />
        <div className="mt-2 flex flex-wrap items-end justify-between gap-2">
          <div className="-my-1 flex min-w-0 gap-2 overflow-x-auto py-1 max-sm:w-full sm:flex-wrap">
            {links.map(({ href, label }) => (
              <Link key={href} href={href} className={chip}>
                {label}
              </Link>
            ))}
            <button
              type="button"
              className={chip}
              onClick={() => {
                onChange(t("chip.explainText"));
                box.current?.focus();
              }}
            >
              {t("chip.explain")}
            </button>
          </div>
          <Button type="submit" className="ml-auto" disabled={empty} pending={pending}>
            {!pending && <SendHorizontal aria-hidden />}
            {t("chat.send")}
          </Button>
        </div>
      </div>
      <p id={`${id}-hint`} className="mt-1 text-[13px] leading-5 text-muted">
        {t("chat.hint")}
      </p>
    </form>
  );
}
