"""add report preferences

Revision ID: 450b45bda8b3
Revises: 3c1a9e7d2f40
Create Date: 2026-12-23 03:23:10.405695+00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '450b45bda8b3'
down_revision = '3c1a9e7d2f40'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'report_preferences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column(
            'default_format',
            sa.String(length=10),
            server_default='pdf',
            nullable=False,
        ),
        sa.Column('rights_framework', sa.String(length=20), nullable=True),
        sa.Column(
            'lens_priorities',
            sa.String(length=100),
            server_default='privacy,money,disputes,ownership,exit',
            nullable=False,
        ),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_report_preferences_id'), 'report_preferences', ['id'], unique=False
    )
    op.create_index(
        op.f('ix_report_preferences_user_id'),
        'report_preferences',
        ['user_id'],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_report_preferences_user_id'), table_name='report_preferences'
    )
    op.drop_index(op.f('ix_report_preferences_id'), table_name='report_preferences')
    op.drop_table('report_preferences')
