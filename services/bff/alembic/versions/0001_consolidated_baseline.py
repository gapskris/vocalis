"""Consolidated Baseline Schema

This is a SQUASH migration that replaces the entire broken migration chain.
It creates all tables idempotently, making fresh clones work perfectly.

Revision ID: 0001_consolidated_baseline
Revises:     (none - this is the new root)
Create Date: 2026-03-28
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0001_consolidated_baseline'
down_revision: Union[str, None] = None  # Root migration
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(conn, table_name: str) -> bool:
    inspector = sa.inspect(conn)
    return table_name in inspector.get_table_names()


def _column_exists(conn, table_name: str, column_name: str) -> bool:
    inspector = sa.inspect(conn)
    if table_name not in inspector.get_table_names():
        return False
    return any(c['name'] == column_name for c in inspector.get_columns(table_name))


def upgrade() -> None:
    conn = op.get_bind()

    # ──────────────────────────────────────────────
    # 1. TENANTS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'tenants'):
        op.create_table(
            'tenants',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('name', sa.String(), nullable=False, unique=True),
            sa.Column('global_system_prompt', sa.Text(), nullable=True),
            sa.Column('daily_limit', sa.Float(), nullable=True, server_default='100.0'),
            sa.Column('human_cost_per_query', sa.Float(), nullable=True, server_default='5.25'),
            sa.Column('token_roi_multiplier', sa.Float(), nullable=True, server_default='0.002'),
            sa.Column('is_stealth', sa.Boolean(), nullable=True, server_default='true'),
            sa.Column('dashboard_api_key', sa.String(512), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )
    else:
        # Ensure new columns exist on existing installs
        for col_name, col_def in [
            ('global_system_prompt', sa.Text()),
            ('daily_limit', sa.Float()),
            ('human_cost_per_query', sa.Float()),
            ('token_roi_multiplier', sa.Float()),
            ('is_stealth', sa.Boolean()),
            ('dashboard_api_key', sa.String(512)),
        ]:
            if not _column_exists(conn, 'tenants', col_name):
                op.add_column('tenants', sa.Column(col_name, col_def, nullable=True))

    # ──────────────────────────────────────────────
    # 2. BOT_PROMPT_VERSIONS (must exist before bots — FK)
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'bot_prompt_versions'):
        op.create_table(
            'bot_prompt_versions',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=False),
            sa.Column('prompt_text', sa.Text(), nullable=False),
            sa.Column('version_label', sa.String(), nullable=True),
            sa.Column('is_published', sa.Boolean(), nullable=True, server_default='false'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 3. BOTS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'bots'):
        op.create_table(
            'bots',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('tenant_bot_index', sa.Integer(), nullable=True),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('system_prompt', sa.Text(), nullable=True),
            sa.Column('published_prompt_id', sa.Integer(), nullable=True),
            sa.Column('provider', sa.String(), nullable=True),
            sa.Column('model_name', sa.String(), nullable=True),
            sa.Column('api_key', sa.String(), nullable=True),
            sa.Column('category', sa.String(), nullable=True, server_default='general'),
            sa.Column('is_public', sa.Boolean(), nullable=True, server_default='false'),
            sa.Column('allowed_origins', sa.JSON(), nullable=True),
            sa.Column('ab_test_enabled', sa.Boolean(), nullable=True, server_default='false'),
            sa.Column('variant_a_id', sa.Integer(), nullable=True),
            sa.Column('variant_b_id', sa.Integer(), nullable=True),
            sa.Column('variant_split', sa.Float(), nullable=True, server_default='0.5'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('last_activity', sa.DateTime(), nullable=True),
            sa.UniqueConstraint('tenant_id', 'name', name='_tenant_bot_name_uc'),
        )
    else:
        # Ensure all new bot columns exist on existing installs
        bot_cols = {
            'tenant_bot_index': sa.Integer(),
            'system_prompt': sa.Text(),
            'published_prompt_id': sa.Integer(),
            'provider': sa.String(),
            'model_name': sa.String(),
            'api_key': sa.String(),
            'category': sa.String(),
            'is_public': sa.Boolean(),
            'allowed_origins': sa.JSON(),
            'ab_test_enabled': sa.Boolean(),
            'variant_a_id': sa.Integer(),
            'variant_b_id': sa.Integer(),
            'variant_split': sa.Float(),
            'last_activity': sa.DateTime(),
        }
        for col_name, col_def in bot_cols.items():
            if not _column_exists(conn, 'bots', col_name):
                op.add_column('bots', sa.Column(col_name, col_def, nullable=True))
        # Drop old vapi columns if they exist (cleanup from old migrations)
        for old_col in ['vapi_assistant_id', 'vapi_llm_url', 'vapi_api_key']:
            if _column_exists(conn, 'bots', old_col):
                op.drop_column('bots', old_col)

    # ──────────────────────────────────────────────
    # 4. USERS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'users'):
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('email', sa.String(), unique=True, nullable=False),
            sa.Column('password_hash', sa.String(), nullable=False),
            sa.Column('department', sa.String(), nullable=True),
            sa.Column('role', sa.String(), nullable=True, server_default='admin'),
            sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'),
            sa.Column('failed_login_attempts', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('lockout_until', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )
    else:
        user_cols = {
            'department': sa.String(),
            'role': sa.String(),
            'is_active': sa.Boolean(),
            'failed_login_attempts': sa.Integer(),
            'lockout_until': sa.DateTime(),
            'password_hash': sa.String(),
        }
        for col_name, col_def in user_cols.items():
            if not _column_exists(conn, 'users', col_name):
                op.add_column('users', sa.Column(col_name, col_def, nullable=True))
        # Drop legacy column if present
        if _column_exists(conn, 'users', 'hashed_password'):
            op.drop_column('users', 'hashed_password')

    # ──────────────────────────────────────────────
    # 5. CONVERSATIONS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'conversations'):
        op.create_table(
            'conversations',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False, index=True),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=False, index=True),
            sa.Column('session_id', sa.String(), nullable=True, index=True),
            sa.Column('title', sa.String(), nullable=True),
            sa.Column('sentiment', sa.String(), nullable=True),
            sa.Column('sentiment_retry_count', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('prompt_version_id', sa.Integer(), sa.ForeignKey('bot_prompt_versions.id'), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
        )
    else:
        conv_cols = {
            'session_id': sa.String(),
            'title': sa.String(),
            'sentiment': sa.String(),
            'sentiment_retry_count': sa.Integer(),
            'prompt_version_id': sa.Integer(),
            'updated_at': sa.DateTime(),
        }
        for col_name, col_def in conv_cols.items():
            if not _column_exists(conn, 'conversations', col_name):
                op.add_column('conversations', sa.Column(col_name, col_def, nullable=True))

    # ──────────────────────────────────────────────
    # 6. MESSAGES
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'messages'):
        op.create_table(
            'messages',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversations.id'), nullable=False, index=True),
            sa.Column('role', sa.String(), nullable=False, index=True),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('rag_confidence', sa.Float(), nullable=True),
            sa.Column('data_source', sa.String(), nullable=True),
            sa.Column('ttft_ms', sa.Float(), nullable=True),
            sa.Column('token_count', sa.Integer(), nullable=True),
            sa.Column('cost', sa.Numeric(10, 6), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )
    else:
        msg_cols = {
            'rag_confidence': sa.Float(),
            'data_source': sa.String(),
            'ttft_ms': sa.Float(),
            'token_count': sa.Integer(),
            'cost': sa.Numeric(10, 6),
        }
        for col_name, col_def in msg_cols.items():
            if not _column_exists(conn, 'messages', col_name):
                op.add_column('messages', sa.Column(col_name, col_def, nullable=True))
        # Drop legacy tenant_id from messages if exists
        if _column_exists(conn, 'messages', 'tenant_id'):
            try:
                op.drop_constraint('messages_tenant_id_fkey', 'messages', type_='foreignkey')
            except Exception:
                pass
            op.drop_column('messages', 'tenant_id')

    # ──────────────────────────────────────────────
    # 7. DATA_SOURCES
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'data_sources'):
        op.create_table(
            'data_sources',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=False),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('source_type', sa.String(), nullable=False),
            sa.Column('source_name', sa.String(), nullable=False),
            sa.Column('source_path', sa.Text(), nullable=True),
            sa.Column('status', sa.String(), nullable=True, server_default='pending'),
            sa.Column('task_id', sa.String(), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('uploaded_at', sa.DateTime(), nullable=True),
        )
    else:
        ds_cols = {
            'task_id': sa.String(),
            'error_message': sa.Text(),
        }
        for col_name, col_def in ds_cols.items():
            if not _column_exists(conn, 'data_sources', col_name):
                op.add_column('data_sources', sa.Column(col_name, col_def, nullable=True))

    # ──────────────────────────────────────────────
    # 8. KNOWLEDGE_CONNECTORS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'knowledge_connectors'):
        op.create_table(
            'knowledge_connectors',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=False),
            sa.Column('connector_type', sa.String(), nullable=False),
            sa.Column('source_config', sa.JSON(), nullable=False),
            sa.Column('last_sync_at', sa.DateTime(), nullable=True),
            sa.Column('last_sync_status', sa.String(), nullable=True, server_default='pending'),
            sa.Column('last_content_hash', sa.String(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 9. USER_FEEDBACK
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'user_feedback'):
        op.create_table(
            'user_feedback',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversations.id'), nullable=False),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
            sa.Column('rating', sa.Integer(), nullable=False),
            sa.Column('comment', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 10. CONVERSATION_FEEDBACK
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'conversation_feedback'):
        op.create_table(
            'conversation_feedback',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversations.id'), nullable=False),
            sa.Column('feedback_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
            sa.Column('rating', sa.Integer(), nullable=False),
            sa.Column('comment', sa.Text(), nullable=True),
            sa.Column('quality_score', sa.Float(), nullable=True),
            sa.Column('issues', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 11. CREDITS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'credits'):
        op.create_table(
            'credits',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('amount', sa.Numeric(10, 2), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 12. USAGE
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'usage'):
        op.create_table(
            'usage',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('credits_used', sa.Numeric(10, 2), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 13. USAGE_RECORDS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'usage_records'):
        op.create_table(
            'usage_records',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=True),
            sa.Column('date', sa.String(), nullable=False),
            sa.Column('amount', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 14. BOT_PERMISSIONS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'bot_permissions'):
        op.create_table(
            'bot_permissions',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('bot_id', sa.Integer(), sa.ForeignKey('bots.id'), nullable=False),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
            sa.Column('role', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 15. API_KEYS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'api_keys'):
        op.create_table(
            'api_keys',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('key_prefix', sa.String(), nullable=False),
            sa.Column('key_hash', sa.String(), nullable=False),
            sa.Column('status', sa.String(), nullable=True, server_default='active'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('last_used_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 16. PASSWORD_RESET_TOKENS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'password_reset_tokens'):
        op.create_table(
            'password_reset_tokens',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
            sa.Column('token_hash', sa.String(), nullable=False),
            sa.Column('expires_at', sa.DateTime(), nullable=False),
            sa.Column('is_used', sa.Boolean(), nullable=True, server_default='false'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 17. TENANT_TRENDS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'tenant_trends'):
        op.create_table(
            'tenant_trends',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('date', sa.String(), nullable=False),
            sa.Column('summary', sa.Text(), nullable=False),
            sa.Column('top_issues', sa.JSON(), nullable=True),
            sa.Column('gap_analysis', sa.Text(), nullable=True),
            sa.Column('source_conversation_ids', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 18. SYSTEM_AUDIT_LOGS
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'system_audit_logs'):
        op.create_table(
            'system_audit_logs',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False),
            sa.Column('action', sa.String(), nullable=False),
            sa.Column('resource_type', sa.String(), nullable=False),
            sa.Column('resource_id', sa.String(), nullable=True),
            sa.Column('audit_metadata', sa.JSON(), nullable=True),
            sa.Column('ip_address', sa.String(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
        )

    # ──────────────────────────────────────────────
    # 19. AUDIT_LEDGER
    # ──────────────────────────────────────────────
    if not _table_exists(conn, 'audit_ledger'):
        op.create_table(
            'audit_ledger',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id'), nullable=False, index=True),
            sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
            sa.Column('action', sa.String(), nullable=False, index=True),
            sa.Column('resource_type', sa.String(), nullable=True),
            sa.Column('resource_id', sa.String(), nullable=True),
            sa.Column('metadata_json', sa.JSON(), nullable=True),
            sa.Column('previous_hash', sa.String(), nullable=True),
            sa.Column('current_hash', sa.String(), nullable=False, index=True),
            sa.Column('created_at', sa.DateTime(), nullable=True, index=True),
        )

    # ──────────────────────────────────────────────
    # PERFORMANCE INDICES (from orphaned 007_ migration)
    # ──────────────────────────────────────────────
    inspector = sa.inspect(conn)
    existing_indexes = {idx['name'] for tbl in inspector.get_table_names()
                        for idx in inspector.get_indexes(tbl)}

    index_defs = [
        ('idx_messages_conversation_id', 'messages', ['conversation_id']),
        ('idx_conversations_tenant_id', 'conversations', ['tenant_id']),
        ('idx_conversations_bot_id', 'conversations', ['bot_id']),
        ('idx_conversations_session_id', 'conversations', ['session_id']),
        ('idx_usage_records_tenant_date', 'usage_records', ['tenant_id', 'date']),
    ]
    for idx_name, table, cols in index_defs:
        if idx_name not in existing_indexes and _table_exists(conn, table):
            op.create_index(idx_name, table, cols)


def downgrade() -> None:
    # Drop in reverse dependency order
    tables = [
        'audit_ledger', 'system_audit_logs', 'tenant_trends',
        'password_reset_tokens', 'api_keys', 'bot_permissions',
        'usage_records', 'usage', 'credits',
        'conversation_feedback', 'user_feedback', 'knowledge_connectors',
        'data_sources', 'messages', 'conversations',
        'users', 'bot_prompt_versions', 'bots', 'tenants',
    ]
    for table in tables:
        op.drop_table(table)
