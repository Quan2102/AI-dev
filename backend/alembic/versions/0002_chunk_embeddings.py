"""Store one 768-dimension embedding per chunk.

Chunks written before this revision have no vector. They are removed and their documents
are marked failed with a retryable code, so a learner can process them again.
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM chunks")
    op.execute(
        "UPDATE documents SET status = 'failed', error_code = 'processing_failed' "
        "WHERE status = 'ready'"
    )
    op.execute("ALTER TABLE chunks ADD COLUMN embedding vector(768) NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE chunks DROP COLUMN embedding")
