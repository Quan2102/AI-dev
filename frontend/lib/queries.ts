import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type { Page, Profile, Workspace } from "./types";

export const keys = {
  me: ["me"] as const,
  workspaces: ["workspaces"] as const,
  workspace: (id: string) => ["workspaces", id] as const,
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
