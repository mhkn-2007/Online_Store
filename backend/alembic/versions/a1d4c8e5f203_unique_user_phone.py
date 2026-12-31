"""make users.phone unique

Revision ID: a1d4c8e5f203
Revises: c3f1a9d7b2e4
"""

from alembic import op

revision = "a1d4c8e5f203"
down_revision = "c3f1a9d7b2e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_users_phone", "users", ["phone"])


def downgrade() -> None:
    op.drop_constraint("uq_users_phone", "users", type_="unique")
