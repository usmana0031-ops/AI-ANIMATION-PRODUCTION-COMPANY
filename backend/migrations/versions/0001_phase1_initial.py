"""Initial Phase 1 schema."""
from alembic import op
import sqlalchemy as sa
revision = "0001_phase1_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users", sa.Column("id", sa.String(36), primary_key=True), sa.Column("email", sa.String(320), nullable=False), sa.Column("full_name", sa.String(120), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("projects", sa.Column("id", sa.String(36), primary_key=True), sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(120), nullable=False), sa.Column("description", sa.Text(), nullable=False, server_default=""), sa.Column("project_type", sa.String(30), nullable=False, server_default="anime_3d"), sa.Column("status", sa.String(30), nullable=False, server_default="planning"), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])
    op.create_table("episodes", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("episode_number", sa.Integer(), nullable=False), sa.Column("title", sa.String(160), nullable=False), sa.Column("status", sa.String(30), nullable=False, server_default="planning"), sa.UniqueConstraint("project_id", "episode_number", name="uq_episode_project_number"))
    op.create_index("ix_episodes_project_id", "episodes", ["project_id"])
    op.create_table("assets", sa.Column("id", sa.String(36), primary_key=True), sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("filename", sa.String(255), nullable=False), sa.Column("storage_key", sa.String(80), nullable=False, unique=True), sa.Column("mime_type", sa.String(120), nullable=False), sa.Column("size_bytes", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_assets_owner_id", "assets", ["owner_id"])
    op.create_index("ix_assets_project_id", "assets", ["project_id"])
    op.create_table("activity_logs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("event", sa.String(80), nullable=False), sa.Column("detail", sa.String(500), nullable=False, server_default=""), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_activity_logs_user_id", "activity_logs", ["user_id"])

def downgrade():
    op.drop_index("ix_activity_logs_user_id", table_name="activity_logs"); op.drop_table("activity_logs")
    op.drop_index("ix_assets_project_id", table_name="assets"); op.drop_index("ix_assets_owner_id", table_name="assets"); op.drop_table("assets")
    op.drop_index("ix_episodes_project_id", table_name="episodes"); op.drop_table("episodes")
    op.drop_index("ix_projects_owner_id", table_name="projects"); op.drop_table("projects")
    op.drop_index("ix_users_email", table_name="users"); op.drop_table("users")
