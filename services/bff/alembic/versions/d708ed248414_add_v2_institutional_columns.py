"""add_v2_institutional_columns

Revision ID: d708ed248414
Revises: 2f7a4890dbbb
Create Date: 2026-04-27 19:18:59.352573

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd708ed248414'
down_revision: Union[str, None] = '2f7a4890dbbb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # BOTS: Add missing V2 institutional columns
    op.add_column('bots', sa.Column('v2_mode', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('bots', sa.Column('vertical', sa.String(), nullable=True, server_default='general'))
    op.add_column('bots', sa.Column('is_local_only', sa.Boolean(), nullable=True, server_default='false'))


def downgrade() -> None:
    op.drop_column('bots', 'is_local_only')
    op.drop_column('bots', 'vertical')
    op.drop_column('bots', 'v2_mode')

