import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useRef } from "react";
import { api } from "./api";
import type {
  Attempt,
  Conversation,
  Message,
  Page,
  Passage,
  Profile,
  Quiz,
  Difficulty,
  QuestionType,
  Recommendation,
  TopicMastery,
  QueuedDocument,
  StudyDocument,
  Summary,
  SummaryMode,
  Workspace,
} from "./types";
import { uploadDocument } from "./upload";

export const keys = {
  me: ["me"] as const,
  workspaces: ["workspaces"] as const,
  workspace: (id: string) => ["workspaces", id] as const,
  documents: (workspaceId: string) => ["documents", "in", workspaceId] as const,
  document: (id: string) => ["documents", id] as const,
  conversations: (workspaceId: string) => ["conversations", workspaceId] as const,
  quizzes: (workspaceId: string) => ["quizzes", workspaceId] as const,
  mastery: (workspaceId: string) => ["learning", workspaceId, "mastery"] as const,
  recommendations: (workspaceId: string) => ["learning", workspaceId, "next"] as const,
  attempt: (id: string) => ["attempts", id] as const,
  messages: (conversationId: string) => ["messages", conversationId] as const,
};

/**
 * Send a paid AI request. Repeating the same request after a failure sends the same key, so
 * an answer that was lost on the way is returned instead of being generated and charged again.
 */
function useGenerate() {
  const client = useQueryClient();
  const failed = useRef<{ request: string; key: string } | null>(null);
  return async <T,>(path: string, json: unknown): Promise<T> => {
    const request = `${path} ${JSON.stringify(json)}`;
    const key = failed.current?.request === request ? failed.current.key : crypto.randomUUID();
    failed.current = { request, key };
    try {
      const result = await api<T>(path, {
        method: "POST",
        json,
        headers: { "Idempotency-Key": key },
      });
      failed.current = null;
      return result;
    } finally {
      void client.invalidateQueries({ queryKey: keys.me });
    }
  };
}

/** Pilot limits keep every list under one page of 50. */
const all = "?limit=50";

export const useMe = (enabled = true) =>
  useQuery({ queryKey: keys.me, queryFn: () => api<Profile>("/me"), enabled });

export function useUpdateMe() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (changes: { locale?: string; theme?: string; consent?: boolean }) =>
      api<Profile>("/me", { method: "PATCH", json: changes }),
    onSuccess: (profile) => client.setQueryData(keys.me, profile),
  });
}

export const useWorkspaces = () =>
  useQuery({
    queryKey: keys.workspaces,
    queryFn: async () => (await api<Page<Workspace>>(`/workspaces${all}`)).items,
  });

export const useWorkspace = (id: string) =>
  useQuery({
    queryKey: keys.workspace(id),
    queryFn: () => api<Workspace>(`/workspaces/${encodeURIComponent(id)}`),
  });

export function useSaveWorkspace(id?: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (title: string) =>
      api<Workspace>(id ? `/workspaces/${id}` : "/workspaces", {
        method: id ? "PATCH" : "POST",
        json: { title },
      }),
    onSuccess: (workspace) => {
      client.setQueryData(keys.workspace(workspace.id), workspace);
      return client.invalidateQueries({ queryKey: keys.workspaces, exact: true });
    },
  });
}

export function useDeleteWorkspace(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>(`/workspaces/${id}`, { method: "DELETE" }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.workspaces, exact: true }),
  });
}

const POLL_MS = 2_000;
export const isPending = ({ status }: StudyDocument) =>
  status === "queued" || status === "processing";

export const useDocuments = (workspaceId: string) =>
  useQuery({
    queryKey: keys.documents(workspaceId),
    queryFn: async ({ client, queryKey }) => {
      const before = client.getQueryData<StudyDocument[]>(queryKey);
      const { items } = await api<Page<StudyDocument>>(`/workspaces/${workspaceId}/documents${all}`);
      // A processed document brings new topics, and with them new suggestions.
      if (before?.some(isPending)) void client.invalidateQueries({ queryKey: ["learning"] });
      return items;
    },
    refetchInterval: ({ state }) => (state.data?.some(isPending) ? POLL_MS : false),
  });

