"""init schema

Revision ID: 20260221_0001
Revises: 
Create Date: 2026-02-21 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260221_0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS pgcrypto;')

    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('username', sa.String(length=80), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=10), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.CheckConstraint("role in ('admin', 'user')", name='users_role_check'),
        sa.UniqueConstraint('username', name='uq_users_username'),
    )
    op.create_index('idx_users_username', 'users', ['username'], unique=True)

    op.create_table(
        'status_options',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('key', sa.String(length=50), nullable=False),
        sa.Column('label', sa.String(length=100), nullable=False),
        sa.Column('color', sa.String(length=50), nullable=False, server_default='gray'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.UniqueConstraint('key', name='uq_status_options_key'),
    )

    op.create_table(
        'proxies',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('provider', sa.String(length=120), nullable=False),
        sa.Column('host', sa.String(length=255), nullable=False),
        sa.Column('port', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=120), nullable=True),
        sa.Column('password', sa.String(length=120), nullable=True),
        sa.Column('city', sa.String(length=120), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    op.create_table(
        'etsy_accounts',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('mail', sa.String(length=255), nullable=False),
        sa.Column('pass', sa.String(length=255), nullable=False),
        sa.Column('account_type', sa.String(length=100), nullable=True),
        sa.Column('info_acc', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('city_login', sa.String(length=120), nullable=True),
        sa.Column('two_fa', sa.String(length=255), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('status_id', sa.Integer(), sa.ForeignKey('status_options.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('assigned_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('proxy_id', sa.Integer(), sa.ForeignKey('proxies.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.UniqueConstraint('mail', name='uq_etsy_accounts_mail'),
    )

    op.create_index('idx_etsy_accounts_assigned_user_id', 'etsy_accounts', ['assigned_user_id'], unique=False)
    op.create_index('idx_etsy_accounts_status_id', 'etsy_accounts', ['status_id'], unique=False)
    op.create_index('idx_etsy_accounts_account_type', 'etsy_accounts', ['account_type'], unique=False)

    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
          NEW.updated_at = now();
          RETURN NEW;
        END;
        $$;
        """
    )

    op.execute("CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION set_updated_at();")
    op.execute("CREATE TRIGGER trg_proxies_updated_at BEFORE UPDATE ON proxies FOR EACH ROW EXECUTE FUNCTION set_updated_at();")
    op.execute("CREATE TRIGGER trg_etsy_accounts_updated_at BEFORE UPDATE ON etsy_accounts FOR EACH ROW EXECUTE FUNCTION set_updated_at();")


def downgrade() -> None:
    op.execute('DROP TRIGGER IF EXISTS trg_etsy_accounts_updated_at ON etsy_accounts;')
    op.execute('DROP TRIGGER IF EXISTS trg_proxies_updated_at ON proxies;')
    op.execute('DROP TRIGGER IF EXISTS trg_users_updated_at ON users;')

    op.drop_index('idx_etsy_accounts_account_type', table_name='etsy_accounts')
    op.drop_index('idx_etsy_accounts_status_id', table_name='etsy_accounts')
    op.drop_index('idx_etsy_accounts_assigned_user_id', table_name='etsy_accounts')
    op.drop_table('etsy_accounts')
    op.drop_table('proxies')
    op.drop_table('status_options')

    op.drop_index('idx_users_username', table_name='users')
    op.drop_table('users')

    op.execute('DROP FUNCTION IF EXISTS set_updated_at();')
