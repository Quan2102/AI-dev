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

export const DIFFICULTIES = ["easy", "medium", "hard"] as const;
export type Difficulty = (typeof DIFFICULTIES)[number];
export const QUESTION_TYPES = ["mcq", "true_false"] as const;
export type QuestionType = (typeof QUESTION_TYPES)[number];

export type Topic = { id: string; label: string };

export type AttemptSummary = {
  id: string;
  state: "in_progress" | "submitted";
  started_at: string;
  submitted_at: string | null;
  score: number | null;
};

export type Quiz = {
  id: string;
  workspace_id: string;
  title: string;
  difficulty: Difficulty;
  question_count: number;
  topics: Topic[];
  created_at: string;
  attempts: AttemptSummary[];
};

/** The last four fields are null until the attempt is submitted. */
export type Question = {
  id: string;
  type: QuestionType;
  topic: Topic;
  prompt: string;
  options: { id: string; text: string }[];
  response: string | null;
  correct_answer: string | null;
  correct: boolean | null;
  explanation: string | null;
  citations: Citation[] | null;
};

export type Attempt = AttemptSummary & {
  quiz_id: string;
  workspace_id: string;
  title: string;
  difficulty: Difficulty;
  questions: Question[];
};
