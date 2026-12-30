"""store file object keys instead of URLs

Revision ID: c3f1a9d7b2e4
Revises: 9b82f71ac258
"""

import sqlalchemy as sa

from alembic import op

revision = "c3f1a9d7b2e4"
down_revision = "9b82f71ac258"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "avatar_url",
        new_column_name="avatar_key",
        existing_type=sa.String(length=500),
        nullable=True,
    )
    op.execute("UPDATE users SET avatar_key = NULL WHERE avatar_key = ''")
    op.alter_column("product_images", "url", new_column_name="object_key")


def downgrade() -> None:
    op.alter_column("product_images", "object_key", new_column_name="url")
    op.execute("UPDATE users SET avatar_key = '' WHERE avatar_key IS NULL")
    op.alter_column(
        "users",
        "avatar_key",
        new_column_name="avatar_url",
        existing_type=sa.String(length=500),
        nullable=False,
    )
