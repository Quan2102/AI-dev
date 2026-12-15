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
