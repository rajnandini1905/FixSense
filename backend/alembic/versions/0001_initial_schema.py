"""Initial FixSense schema (PostgreSQL / SQLAlchemy 2.x).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-31
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("MANAGER", "RESIDENT", "STAFF", name="user_role_enum", native_enum=False), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "apartment_blocks",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("floors", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("total_units", sa.Integer(), nullable=False, server_default="40"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_apartment_blocks_id", "apartment_blocks", ["id"])
    op.create_index("ix_apartment_blocks_name", "apartment_blocks", ["name"], unique=True)
    op.create_index("ix_apartment_blocks_code", "apartment_blocks", ["code"], unique=True)

    op.create_table(
        "residents",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("block_id", sa.Integer(), sa.ForeignKey("apartment_blocks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("unit_number", sa.String(length=30), nullable=False),
        sa.Column("move_in_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("block_id", "unit_number", name="uq_resident_block_unit"),
    )
    op.create_index("ix_residents_id", "residents", ["id"])
    op.create_index("ix_residents_block_id", "residents", ["block_id"])

    op.create_table(
        "maintenance_staff",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("employee_code", sa.String(length=30), nullable=False),
        sa.Column("primary_category", sa.String(length=60), nullable=False),
        sa.Column("expertise_categories", sa.JSON(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("max_active_tasks", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("shift_label", sa.String(length=40), nullable=False, server_default="Day (08:00-17:00)"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_maintenance_staff_id", "maintenance_staff", ["id"])
    op.create_index("ix_maintenance_staff_employee_code", "maintenance_staff", ["employee_code"], unique=True)
    op.create_index("ix_maintenance_staff_primary_category", "maintenance_staff", ["primary_category"])
    op.create_index("ix_maintenance_staff_is_available", "maintenance_staff", ["is_available"])

    op.create_table(
        "complaints",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("reference_code", sa.String(length=30), nullable=False),
        sa.Column("resident_id", sa.Integer(), sa.ForeignKey("residents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("block_id", sa.Integer(), sa.ForeignKey("apartment_blocks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("unit_number", sa.String(length=30), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("predicted_category", sa.String(length=60), nullable=False),
        sa.Column("final_category", sa.String(length=60), nullable=False),
        sa.Column("ml_confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("ml_model_name", sa.String(length=80), nullable=False, server_default="unknown"),
        sa.Column("ml_probabilities", sa.JSON(), nullable=True),
        sa.Column("needs_manager_review", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("urgency", sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="urgency_level_enum", native_enum=False), nullable=False),
        sa.Column("urgency_reasons", sa.JSON(), nullable=False),
        sa.Column("status", sa.Enum("SUBMITTED", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "CLOSED", name="complaint_status_enum", native_enum=False), nullable=False),
        sa.Column("assigned_staff_id", sa.Integer(), sa.ForeignKey("maintenance_staff.id", ondelete="SET NULL"), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("dispute_reason", sa.Text(), nullable=True),
        sa.Column("is_disputed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("reopen_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_complaints_id", "complaints", ["id"])
    op.create_index("ix_complaints_reference_code", "complaints", ["reference_code"], unique=True)
    op.create_index("ix_complaints_resident_id", "complaints", ["resident_id"])
    op.create_index("ix_complaints_block_id", "complaints", ["block_id"])
    op.create_index("ix_complaints_predicted_category", "complaints", ["predicted_category"])
    op.create_index("ix_complaints_final_category", "complaints", ["final_category"])
    op.create_index("ix_complaints_needs_manager_review", "complaints", ["needs_manager_review"])
    op.create_index("ix_complaints_urgency", "complaints", ["urgency"])
    op.create_index("ix_complaints_status", "complaints", ["status"])
    op.create_index("ix_complaints_assigned_staff_id", "complaints", ["assigned_staff_id"])
    op.create_index("ix_complaints_is_disputed", "complaints", ["is_disputed"])
    op.create_index("ix_complaints_created_at", "complaints", ["created_at"])
    op.create_index("ix_complaints_block_created", "complaints", ["block_id", "created_at"])
    op.create_index("ix_complaints_status_urgency", "complaints", ["status", "urgency"])

    op.create_table(
        "complaint_assignments",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("staff_id", sa.Integer(), sa.ForeignKey("maintenance_staff.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("assignment_type", sa.String(length=30), nullable=False, server_default="auto"),
        sa.Column("match_score", sa.Float(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_complaint_assignments_id", "complaint_assignments", ["id"])
    op.create_index("ix_complaint_assignments_complaint_id", "complaint_assignments", ["complaint_id"])
    op.create_index("ix_complaint_assignments_staff_id", "complaint_assignments", ["staff_id"])

    op.create_table(
        "complaint_status_history",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_status", sa.String(length=30), nullable=True),
        sa.Column("to_status", sa.String(length=30), nullable=False),
        sa.Column("changed_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_complaint_status_history_id", "complaint_status_history", ["id"])
    op.create_index("ix_complaint_status_history_complaint_id", "complaint_status_history", ["complaint_id"])
    op.create_index("ix_complaint_status_history_created_at", "complaint_status_history", ["created_at"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notification_type", sa.String(length=40), nullable=False, server_default="status_update"),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notifications_id", "notifications", ["id"])
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_is_read", "notifications", ["is_read"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("complaint_status_history")
    op.drop_table("complaint_assignments")
    op.drop_table("complaints")
    op.drop_table("maintenance_staff")
    op.drop_table("residents")
    op.drop_table("apartment_blocks")
    op.drop_table("users")
