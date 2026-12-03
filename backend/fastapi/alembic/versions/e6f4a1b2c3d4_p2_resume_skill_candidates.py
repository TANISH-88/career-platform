"""P2 resume-derived skill candidates and provenance

Revision ID: e6f4a1b2c3d4
Revises: b3c2a910d4f7
Create Date: 2026-12-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6f4a1b2c3d4"
down_revision: Union[str, None] = "b3c2a910d4f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("resume_versions") as batch_op:
        batch_op.add_column(
            sa.Column("skill_suggestions_consented_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("skill_suggestions_catalog_version_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_resume_versions_skill_suggestions_catalog_version",
            "skill_catalog_versions",
            ["skill_suggestions_catalog_version_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_unique_constraint(
            "uq_resume_versions_workspace_id",
            ["workspace_id", "id"],
        )

    with op.batch_alter_table("workspace_skill_states") as batch_op:
        batch_op.add_column(
            sa.Column(
                "provenance_kind",
                sa.String(length=24),
                server_default="manual",
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("provenance_resume_version_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_check_constraint(
            "ck_workspace_skill_states_provenance_kind",
            "provenance_kind IN ('manual', 'resume_confirmed')",
        )
        batch_op.create_foreign_key(
            "fk_workspace_skill_states_provenance_resume_version",
            "resume_versions",
            ["provenance_resume_version_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_index(
        "ix_workspace_skill_states_provenance_resume_version_id",
        "workspace_skill_states",
        ["provenance_resume_version_id"],
        unique=False,
    )

    op.create_table(
        "skill_aliases",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("skill_id", sa.String(length=36), nullable=False),
        sa.Column("source_record_id", sa.String(length=36), nullable=False),
        sa.Column("locale", sa.String(length=16), nullable=False),
        sa.Column("alias", sa.String(length=200), nullable=False),
        sa.Column("normalized_alias", sa.String(length=240), nullable=False),
        sa.Column("alias_kind", sa.String(length=16), nullable=False),
        sa.Column("normalization_notes", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "alias_kind IN ('canonical', 'source', 'curated')",
            name="ck_skill_aliases_kind",
        ),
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
        sa.ForeignKeyConstraint(
            ["catalog_version_id", "skill_id", "source_record_id"],
            [
                "skill_source_records.catalog_version_id",
                "skill_source_records.skill_id",
                "skill_source_records.id",
            ],
            ondelete="CASCADE",
            name="fk_skill_aliases_source_record",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "catalog_version_id",
            "locale",
            "normalized_alias",
            name="uq_skill_aliases_version_locale_alias",
        ),
    )
    op.create_index(
        "ix_skill_aliases_catalog_version_id_skill_id",
        "skill_aliases",
        ["catalog_version_id", "skill_id"],
        unique=False,
    )

    op.create_table(
        "resume_skill_candidates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("resume_version_id", sa.String(length=36), nullable=False),
        sa.Column("catalog_version_id", sa.String(length=36), nullable=False),
        sa.Column("skill_id", sa.String(length=36), nullable=False),
        sa.Column("matcher_version", sa.String(length=32), nullable=False),
        sa.Column("match_method", sa.String(length=16), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("confirmed_state", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "match_method IN ('canonical', 'source', 'curated')",
            name="ck_resume_skill_candidates_match_method",
        ),
        sa.CheckConstraint(
            "decision IN ('pending', 'confirmed', 'dismissed')",
            name="ck_resume_skill_candidates_decision",
        ),
        sa.CheckConstraint(
            "confirmed_state IS NULL OR confirmed_state IN ('existing', 'learning')",
            name="ck_resume_skill_candidates_confirmed_state",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_version_id"],
            ["skill_catalog_versions.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id", "resume_version_id"],
            ["resume_versions.workspace_id", "resume_versions.id"],
            ondelete="CASCADE",
            name="fk_resume_skill_candidates_resume_version",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "resume_version_id",
            "skill_id",
            name="uq_resume_skill_candidates_version_skill",
        ),
    )
    op.create_index(
        "ix_resume_skill_candidates_workspace_id_resume_version_id",
        "resume_skill_candidates",
        ["workspace_id", "resume_version_id"],
        unique=False,
    )
    op.create_index(
        "ix_resume_skill_candidates_workspace_id_decision",
        "resume_skill_candidates",
        ["workspace_id", "decision"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_resume_skill_candidates_workspace_id_decision",
        table_name="resume_skill_candidates",
    )
    op.drop_index(
        "ix_resume_skill_candidates_workspace_id_resume_version_id",
        table_name="resume_skill_candidates",
    )
    op.drop_table("resume_skill_candidates")
    op.drop_index("ix_skill_aliases_catalog_version_id_skill_id", table_name="skill_aliases")
    op.drop_table("skill_aliases")
    op.drop_index(
        "ix_workspace_skill_states_provenance_resume_version_id",
        table_name="workspace_skill_states",
    )
    with op.batch_alter_table("workspace_skill_states") as batch_op:
        batch_op.drop_constraint(
            "fk_workspace_skill_states_provenance_resume_version",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "ck_workspace_skill_states_provenance_kind",
            type_="check",
        )
        batch_op.drop_column("provenance_resume_version_id")
        batch_op.drop_column("provenance_kind")
    with op.batch_alter_table("resume_versions") as batch_op:
        batch_op.drop_constraint("uq_resume_versions_workspace_id", type_="unique")
        batch_op.drop_constraint(
            "fk_resume_versions_skill_suggestions_catalog_version",
            type_="foreignkey",
        )
        batch_op.drop_column("skill_suggestions_catalog_version_id")
        batch_op.drop_column("skill_suggestions_consented_at")
