export type Page<T> = { items: T[]; next_cursor: string | null };

export type Profile = {
  user_id: string;
  email: string;
  locale: "vi" | "en";
  theme: "system" | "light" | "dark";
  consent_at: string | null;
  demo: boolean;
  quota: { limit: number; used: number; remaining: number; resets_at: string };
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

export type Band = "needs_review" | "developing" | "strong";

export type Reading = {
  chunk_id: string;
  document_id: string;
  filename: string;
  page_start: number | null;
  page_end: number | null;
  section: string | null;
};

/** `score` and `band` are null when the topic was never assessed. */
export type TopicMastery = {
  topic: Topic;
  score: number | null;
  band: Band | null;
  evidence_count: number;
  low_confidence: boolean;
  assessed_at: string | null;
  sources: Reading[];
  history: { attempt_id: string; assessed_at: string; score: number }[];
};

export type Recommendation = {
  topic: Topic;
  kind: "review" | "diagnose" | "develop" | "refresh";
  score: number | null;
  evidence_count: number;
  low_confidence: boolean;
  assessed_at: string | null;
  reading: Reading;
  quiz: { topic_id: string; difficulty: Difficulty; count: number };
};
