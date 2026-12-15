"use client";

import { Bot, User } from "lucide-react";
import type { ReactNode } from "react";
import { CitedText } from "@/components/sources/cited-text";
import { useT } from "@/lib/i18n";
import type { Message } from "@/lib/types";
import { cn } from "@/lib/utils";

export function QuestionBubble({ children }: { children: ReactNode }) {
  return (
    <div className="mt-8 flex items-start justify-end gap-3 first:mt-0">
      <h2 className="max-w-[85%] rounded-panel rounded-tr-sm bg-soft px-4 py-2.5 text-base leading-7 font-medium break-words whitespace-pre-line">
        {children}
      </h2>
      <span
        aria-hidden
        className="grid size-9 shrink-0 place-items-center rounded-full border border-control bg-raised text-muted"
      >
        <User className="size-5" />
      </span>
    </div>
  );
}

/** Gradient edge for an answer with sources, a plain one for everything else. */
export function AnswerBubble({ plain, children }: { plain?: boolean; children: ReactNode }) {
  return (
    <div className="mt-5 flex items-start gap-3">
      <span
        aria-hidden
        className="bg-brand grid size-9 shrink-0 place-items-center rounded-full text-white"
      >
        <Bot className="size-5" />
      </span>
      <div
        className={cn(
          "max-w-[88%] min-w-0 rounded-panel rounded-tl-sm px-4 py-3",
          plain ? "border border-control bg-raised" : "edge-answer",
        )}
      >
        {children}
      </div>
    </div>
  );
}

type Props = {
  message: Message;
  selected: number | null;
  onSelect: (number: number) => void;
};

export function MessageView({ message, selected, onSelect }: Props) {
  const t = useT();
  if (message.role === "user") {
    return (
      <QuestionBubble>
        <span className="sr-only">{t("chat.youAsked")} </span>
        {message.text}
      </QuestionBubble>
    );
  }
  if (message.status !== "answered") {
    const abstained = message.status === "abstained";
    return (
      <AnswerBubble plain>
        <p>{t(abstained ? "chat.abstained" : "chat.sourceDeleted")}</p>
        {abstained && <p className="text-muted">{t("chat.abstainedHint")}</p>}
      </AnswerBubble>
    );
  }
  return (
    <AnswerBubble>
      <CitedText
        text={message.text}
        numbers={message.citations.map(({ number }) => number)}
        active={selected}
        onSelect={onSelect}
        className="text-base leading-7"
      />
    </AnswerBubble>
  );
}
