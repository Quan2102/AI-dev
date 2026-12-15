"use client";

import { CitedText } from "@/components/sources/cited-text";
import { useT } from "@/lib/i18n";
import type { Message } from "@/lib/types";

type Props = {
  message: Message;
  selected: number | null;
  onSelect: (number: number) => void;
};

export function MessageView({ message, selected, onSelect }: Props) {
  const t = useT();
  if (message.role === "user") {
    return (
      <h2 className="mt-10 break-words whitespace-pre-line first:mt-0">
        <span className="sr-only">{t("chat.youAsked")} </span>
        {message.text}
      </h2>
    );
  }
  if (message.status !== "answered") {
    const abstained = message.status === "abstained";
    return (
      <div className="mt-3 border-l-2 border-control pl-4">
        <p>{t(abstained ? "chat.abstained" : "chat.sourceDeleted")}</p>
        {abstained && <p className="text-muted">{t("chat.abstainedHint")}</p>}
      </div>
    );
  }
  return (
    <CitedText
      text={message.text}
      numbers={message.citations.map(({ number }) => number)}
      active={selected}
      onSelect={onSelect}
      className="mt-3 text-base leading-7"
    />
  );
}
