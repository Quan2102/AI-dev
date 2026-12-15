"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { ConsentGate } from "@/components/consent-gate";
import { QuickQuiz } from "@/components/quiz/quick-quiz";
import { type Selection, WithNotes } from "@/components/sources/citation-notes";
import { Button } from "@/components/ui/button";
import { controlStyles, Field } from "@/components/ui/field";
import { EmptyState, ErrorState, QueryView, Skeleton } from "@/components/ui/states";
import { DocumentsPanel } from "@/components/workspaces/documents-panel";
import { useT } from "@/lib/i18n";
import { useAsk, useConversations, useDocuments, useMessages } from "@/lib/queries";
import type { Conversation } from "@/lib/types";
import { cn } from "@/lib/utils";
import { AiStatus } from "./ai-status";
import { Composer } from "./composer";
import { AnswerBubble, MessageView, QuestionBubble } from "./message-view";

export function ChatView({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const documents = useDocuments(workspaceId);
  const conversations = useConversations(workspaceId);
  return (
    <QueryView query={documents}>
      {(items) =>
        items.some(({ status }) => status === "ready") ? (
          <ConsentGate>
            <QueryView query={conversations}>
              {(list) => <ConversationPicker workspaceId={workspaceId} conversations={list} />}
            </QueryView>
          </ConsentGate>
        ) : (
          <div className="max-w-[720px]">
            <EmptyState
              action={
                <Button asChild>
                  <Link href={`/workspace/?id=${workspaceId}&tab=documents`}>
                    {t("chat.upload")}
                  </Link>
                </Button>
              }
            >
              {t(items.length ? "chat.notReady" : "chat.noDocuments")}
            </EmptyState>
          </div>
        )
      }
    </QueryView>
  );
}

const NEW = "new";

type PickerProps = { workspaceId: string; conversations: Conversation[] };

function ConversationPicker({ workspaceId, conversations }: PickerProps) {
  const t = useT();
  const router = useRouter();
  const requested = useSearchParams().get("conversation");
  const current = requested === NEW ? null : (requested ?? conversations[0]?.id ?? null);
  const open = (id: string) => router.replace(`/chat/?workspace=${workspaceId}&conversation=${id}`);

  return (
    <Thread workspaceId={workspaceId} conversationId={current} onCreated={open}>
      {conversations.length > 0 && (
        <div className="flex flex-wrap items-end gap-2 border-b p-4">
          <div className="min-w-0 flex-1 basis-[200px]">
            <Field label={t("chat.conversation")}>
              {(control) => (
                <select
                  {...control}
                  value={current ?? NEW}
                  onChange={(event) => open(event.target.value)}
                  className={cn(controlStyles, "h-11 md:h-10")}
                >
                  {current === null && <option value={NEW}>{t("chat.new")}</option>}
                  {conversations.map(({ id, title }) => (
                    <option key={id} value={id}>
                      {title || t("chat.untitled")}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
          <Button variant="outline" disabled={current === null} onClick={() => open(NEW)}>
            <Plus aria-hidden />
            {t("chat.new")}
          </Button>
        </div>
      )}
    </Thread>
  );
}

type ThreadProps = {
  workspaceId: string;
  conversationId: string | null;
  onCreated: (id: string) => void;
  /** Heading of the conversation card. */
  children: ReactNode;
};

function Thread({ workspaceId, conversationId, onCreated, children }: ThreadProps) {
  const t = useT();
  // A conversation created here is shown at once, before the address changes.
  const [created, setCreated] = useState<string | null>(null);
  const id = conversationId ?? created;
  const history = useMessages(id);
  const ask = useAsk(workspaceId);
  const document = useDocuments(workspaceId).data?.find(({ status }) => status === "ready");
  const [text, setText] = useState("");
  const [selection, setSelection] = useState<Selection | null>(null);
  const end = useRef<HTMLDivElement>(null);

  const messages = (id && history.data) || [];
  const latest = messages.at(-1)?.id;
  const shown =
    messages.find((message) => message.id === selection?.owner) ??
    messages.findLast(({ citations }) => citations.length > 0);

  useEffect(() => {
    if (latest) end.current?.scrollIntoView?.({ block: "nearest" });
  }, [latest, ask.isPending]);

  function send() {
    ask.mutate(
      { conversationId: id, text: text.trim() },
      {
        onSuccess: (answered) => {
          setText("");
          setSelection(null);
          if (conversationId === null) {
            setCreated(answered);
            onCreated(answered);
          }
        },
      },
    );
  }

  return (
    <WithNotes
      citations={shown?.citations ?? []}
      selected={selection?.number ?? null}
      onSelect={setSelection}
      before={
        <DocumentsPanel
          workspaceId={workspaceId}
          className="hidden xl:block xl:h-[calc(100dvh-112px)] xl:min-h-[600px] xl:overflow-y-auto"
        />
      }
      after={<QuickQuiz workspaceId={workspaceId} />}
    >
      {(select) => (
        <div className="panel flex flex-col lg:h-[calc(100dvh-112px)] lg:min-h-[600px]">
          {children}
          <div className="p-4 pb-0">
            <AiStatus failed={ask.isError} />
          </div>
          <div
            role="region"
            aria-label={t("chat.thread")}
            tabIndex={0}
            className="min-h-0 flex-1 p-4 outline-offset-[-2px] lg:overflow-y-auto"
          >
            {id && history.isPending && (
              <div aria-busy="true" className="space-y-4">
                <span className="sr-only">{t("common.loading")}</span>
                <Skeleton className="h-7 w-2/3" />
                <Skeleton className="h-20" />
              </div>
            )}
            {id && history.isError && (
              <ErrorState error={history.error} onRetry={() => void history.refetch()} />
            )}
            {history.hasNextPage && (
              <Button
                variant="outline"
                size="small"
                className="mb-6"
                pending={history.isFetchingNextPage}
                onClick={() => void history.fetchNextPage()}
              >
                {t("chat.older")}
              </Button>
            )}
            {!id && !ask.isPending && <p className="text-muted">{t("chat.start")}</p>}
            <div aria-live="polite">
              {messages.map((message) => (
                <MessageView
                  key={message.id}
                  message={message}
                  selected={selection?.owner === message.id ? selection.number : null}
                  onSelect={(number) =>
                    select(
                      { owner: message.id, number },
                      message.citations.find((citation) => citation.number === number),
                    )
                  }
                />
              ))}
            </div>
            {ask.isPending && (
              <>
                <QuestionBubble>{ask.variables.text}</QuestionBubble>
                <AnswerBubble plain>
                  <p role="status" className="text-muted">
                    {t("chat.searching")}
                  </p>
                  <Skeleton className="mt-3 h-3 w-48" />
                </AnswerBubble>
              </>
            )}
            {ask.isError && (
              <div className="mt-8">
                <ErrorState error={ask.error} onRetry={send} />
              </div>
            )}
            <div ref={end} />
          </div>
          <div className="sticky bottom-0 rounded-b-panel border-t bg-surface p-4">
            <Composer
              value={text}
              onChange={setText}
              onSend={send}
              pending={ask.isPending}
              links={[
                ...(document
                  ? [{ href: `/summary/?document=${document.id}`, label: t("chip.summary") }]
                  : []),
                { href: `/quiz/?workspace=${workspaceId}`, label: t("chip.quiz") },
              ]}
            />
          </div>
        </div>
      )}
    </WithNotes>
  );
}
