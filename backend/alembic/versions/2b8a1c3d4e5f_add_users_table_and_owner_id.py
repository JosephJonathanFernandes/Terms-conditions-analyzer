"""add users table and owner_id

Revision ID: 2b8a1c3d4e5f
Revises: 9edafba1f705
Create Date: 2026-12-03 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2b8a1c3d4e5f'
down_revision = '9edafba1f705'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=100), nullable=True),
        sa.Column('hashed_password', sa.String(length=255), nullable=True),
        sa.Column('oauth_provider', sa.String(length=50), nullable=True),
        sa.Column('oauth_id', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('is_superuser', sa.Boolean(), nullable=True),
        sa.Column('role', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_oauth_id', 'users', ['oauth_id'], unique=True)
    op.create_index('ix_users_username', 'users', ['username'], unique=True)

    # Add owner_id to documents table
    with op.batch_alter_table('documents') as batch_op:
        batch_op.add_column(sa.Column('owner_id', sa.Integer(), nullable=True))
        batch_op.create_index('ix_documents_owner_id', ['owner_id'])
        batch_op.create_foreign_key('fk_documents_owner_id', 'users', ['owner_id'], ['id'])

    # Add owner_id to analyses table
    with op.batch_alter_table('analyses') as batch_op:
        batch_op.add_column(sa.Column('owner_id', sa.Integer(), nullable=True))
        batch_op.create_index('ix_analyses_owner_id', ['owner_id'])
        batch_op.create_foreign_key('fk_analyses_owner_id', 'users', ['owner_id'], ['id'])


def downgrade() -> None:
    # Remove owner_id from analyses table
    with op.batch_alter_table('analyses') as batch_op:
        batch_op.drop_constraint('fk_analyses_owner_id', type_='foreignkey')
        batch_op.drop_index('ix_analyses_owner_id')
        batch_op.drop_column('owner_id')

    # Remove owner_id from documents table
    with op.batch_alter_table('documents') as batch_op:
        batch_op.drop_constraint('fk_documents_owner_id', type_='foreignkey')
        batch_op.drop_index('ix_documents_owner_id')
        batch_op.drop_column('owner_id')

    # Drop users table
    op.drop_index('ix_users_oauth_id', table_name='users')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_index('ix_users_username', table_name='users')
    op.drop_table('users')
