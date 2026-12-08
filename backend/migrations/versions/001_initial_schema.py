"""Initial database schema for DocuMind AI, matching app/models.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-11-22
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

# SQLAlchemy stores Python enums by member name, so the labels are the upper-case names.
document_status = sa.Enum("UPLOADED", "QUEUED", "PROCESSING", "READY", "FAILED", "DELETED", name="document_status")
job_status = sa.Enum("PENDING", "RUNNING", "COMPLETED", "FAILED", name="job_status")
message_role = sa.Enum("USER", "ASSISTANT", "SYSTEM", name="message_role")
message_status = sa.Enum("SUCCESS", "PARTIAL", "INSUFFICIENT_EVIDENCE", "FAILED", name="message_status")
citation_validation_status = sa.Enum("VERIFIED", "UNSUPPORTED", "AMBIGUOUS", "PENDING", name="citation_validation_status")
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _timestamps():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def _fk(target: str, ondelete: str = "CASCADE"):
    return sa.ForeignKey(target, ondelete=ondelete)


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.Uuid(), nullable=False, index=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("status", document_status, nullable=False, index=True),
        sa.Column("parser_version", sa.String(50), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("document_id", sa.Uuid(), _fk("documents.id"), nullable=False, index=True),
        sa.Column("status", job_status, nullable=False, index=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("pipeline_version", sa.String(50), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
    )
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("document_id", sa.Uuid(), _fk("documents.id"), nullable=False, index=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False, index=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("page_start", sa.Integer(), nullable=True),
        sa.Column("page_end", sa.Integer(), nullable=True),
        sa.Column("section", sa.String(255), nullable=True),
        sa.Column("offsets", sa.String(100), nullable=True),
        sa.Column("extra_metadata", json_type, nullable=False),
        sa.Column("embedding_version", sa.String(50), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.Uuid(), nullable=False, index=True),
        sa.Column("title", sa.String(255), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("conversation_id", sa.Uuid(), _fk("conversations.id"), nullable=False, index=True),
        sa.Column("role", message_role, nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("status", message_status, nullable=False),
        sa.Column("model_metadata", json_type, nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "evidence_references",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("message_id", sa.Uuid(), _fk("messages.id"), nullable=False, index=True),
        sa.Column("chunk_id", sa.Uuid(), _fk("document_chunks.id"), nullable=False, index=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("retrieval_score", sa.Float(), nullable=False),
        sa.Column("relevance_score", sa.Float(), nullable=False),
        sa.Column("claim_reference", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_table(
        "citations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("message_id", sa.Uuid(), _fk("messages.id"), nullable=False, index=True),
        sa.Column("evidence_reference_id", sa.Uuid(), _fk("evidence_references.id", "SET NULL"), nullable=True),
        sa.Column("document_id", sa.Uuid(), _fk("documents.id"), nullable=False, index=True),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("source_locator", sa.String(255), nullable=False),
        sa.Column("claim_text", sa.Text(), nullable=True),
        sa.Column("validation_status", citation_validation_status, nullable=False),
        *_timestamps(),
    )


def downgrade() -> None:
    for table in ("citations", "evidence_references", "messages", "conversations",
                  "document_chunks", "processing_jobs", "documents"):
        op.drop_table(table)
    bind = op.get_bind()
    for enum in (citation_validation_status, message_status, message_role, job_status, document_status):
        enum.drop(bind, checkfirst=True)
