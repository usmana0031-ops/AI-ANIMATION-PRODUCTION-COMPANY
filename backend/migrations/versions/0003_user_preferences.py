"""Add persistent user preferences."""
from alembic import op
import sqlalchemy as sa
revision = "0003_user_preferences"
down_revision = "0002_revoked_tokens"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("users", sa.Column("theme_preference", sa.String(20), nullable=False, server_default="dark"))
    op.add_column("users", sa.Column("default_pipeline", sa.String(30), nullable=False, server_default="anime_3d"))

def downgrade():
    op.drop_column("users", "default_pipeline")
    op.drop_column("users", "theme_preference")