export const useDocument = (id: string) =>
  useQuery({
    queryKey: keys.document(id),
    queryFn: () => api<StudyDocument>(`/documents/${encodeURIComponent(id)}`),
    refetchInterval: ({ state }) => (state.data && isPending(state.data) ? POLL_MS : false),
  });

export const useDocumentContent = (id: string) =>
  useQuery({
    queryKey: [...keys.document(id), "content"],
    queryFn: async () => {
      const document = await api<{ content: Passage[] }>(`/documents/${id}?include=content`);
      return document.content;
    },
    staleTime: Infinity,
  });

export const useSummaries = (documentId: string) =>
  useQuery({
    queryKey: [...keys.document(documentId), "summaries"],
    queryFn: async () =>
      (await api<{ summaries: Summary[] }>(`/documents/${documentId}?include=summaries`)).summaries,
  });

export function useCreateSummary(documentId: string) {
  const client = useQueryClient();
  const generate = useGenerate();
  return useMutation({
    mutationFn: (mode: SummaryMode) =>
      generate<Summary>(`/documents/${documentId}/summaries`, { mode }),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: [...keys.document(documentId), "summaries"] }),
  });
}

/** Everything under "documents" is refreshed, because a list and a detail view share rows. */
function useDocumentMutation<Input, Output>(mutationFn: (input: Input) => Promise<Output>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => client.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export const useUpload = (workspaceId: string) =>
  useDocumentMutation(({ file, onProgress }: { file: File; onProgress: (n: number) => void }) =>
    uploadDocument(workspaceId, file, onProgress),
  );

export const useRetryDocument = () =>
  useDocumentMutation((id: string) =>
    api<QueuedDocument>(`/documents/${id}/retry`, { method: "POST" }),
  );

/** Answers, quizzes and topics that relied on the document disappear with it. */
export function useDeleteDocument() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<void>(`/documents/${id}`, { method: "DELETE" }),
    onSuccess: (_result, id) => {
      client.removeQueries({ queryKey: keys.document(id) });
      return client.invalidateQueries();
    },
  });
}

export const sourceLink = (id: string) =>
  api<{ url: string; expires_at: string }>(`/documents/${id}/source`);

export const useConversations = (workspaceId: string) =>
  useQuery({
    queryKey: keys.conversations(workspaceId),
    queryFn: async () =>
      (await api<Page<Conversation>>(`/workspaces/${workspaceId}/conversations${all}`)).items,
  });

/** Pages arrive newest first. `data` is one list in reading order. */
export const useMessages = (conversationId: string | null) =>
  useInfiniteQuery({
    queryKey: keys.messages(conversationId ?? ""),
    queryFn: ({ pageParam }) =>
      api<Page<Message>>(
        `/conversations/${conversationId}/messages?limit=20${
          pageParam && `&cursor=${encodeURIComponent(pageParam)}`
        }`,
      ),
    initialPageParam: "",
    getNextPageParam: ({ next_cursor }) => next_cursor,
    select: ({ pages }) => pages.flatMap(({ items }) => items).reverse(),
    enabled: conversationId !== null,
  });

/** Create the conversation on the first question, so empty ones are never stored. */
export function useAsk(workspaceId: string) {
  const client = useQueryClient();
  const generate = useGenerate();
  // A conversation whose first question failed is used again.
  const unused = useRef<string | null>(null);
  return useMutation({
    mutationFn: async (input: { conversationId: string | null; text: string }) => {
      const id =
        input.conversationId ??
        unused.current ??
        (
          await api<Conversation>(`/workspaces/${workspaceId}/conversations`, {
            method: "POST",
            json: {},
          })
        ).id;
      if (!input.conversationId) unused.current = id;
      await generate(`/conversations/${id}/messages`, { text: input.text });
      if (unused.current === id) unused.current = null;
      return id;
    },
    onSuccess: (id) =>
      Promise.all([
        client.invalidateQueries({ queryKey: keys.messages(id) }),
        client.invalidateQueries({ queryKey: keys.conversations(workspaceId) }),
      ]),
  });
}

