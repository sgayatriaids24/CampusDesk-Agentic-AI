"""Add private owned PDFs and short-lived image attachments.

Revision ID: 0002_private_documents
Revises: 0001_accounts_and_conversations
Create Date: 2026-12-13
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_private_documents"
down_revision = "0001_accounts_and_conversations"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "document",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("original_filename", sa.String(length=200), nullable=False),
        sa.Column("storage_name", sa.String(length=64), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("extraction_status", sa.String(length=24), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_name"),
        sa.UniqueConstraint("owner_id", "sha256", name="uq_document_owner_sha256"),
    )
    op.create_index("ix_document_owner_id", "document", ["owner_id"], unique=False)

    op.create_table(
        "document_chunk",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("document_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["document.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "ordinal", name="uq_document_chunk_ordinal"),
    )
    op.create_index("ix_document_chunk_document_id", "document_chunk", ["document_id"], unique=False)

    op.create_table(
        "image_attachment",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("conversation_id", sa.String(length=36), nullable=True),
        sa.Column("storage_name", sa.String(length=64), nullable=False),
        sa.Column("original_filename", sa.String(length=200), nullable=False),
        sa.Column("content_type", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversation.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_name"),
    )
    op.create_index("ix_image_attachment_owner_id", "image_attachment", ["owner_id"], unique=False)
    op.create_index("ix_image_attachment_conversation_id", "image_attachment", ["conversation_id"], unique=False)


def downgrade():
    op.drop_index("ix_image_attachment_conversation_id", table_name="image_attachment")
    op.drop_index("ix_image_attachment_owner_id", table_name="image_attachment")
    op.drop_table("image_attachment")
    op.drop_index("ix_document_chunk_document_id", table_name="document_chunk")
    op.drop_table("document_chunk")
    op.drop_index("ix_document_owner_id", table_name="document")
    op.drop_table("document")
