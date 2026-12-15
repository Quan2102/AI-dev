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

export type Citation = {
  number: number;
  chunk_id: string;
  document_id: string;
  filename: string;
  page_start: number | null;
  page_end: number | null;
  section: string | null;
  quote: string;
};

export type Conversation = {
  id: string;
  workspace_id: string;
  title: string;
  created_at: string;
};

export type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
  status: "answered" | "abstained" | "source_deleted";
  created_at: string;
  citations: Citation[];
};

export const SUMMARY_MODES = ["quick", "detailed", "key_concepts", "exam_review"] as const;
export type SummaryMode = (typeof SUMMARY_MODES)[number];

export type Summary = {
  id: string;
  document_id: string;
  mode: SummaryMode;
  created_at: string;
  sections: { heading: string | null; points: string[] }[];
  citations: Citation[];
};