export const useQuizzes = (workspaceId: string) =>
  useQuery({
    queryKey: keys.quizzes(workspaceId),
    queryFn: async () =>
      (await api<Page<Quiz>>(`/workspaces/${workspaceId}/quizzes${all}`)).items,
  });

export const useAttempt = (id: string) =>
  useQuery({ queryKey: keys.attempt(id), queryFn: () => api<Attempt>(`/attempts/${id}`) });

/** Start the quiz, or return the attempt that is still open. */
function useStart() {
  const client = useQueryClient();
  return async (quizId: string) => {
    const attempt = await api<Attempt>(`/quizzes/${quizId}/attempts`, { method: "POST" });
    client.setQueryData(keys.attempt(attempt.id), attempt);
    void client.invalidateQueries({ queryKey: ["quizzes"] });
    return attempt;
  };
}

export const useStartAttempt = () => useMutation({ mutationFn: useStart() });

export type QuizOptions = {
  topic_id?: string;
  difficulty: Difficulty; count: number; types: QuestionType[] };

export function useCreateQuiz(workspaceId: string) {
  const client = useQueryClient();
  const start = useStart();
  const generate = useGenerate();
  return useMutation({
    mutationFn: async (options: QuizOptions) => {
      const quiz = await generate<Quiz>(`/workspaces/${workspaceId}/quizzes`, options);
      // Show the quiz in the list even when starting it fails.
      void client.invalidateQueries({ queryKey: keys.quizzes(workspaceId) });
      return start(quiz.id);
    },
  });
}

/** Saves run one after another, so an older answer never overwrites a newer one. */
export function useSaveAnswers(attemptId: string) {
  const client = useQueryClient();
  return useMutation({
    scope: { id: `attempt-${attemptId}` },
    mutationFn: (answers: Record<string, string>) =>
      api<Attempt>(`/attempts/${attemptId}`, { method: "PATCH", json: { answers } }),
    onSuccess: (attempt) => client.setQueryData(keys.attempt(attemptId), attempt),
  });
}

export function useSubmitAttempt(attemptId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<Attempt>(`/attempts/${attemptId}/submit`, { method: "POST" }),
    onSuccess: (attempt) => {
      client.setQueryData(keys.attempt(attemptId), attempt);
      void client.invalidateQueries({ queryKey: ["quizzes"] });
      void client.invalidateQueries({ queryKey: ["learning"] });
    },
  });
}

export const useMastery = (workspaceId: string) =>
  useQuery({
    queryKey: keys.mastery(workspaceId),
    queryFn: async () =>
      (await api<{ items: TopicMastery[] }>(`/workspaces/${workspaceId}/mastery`)).items,
  });

export const useRecommendations = (workspaceId: string) =>
  useQuery({
    queryKey: keys.recommendations(workspaceId),
    queryFn: async () =>
      (await api<{ items: Recommendation[] }>(`/workspaces/${workspaceId}/recommendations`)).items,
  });

export type Study = {
  workspace: Workspace;
  documents: StudyDocument[];
  mastery: TopicMastery[];
  recommendations: Recommendation[];
  quizzes: Quiz[];
};

/** Everything the dashboard shows, loaded together, so it is never half true. */
export const useStudies = (workspaces: Workspace[]) =>
  useQuery({
    queryKey: ["studies", workspaces.map(({ id }) => id)],
    enabled: workspaces.length > 0,
    refetchOnMount: "always",
    queryFn: () =>
      Promise.all(
        workspaces.map(async (workspace): Promise<Study> => {
          const load = async <Item>(path: string) =>
            (await api<{ items: Item[] }>(`/workspaces/${workspace.id}/${path}`)).items;
          const [documents, mastery, recommendations, quizzes] = await Promise.all([
            load<StudyDocument>(`documents${all}`),
            load<TopicMastery>("mastery"),
            load<Recommendation>("recommendations"),
            load<Quiz>(`quizzes${all}`),
          ]);
          return { workspace, documents, mastery, recommendations, quizzes };
        }),
      ),
    refetchInterval: ({ state }) =>
      state.data?.some(({ documents }) => documents.some(isPending)) ? POLL_MS : false,
  });
