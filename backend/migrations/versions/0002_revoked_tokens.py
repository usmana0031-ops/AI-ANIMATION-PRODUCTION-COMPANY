"""Add persistent token revocation."""
from alembic import op
import sqlalchemy as sa
revision = "0002_revoked_tokens"
down_revision = "0001_phase1_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("revoked_tokens", sa.Column("jti", sa.String(64), primary_key=True), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False))

def downgrade():
    op.drop_table("revoked_tokens")
