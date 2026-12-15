"""Initial schema (PRD section 8, ADR 0003)."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

STATEMENTS = [
    """
    CREATE TABLE daily_usage (
        scope TEXT NOT NULL,
        date DATE NOT NULL,
        operation TEXT NOT NULL,
        reserved INTEGER DEFAULT '0' NOT NULL,
        consumed INTEGER DEFAULT '0' NOT NULL,
        CONSTRAINT pk_daily_usage PRIMARY KEY (scope, date, operation),
        CONSTRAINT ck_daily_usage_reserved CHECK (reserved >= 0),
        CONSTRAINT ck_daily_usage_consumed CHECK (consumed >= 0)
    )
    """,
    """
    CREATE TABLE profiles (
        user_id UUID NOT NULL,
        locale TEXT DEFAULT 'vi' NOT NULL,
        theme TEXT DEFAULT 'system' NOT NULL,
        consent_at TIMESTAMP WITH TIME ZONE,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_profiles PRIMARY KEY (user_id),
        CONSTRAINT ck_profiles_locale CHECK (locale IN ('vi', 'en')),
        CONSTRAINT ck_profiles_theme CHECK (theme IN ('system', 'light', 'dark'))
    )
    """,
    """
    CREATE TABLE usage_events (
        id UUID NOT NULL,
        user_id UUID NOT NULL,
        operation TEXT NOT NULL,
        units INTEGER NOT NULL,
        status TEXT NOT NULL,
        idempotency_key TEXT,
        resource_id UUID,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_usage_events PRIMARY KEY (id),
        CONSTRAINT ck_usage_events_status CHECK (status IN ('reserved', 'consumed', 'released')),
        CONSTRAINT uq_usage_events_user_id_operation_idempotency_key UNIQUE (user_id, operation, idempotency_key),
        CONSTRAINT fk_usage_events_user_id FOREIGN KEY(user_id) REFERENCES profiles (user_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_usage_events_status_created_at ON usage_events (status, created_at)
    """,
    """
    CREATE TABLE workspaces (
        id UUID NOT NULL,
        owner_id UUID NOT NULL,
        title TEXT NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_workspaces PRIMARY KEY (id),
        CONSTRAINT fk_workspaces_owner_id FOREIGN KEY(owner_id) REFERENCES profiles (user_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_workspaces_owner_id ON workspaces (owner_id)
    """,
    """
    CREATE TABLE conversations (
        id UUID NOT NULL,
        workspace_id UUID NOT NULL,
        title TEXT DEFAULT '' NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_conversations PRIMARY KEY (id),
        CONSTRAINT fk_conversations_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_conversations_workspace_id ON conversations (workspace_id)
    """,
    """
    CREATE TABLE documents (
        id UUID NOT NULL,
        workspace_id UUID NOT NULL,
        filename TEXT NOT NULL,
        object_key TEXT NOT NULL,
        mime TEXT NOT NULL,
        size BIGINT NOT NULL,
        checksum TEXT NOT NULL,
        status TEXT NOT NULL,
        error_code TEXT,
        page_count INTEGER,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_documents PRIMARY KEY (id),
        CONSTRAINT ck_documents_status CHECK (status IN ('queued', 'processing', 'ready', 'failed', 'deleting')),
        CONSTRAINT fk_documents_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE,
        CONSTRAINT uq_documents_object_key UNIQUE (object_key)
    )
    """,
    """
    CREATE INDEX ix_documents_workspace_id ON documents (workspace_id)
    """,
    """
    CREATE TABLE quizzes (
        id UUID NOT NULL,
        workspace_id UUID NOT NULL,
        title TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_quizzes PRIMARY KEY (id),
        CONSTRAINT ck_quizzes_difficulty CHECK (difficulty IN ('easy', 'medium', 'hard')),
        CONSTRAINT fk_quizzes_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_quizzes_workspace_id ON quizzes (workspace_id)
    """,
    """
    CREATE TABLE topics (
        id UUID NOT NULL,
        workspace_id UUID NOT NULL,
        label TEXT NOT NULL,
        normalized_label TEXT NOT NULL,
        CONSTRAINT pk_topics PRIMARY KEY (id),
        CONSTRAINT uq_topics_workspace_id_normalized_label UNIQUE (workspace_id, normalized_label),
        CONSTRAINT fk_topics_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE attempts (
        id UUID NOT NULL,
        quiz_id UUID NOT NULL,
        user_id UUID NOT NULL,
        state TEXT NOT NULL,
        started_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        submitted_at TIMESTAMP WITH TIME ZONE,
        score FLOAT,
        CONSTRAINT pk_attempts PRIMARY KEY (id),
        CONSTRAINT ck_attempts_state CHECK (state IN ('in_progress', 'submitted')),
        CONSTRAINT fk_attempts_quiz_id FOREIGN KEY(quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
        CONSTRAINT fk_attempts_user_id FOREIGN KEY(user_id) REFERENCES profiles (user_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_attempts_quiz_id ON attempts (quiz_id)
    """,
    """
    CREATE INDEX ix_attempts_user_id ON attempts (user_id)
    """,
    """
    CREATE UNIQUE INDEX uq_attempts_open ON attempts (quiz_id, user_id) WHERE state = 'in_progress'
    """,
    """
    CREATE TABLE chunks (
        id UUID NOT NULL,
        document_id UUID NOT NULL,
        ordinal INTEGER NOT NULL,
        text TEXT NOT NULL,
        char_start INTEGER NOT NULL,
        char_end INTEGER NOT NULL,
        page_start INTEGER,
        page_end INTEGER,
        section TEXT,
        embedding_model TEXT NOT NULL,
        CONSTRAINT pk_chunks PRIMARY KEY (id),
        CONSTRAINT uq_chunks_document_id_ordinal_embedding_model UNIQUE (document_id, ordinal, embedding_model),
        CONSTRAINT fk_chunks_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE jobs (
        id UUID NOT NULL,
        document_id UUID NOT NULL,
        kind TEXT NOT NULL,
        state TEXT NOT NULL,
        lease_until TIMESTAMP WITH TIME ZONE,
        attempts INTEGER NOT NULL,
        error_code TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_jobs PRIMARY KEY (id),
        CONSTRAINT ck_jobs_kind CHECK (kind IN ('ingest', 'delete')),
        CONSTRAINT ck_jobs_state CHECK (state IN ('queued', 'processing', 'done', 'failed')),
        CONSTRAINT fk_jobs_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_jobs_document_id ON jobs (document_id)
    """,
    """
    CREATE INDEX ix_jobs_state_lease_until ON jobs (state, lease_until)
    """,
    """
    CREATE TABLE mastery (
        user_id UUID NOT NULL,
        topic_id UUID NOT NULL,
        score FLOAT NOT NULL,
        evidence_count INTEGER NOT NULL,
        assessed_at TIMESTAMP WITH TIME ZONE NOT NULL,
        CONSTRAINT pk_mastery PRIMARY KEY (user_id, topic_id),
        CONSTRAINT ck_mastery_score CHECK (score BETWEEN 0 AND 100),
        CONSTRAINT fk_mastery_user_id FOREIGN KEY(user_id) REFERENCES profiles (user_id) ON DELETE CASCADE,
        CONSTRAINT fk_mastery_topic_id FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_mastery_topic_id ON mastery (topic_id)
    """,
    """
    CREATE TABLE messages (
        id UUID NOT NULL,
        conversation_id UUID NOT NULL,
        role TEXT NOT NULL,
        text TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_messages PRIMARY KEY (id),
        CONSTRAINT ck_messages_role CHECK (role IN ('user', 'assistant')),
        CONSTRAINT ck_messages_status CHECK (status IN ('answered', 'abstained', 'source_deleted')),
        CONSTRAINT fk_messages_conversation_id FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_messages_conversation_id_created_at ON messages (conversation_id, created_at)
    """,
    """
    CREATE TABLE questions (
        id UUID NOT NULL,
        quiz_id UUID NOT NULL,
        topic_id UUID NOT NULL,
        ordinal INTEGER NOT NULL,
        type TEXT NOT NULL,
        prompt TEXT NOT NULL,
        options_json JSONB NOT NULL,
        correct_answer TEXT NOT NULL,
        explanation TEXT NOT NULL,
        fingerprint TEXT NOT NULL,
        CONSTRAINT pk_questions PRIMARY KEY (id),
        CONSTRAINT ck_questions_type CHECK (type IN ('mcq', 'true_false')),
        CONSTRAINT uq_questions_quiz_id_ordinal UNIQUE (quiz_id, ordinal),
        CONSTRAINT fk_questions_quiz_id FOREIGN KEY(quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
        CONSTRAINT fk_questions_topic_id FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_questions_topic_id ON questions (topic_id)
    """,
    """
    CREATE TABLE summaries (
        id UUID NOT NULL,
        document_id UUID NOT NULL,
        mode TEXT NOT NULL,
        content JSONB NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        CONSTRAINT pk_summaries PRIMARY KEY (id),
        CONSTRAINT ck_summaries_mode CHECK (mode IN ('quick', 'detailed', 'key_concepts', 'exam_review')),
        CONSTRAINT fk_summaries_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_summaries_document_id ON summaries (document_id)
    """,
    """
    CREATE TABLE answers (
        attempt_id UUID NOT NULL,
        question_id UUID NOT NULL,
        response TEXT,
        correct BOOLEAN,
        CONSTRAINT pk_answers PRIMARY KEY (attempt_id, question_id),
        CONSTRAINT fk_answers_attempt_id FOREIGN KEY(attempt_id) REFERENCES attempts (id) ON DELETE CASCADE,
        CONSTRAINT fk_answers_question_id FOREIGN KEY(question_id) REFERENCES questions (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_answers_question_id ON answers (question_id)
    """,
    """
    CREATE TABLE mastery_events (
        attempt_id UUID NOT NULL,
        topic_id UUID NOT NULL,
        score_before FLOAT,
        score_after FLOAT NOT NULL,
        CONSTRAINT pk_mastery_events PRIMARY KEY (attempt_id, topic_id),
        CONSTRAINT fk_mastery_events_attempt_id FOREIGN KEY(attempt_id) REFERENCES attempts (id) ON DELETE CASCADE,
        CONSTRAINT fk_mastery_events_topic_id FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_mastery_events_topic_id ON mastery_events (topic_id)
    """,
    """
    CREATE TABLE message_sources (
        message_id UUID NOT NULL,
        chunk_id UUID NOT NULL,
        ordinal INTEGER NOT NULL,
        CONSTRAINT pk_message_sources PRIMARY KEY (message_id, chunk_id),
        CONSTRAINT fk_message_sources_message_id FOREIGN KEY(message_id) REFERENCES messages (id) ON DELETE CASCADE,
        CONSTRAINT fk_message_sources_chunk_id FOREIGN KEY(chunk_id) REFERENCES chunks (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_message_sources_chunk_id ON message_sources (chunk_id)
    """,
    """
    CREATE TABLE question_sources (
        question_id UUID NOT NULL,
        chunk_id UUID NOT NULL,
        CONSTRAINT pk_question_sources PRIMARY KEY (question_id, chunk_id),
        CONSTRAINT fk_question_sources_question_id FOREIGN KEY(question_id) REFERENCES questions (id) ON DELETE CASCADE,
        CONSTRAINT fk_question_sources_chunk_id FOREIGN KEY(chunk_id) REFERENCES chunks (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_question_sources_chunk_id ON question_sources (chunk_id)
    """,
    """
    CREATE TABLE summary_sources (
        summary_id UUID NOT NULL,
        chunk_id UUID NOT NULL,
        CONSTRAINT pk_summary_sources PRIMARY KEY (summary_id, chunk_id),
        CONSTRAINT fk_summary_sources_summary_id FOREIGN KEY(summary_id) REFERENCES summaries (id) ON DELETE CASCADE,
        CONSTRAINT fk_summary_sources_chunk_id FOREIGN KEY(chunk_id) REFERENCES chunks (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_summary_sources_chunk_id ON summary_sources (chunk_id)
    """,
    """
    CREATE TABLE topic_sources (
        topic_id UUID NOT NULL,
        chunk_id UUID NOT NULL,
        CONSTRAINT pk_topic_sources PRIMARY KEY (topic_id, chunk_id),
        CONSTRAINT fk_topic_sources_topic_id FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE,
        CONSTRAINT fk_topic_sources_chunk_id FOREIGN KEY(chunk_id) REFERENCES chunks (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX ix_topic_sources_chunk_id ON topic_sources (chunk_id)
    """,
]

TABLES = [
    "daily_usage",
    "profiles",
    "usage_events",
    "workspaces",
    "conversations",
    "documents",
    "quizzes",
    "topics",
    "attempts",
    "chunks",
    "jobs",
    "mastery",
    "messages",
    "questions",
    "summaries",
    "answers",
    "mastery_events",
    "message_sources",
    "question_sources",
    "summary_sources",
    "topic_sources",
]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    for statement in STATEMENTS:
        op.execute(statement)
    op.execute("ALTER TABLE alembic_version ENABLE ROW LEVEL SECURITY")
    for table in TABLES:
        # No policy is created: Supabase's anon and authenticated roles can read nothing.
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE {table}")
