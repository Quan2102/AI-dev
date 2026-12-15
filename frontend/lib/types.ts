export type Page<T> = { items: T[]; next_cursor: string | null };

export type Profile = {
  user_id: string;
  email: string;
  locale: "vi" | "en";
  theme: "system" | "light" | "dark";
  consent_at: string | null;
  demo: boolean;
};

export type Workspace = { id: string; title: string; created_at: string };

export type StudyDocument = {
  id: string;
  workspace_id: string;
  filename: string;
  mime: string;
  size: number;
  status: "queued" | "processing" | "ready" | "failed";
  error_code: string | null;
  page_count: number | null;
  created_at: string;
};

export type Passage = {
  chunk_id: string;
  page: number | null;
  section: string | null;
  text: string;
};

export type QueuedDocument = { document: StudyDocument; job_id: string };
