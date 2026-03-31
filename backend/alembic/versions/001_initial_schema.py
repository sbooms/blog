"""Initial schema - 8 tables

Revision ID: 001_initial
Revises:
Create Date: 2026-03-22
"""

from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_login", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )

    op.create_table(
        "collected_data",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_type", sa.String(20), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("raw_content", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_collected_data_status", "collected_data", ["status"])
    op.create_index("ix_collected_data_source_type", "collected_data", ["source_type"])
    op.create_index("ix_collected_data_created_at", "collected_data", ["created_at"])
    op.create_index("ix_collected_data_status_created_at", "collected_data", ["status", "created_at"])

    op.create_table(
        "processed_data",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("collected_data_id", sa.Integer(), sa.ForeignKey("collected_data.id", ondelete="CASCADE"), nullable=False),
        sa.Column("draft_content", sa.Text(), nullable=False),
        sa.Column("processing_mode", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_processed_data_collected_data_id", "processed_data", ["collected_data_id"])
    op.create_index("ix_processed_data_status", "processed_data", ["status"])
    op.create_index("ix_processed_data_status_created_at", "processed_data", ["status", "created_at"])

    op.create_table(
        "final_output",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("processed_data_id", sa.Integer(), sa.ForeignKey("processed_data.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform", sa.String(10), nullable=False),
        sa.Column("final_content", sa.Text(), nullable=False),
        sa.Column("format", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_final_output_processed_data_id", "final_output", ["processed_data_id"])
    op.create_index("ix_final_output_status", "final_output", ["status"])
    op.create_index("ix_final_output_status_created_at", "final_output", ["status", "created_at"])

    op.create_table(
        "prompt_templates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("template_text", sa.Text(), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_prompt_templates_name"),
    )
    op.create_index("ix_prompt_templates_category", "prompt_templates", ["category"])

    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key", name="uq_system_settings_key"),
    )

    op.create_table(
        "schedule_config",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("task_type", sa.String(50), nullable=False),
        sa.Column("cron_expression", sa.String(50), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_run", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_type", name="uq_schedule_config_task_type"),
    )

    op.create_table(
        "login_attempts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("ip_address", sa.String(45), nullable=False),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_login_attempts_username_attempted_at", "login_attempts", ["username", "attempted_at"])
    op.create_index("ix_login_attempts_ip_address_attempted_at", "login_attempts", ["ip_address", "attempted_at"])


def downgrade() -> None:
    op.drop_table("login_attempts")
    op.drop_table("schedule_config")
    op.drop_table("system_settings")
    op.drop_table("prompt_templates")
    op.drop_table("final_output")
    op.drop_table("processed_data")
    op.drop_table("collected_data")
    op.drop_table("users")
