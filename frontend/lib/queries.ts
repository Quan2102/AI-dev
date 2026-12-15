import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { api } from "./api";
import type {
  Conversation,
  Message,
  Page,
  Passage,
  Profile,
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
  messages: (conversationId: string) => ["messages", conversationId] as const,
};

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
    queryFn: async () =>
      (await api<Page<StudyDocument>>(`/workspaces/${workspaceId}/documents${all}`)).items,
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
  return useMutation({
    mutationFn: (mode: SummaryMode) =>
      api<Summary>(`/documents/${documentId}/summaries`, { method: "POST", json: { mode } }),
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

export const useDeleteDocument = () =>
  useDocumentMutation((id: string) => api<void>(`/documents/${id}`, { method: "DELETE" }));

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
  return useMutation({
    mutationFn: async (input: { conversationId: string | null; text: string }) => {
      const id =
        input.conversationId ??
        (
          await api<Conversation>(`/workspaces/${workspaceId}/conversations`, {
            method: "POST",
            json: {},
          })
        ).id;
      await api(`/conversations/${id}/messages`, { method: "POST", json: { text: input.text } });
      return id;
    },
    onSuccess: (id) =>
      Promise.all([
        client.invalidateQueries({ queryKey: keys.messages(id) }),
        client.invalidateQueries({ queryKey: keys.conversations(workspaceId) }),
      ]),
  });
}
