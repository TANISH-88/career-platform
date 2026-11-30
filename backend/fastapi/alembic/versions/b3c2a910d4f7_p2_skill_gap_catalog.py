"""p2 skill gap catalog and workspace progress

Revision ID: b3c2a910d4f7
Revises: d4e7bfff4973
Create Date: 2026-11-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b3c2a910d4f7"
down_revision: Union[str, None] = "d4e7bfff4973"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "skill_catalog_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("source_releases", sa.JSON(), nullable=False),
        sa.Column("curation", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'retired')",
            name="ck_skill_catalog_versions_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version", name="uq_skill_catalog_versions_version"),
    )
    op.create_table(
        "career_roles",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("model_label", sa.String(length=120), nullable=False),
        sa.Column("model_class_index", sa.Integer(), nullable=False),
        sa.Column("selectable", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("display_name"),
    )
    op.create_table(
        "skills",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("stable_key", sa.String(length=160), nullable=False),
        sa.Column("canonical_name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("family", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('technical', 'professional')",
            name="ck_skills_kind",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stable_key", name="uq_skills_stable_key"),
    )
    op.create_table(
        "role_source_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("role_id", sa.String(length=64), nullable=False),
        sa.Column("source_name", sa.String(length=120), nullable=False),
        sa.Column("source_release", sa.String(length=32), nullable=False),
        sa.Column("source_code", sa.String(length=64), nullable=False),
        sa.Column("source_uri", sa.Text(), nullable=False),
        sa.Column("match_kind", sa.String(length=16), nullable=False),
        sa.Column("match_notes", sa.Text(), nullable=False),
        sa.Column("license", sa.String(length=160), nullable=False),
        sa.Column("license_url", sa.Text(), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("modifications", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "match_kind IN ('direct', 'proxy')",
            name="ck_role_source_records_match_kind",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_version_id"],
            ["skill_catalog_versions.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["career_roles.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "catalog_version_id",
            "role_id",
            name="uq_role_source_records_version_role",
        ),
    )
    op.create_index(
        "ix_role_source_records_role_id",
        "role_source_records",
        ["role_id"],
        unique=False,
    )
    op.create_table(
        "skill_source_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("skill_id", sa.String(length=36), nullable=False),
        sa.Column("source_key", sa.String(length=240), nullable=False),
        sa.Column("source_name", sa.String(length=120), nullable=False),
        sa.Column("source_release", sa.String(length=32), nullable=False),
        sa.Column("source_code", sa.String(length=120), nullable=False),
        sa.Column("source_label", sa.String(length=200), nullable=False),
        sa.Column("relation_type", sa.String(length=64), nullable=False),
        sa.Column("source_uri", sa.Text(), nullable=False),
        sa.Column("license", sa.String(length=160), nullable=False),
        sa.Column("license_url", sa.Text(), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("modifications", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["catalog_version_id"],
            ["skill_catalog_versions.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "catalog_version_id",
            "source_key",
            name="uq_skill_source_records_version_key",
        ),
        sa.UniqueConstraint(
            "catalog_version_id",
            "skill_id",
            "id",
            name="uq_skill_source_records_version_skill_id",
        ),
    )
    op.create_index(
        "ix_skill_source_records_skill_id",
        "skill_source_records",
        ["skill_id"],
        unique=False,
    )
    op.create_table(
        "role_skill_requirements",
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("role_id", sa.String(length=64), nullable=False),
        sa.Column("skill_id", sa.String(length=36), nullable=False),
        sa.Column("source_record_id", sa.String(length=36), nullable=False),
        sa.Column("raw_weight", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("weight", sa.Numeric(precision=12, scale=9), nullable=False),
        sa.Column("weight_method", sa.String(length=64), nullable=False),
        sa.Column("source_measure", sa.String(length=80), nullable=True),
        sa.Column("source_value", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("hot_technology", sa.Boolean(), nullable=False),
        sa.Column("in_demand", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "raw_weight > 0",
            name="ck_role_skill_requirements_raw_weight",
        ),
        sa.CheckConstraint(
            "weight > 0 AND weight <= 1",
            name="ck_role_skill_requirements_weight",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_version_id"],
            ["skill_catalog_versions.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["career_roles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_version_id", "role_id"],
            [
                "role_source_records.catalog_version_id",
                "role_source_records.role_id",
            ],
            ondelete="CASCADE",
            name="fk_role_skill_requirements_role_source",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_version_id", "skill_id", "source_record_id"],
            [
                "skill_source_records.catalog_version_id",
                "skill_source_records.skill_id",
                "skill_source_records.id",
            ],
            ondelete="RESTRICT",
            name="fk_role_skill_requirements_skill_source",
        ),
        sa.PrimaryKeyConstraint(
            "catalog_version_id",
            "role_id",
            "skill_id",
            name="pk_role_skill_requirements",
        ),
    )
    op.create_index(
        "ix_role_skill_requirements_role_id",
        "role_skill_requirements",
        ["role_id"],
        unique=False,
    )
    op.create_index(
        "ix_role_skill_requirements_skill_id",
        "role_skill_requirements",
        ["skill_id"],
        unique=False,
    )
    op.create_table(
        "workspace_catalog_bindings",
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["catalog_version_id"],
            ["skill_catalog_versions.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id"),
    )
    op.create_index(
        "ix_workspace_catalog_bindings_catalog_version_id",
        "workspace_catalog_bindings",
        ["catalog_version_id"],
        unique=False,
    )
    op.create_table(
        "workspace_target_roles",
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("role_id", sa.String(length=64), nullable=False),
        sa.Column("selected_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["career_roles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", "role_id"),
    )
    op.create_index(
        "ix_workspace_target_roles_role_id",
        "workspace_target_roles",
        ["role_id"],
        unique=False,
    )
    op.create_table(
        "workspace_skill_states",
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("skill_id", sa.String(length=36), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('existing', 'learning')",
            name="ck_workspace_skill_states_state",
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", "skill_id"),
    )
    op.create_index(
        "ix_workspace_skill_states_skill_id",
        "workspace_skill_states",
        ["skill_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_workspace_skill_states_skill_id", table_name="workspace_skill_states")
    op.drop_table("workspace_skill_states")
    op.drop_index("ix_workspace_target_roles_role_id", table_name="workspace_target_roles")
    op.drop_table("workspace_target_roles")
    op.drop_index(
        "ix_workspace_catalog_bindings_catalog_version_id",
        table_name="workspace_catalog_bindings",
    )
    op.drop_table("workspace_catalog_bindings")
    op.drop_index("ix_role_skill_requirements_skill_id", table_name="role_skill_requirements")
    op.drop_index("ix_role_skill_requirements_role_id", table_name="role_skill_requirements")
    op.drop_table("role_skill_requirements")
    op.drop_index("ix_skill_source_records_skill_id", table_name="skill_source_records")
    op.drop_table("skill_source_records")
    op.drop_index("ix_role_source_records_role_id", table_name="role_source_records")
    op.drop_table("role_source_records")
    op.drop_table("skills")
    op.drop_table("career_roles")
    op.drop_table("skill_catalog_versions")
