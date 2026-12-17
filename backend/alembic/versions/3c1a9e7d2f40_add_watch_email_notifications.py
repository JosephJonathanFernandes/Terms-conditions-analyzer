"""add watch email notification preference

Revision ID: 3c1a9e7d2f40
Revises: 7d4e2f1a6b9c
Create Date: 2026-12-16 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "3c1a9e7d2f40"
down_revision = "7d4e2f1a6b9c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "watch_email_notifications",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("watch_email_notifications")
