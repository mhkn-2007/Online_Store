"""add user role, active flag and email verification flag

Revision ID: d5e8b1c4a7f9
Revises: a1d4c8e5f203
"""

import sqlalchemy as sa

from alembic import op

revision = "d5e8b1c4a7f9"
down_revision = "a1d4c8e5f203"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(30), nullable=False, server_default="customer"),
    )
    op.create_check_constraint("userrole", "users", "role IN ('customer', 'admin', 'seller')")
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "users",
        sa.Column(
            "email_verified", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "email_verified")
    op.drop_column("users", "is_active")
    op.drop_constraint("userrole", "users", type_="check")
    op.drop_column("users", "role")
