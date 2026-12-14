"""add share links and watchlist

Revision ID: 7d4e2f1a6b9c
Revises: 2b8a1c3d4e5f
Create Date: 2026-12-13 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '7d4e2f1a6b9c'
down_revision = '2b8a1c3d4e5f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'analysis_shares',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('analysis_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('token', sa.String(length=96), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('revoked_at', sa.DateTime(), nullable=True),
        sa.Column('view_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_viewed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['analysis_id'], ['analyses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('token'),
    )
    op.create_index('ix_analysis_shares_id', 'analysis_shares', ['id'], unique=False)
    op.create_index('ix_analysis_shares_analysis_id', 'analysis_shares', ['analysis_id'], unique=False)
    op.create_index('ix_analysis_shares_created_by', 'analysis_shares', ['created_by'], unique=False)
    op.create_index('ix_analysis_shares_token', 'analysis_shares', ['token'], unique=True)
    op.create_index('ix_analysis_shares_analysis_created', 'analysis_shares', ['analysis_id', 'created_at'], unique=False)

    op.create_table(
        'watched_documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=False),
        sa.Column('label', sa.String(length=255), nullable=True),
        sa.Column('check_interval_days', sa.Integer(), nullable=False, server_default='7'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('last_document_id', sa.Integer(), nullable=True),
        sa.Column('last_analysis_id', sa.Integer(), nullable=True),
        sa.Column('last_content_hash', sa.String(length=64), nullable=True),
        sa.Column('last_checked_at', sa.DateTime(), nullable=True),
        sa.Column('last_change_at', sa.DateTime(), nullable=True),
        sa.Column('last_status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['last_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['last_analysis_id'], ['analyses.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('owner_id', 'url', name='uq_watched_documents_owner_url'),
    )
    op.create_index('ix_watched_documents_id', 'watched_documents', ['id'], unique=False)
    op.create_index('ix_watched_documents_owner_id', 'watched_documents', ['owner_id'], unique=False)
    op.create_index('ix_watched_documents_owner_active', 'watched_documents', ['owner_id', 'is_active'], unique=False)
    op.create_index('ix_watched_documents_last_checked', 'watched_documents', ['last_checked_at'], unique=False)

    op.create_table(
        'watch_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('watch_id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=True),
        sa.Column('analysis_id', sa.Integer(), nullable=True),
        sa.Column('previous_analysis_id', sa.Integer(), nullable=True),
        sa.Column('change_type', sa.String(length=20), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('diff_json', sa.Text(), nullable=True),
        sa.Column('seen', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['watch_id'], ['watched_documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['analysis_id'], ['analyses.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_watch_events_id', 'watch_events', ['id'], unique=False)
    op.create_index('ix_watch_events_watch_id', 'watch_events', ['watch_id'], unique=False)
    op.create_index('ix_watch_events_watch_created', 'watch_events', ['watch_id', 'created_at'], unique=False)
    op.create_index('ix_watch_events_seen', 'watch_events', ['watch_id', 'seen'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_watch_events_seen', table_name='watch_events')
    op.drop_index('ix_watch_events_watch_created', table_name='watch_events')
    op.drop_index('ix_watch_events_watch_id', table_name='watch_events')
    op.drop_index('ix_watch_events_id', table_name='watch_events')
    op.drop_table('watch_events')

    op.drop_index('ix_watched_documents_last_checked', table_name='watched_documents')
    op.drop_index('ix_watched_documents_owner_active', table_name='watched_documents')
    op.drop_index('ix_watched_documents_owner_id', table_name='watched_documents')
    op.drop_index('ix_watched_documents_id', table_name='watched_documents')
    op.drop_table('watched_documents')

    op.drop_index('ix_analysis_shares_analysis_created', table_name='analysis_shares')
    op.drop_index('ix_analysis_shares_token', table_name='analysis_shares')
    op.drop_index('ix_analysis_shares_created_by', table_name='analysis_shares')
    op.drop_index('ix_analysis_shares_analysis_id', table_name='analysis_shares')
    op.drop_index('ix_analysis_shares_id', table_name='analysis_shares')
    op.drop_table('analysis_shares')
