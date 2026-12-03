import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    workspaces: Mapped[list["Workspace"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    jti_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("refresh_tokens.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="workspaces")
    skill_profiles: Mapped[list["SkillProfile"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    resume_versions: Mapped[list["ResumeVersion"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    skill_catalog_binding: Mapped["WorkspaceCatalogBinding | None"] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    target_career_roles: Mapped[list["WorkspaceTargetRole"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    skill_states: Mapped[list["WorkspaceSkillState"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SkillProfile(Base):
    __tablename__ = "skill_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    values: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="skill_profiles")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="skill_profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    predicted_role: Mapped[str] = mapped_column(String(120), nullable=False)
    top_k: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="predictions")
    skill_profile: Mapped["SkillProfile"] = relationship(back_populates="predictions")


class ResumeVersion(Base):
    """Derived-only resume analysis snapshot and optional local-match consent (CP21/P2).

    Privacy invariant: NEVER stores raw resume file bytes, filenames, or extracted plaintext.
    Stores derived estimates, prediction output, and optional skill-matching consent metadata.
    Matched skill candidates are persisted separately by stable catalog ID.
    """

    __tablename__ = "resume_versions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "version_number", name="uq_resume_versions_workspace_version"),
        UniqueConstraint("workspace_id", "id", name="uq_resume_versions_workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parsed_skills: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    predicted_role: Mapped[str] = mapped_column(String(120), nullable=False)
    top_k: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    parser_model: Mapped[str] = mapped_column(String(64), nullable=False)
    skill_suggestions_consented_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    skill_suggestions_catalog_version_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="resume_versions")


class SkillCatalogVersion(Base):
    __tablename__ = "skill_catalog_versions"
    __table_args__ = (
        UniqueConstraint("version", name="uq_skill_catalog_versions_version"),
        CheckConstraint(
            "status IN ('draft', 'published', 'retired')",
            name="ck_skill_catalog_versions_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    source_releases: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    curation: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CareerRole(Base):
    __tablename__ = "career_roles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    model_label: Mapped[str] = mapped_column(String(120), nullable=False)
    model_class_index: Mapped[int] = mapped_column(Integer, nullable=False)
    selectable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (
        UniqueConstraint("stable_key", name="uq_skills_stable_key"),
        CheckConstraint(
            "kind IN ('technical', 'professional')",
            name="ck_skills_kind",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    stable_key: Mapped[str] = mapped_column(String(160), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    family: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RoleSourceRecord(Base):
    __tablename__ = "role_source_records"
    __table_args__ = (
        UniqueConstraint(
            "catalog_version_id",
            "role_id",
            name="uq_role_source_records_version_role",
        ),
        CheckConstraint(
            "match_kind IN ('direct', 'proxy')",
            name="ck_role_source_records_match_kind",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_release: Mapped[str] = mapped_column(String(32), nullable=False)
    source_code: Mapped[str] = mapped_column(String(64), nullable=False)
    source_uri: Mapped[str] = mapped_column(Text, nullable=False)
    match_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    match_notes: Mapped[str] = mapped_column(Text, nullable=False)
    license: Mapped[str] = mapped_column(String(160), nullable=False)
    license_url: Mapped[str] = mapped_column(Text, nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    modifications: Mapped[str] = mapped_column(Text, nullable=False)


class SkillSourceRecord(Base):
    __tablename__ = "skill_source_records"
    __table_args__ = (
        UniqueConstraint(
            "catalog_version_id",
            "source_key",
            name="uq_skill_source_records_version_key",
        ),
        UniqueConstraint(
            "catalog_version_id",
            "skill_id",
            "id",
            name="uq_skill_source_records_version_skill_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    source_key: Mapped[str] = mapped_column(String(240), nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_release: Mapped[str] = mapped_column(String(32), nullable=False)
    source_code: Mapped[str] = mapped_column(String(120), nullable=False)
    source_label: Mapped[str] = mapped_column(String(200), nullable=False)
    relation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_uri: Mapped[str] = mapped_column(Text, nullable=False)
    license: Mapped[str] = mapped_column(String(160), nullable=False)
    license_url: Mapped[str] = mapped_column(Text, nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    modifications: Mapped[str] = mapped_column(Text, nullable=False)


class SkillAlias(Base):
    __tablename__ = "skill_aliases"
    __table_args__ = (
        Index(
            "ix_skill_aliases_catalog_version_id_skill_id",
            "catalog_version_id",
            "skill_id",
        ),
        UniqueConstraint(
            "catalog_version_id",
            "locale",
            "normalized_alias",
            name="uq_skill_aliases_version_locale_alias",
        ),
        ForeignKeyConstraint(
            ["catalog_version_id", "skill_id", "source_record_id"],
            [
                "skill_source_records.catalog_version_id",
                "skill_source_records.skill_id",
                "skill_source_records.id",
            ],
            ondelete="CASCADE",
            name="fk_skill_aliases_source_record",
        ),
        CheckConstraint(
            "alias_kind IN ('canonical', 'source', 'curated')",
            name="ck_skill_aliases_kind",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    locale: Mapped[str] = mapped_column(String(16), nullable=False)
    alias: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_alias: Mapped[str] = mapped_column(String(240), nullable=False)
    alias_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    normalization_notes: Mapped[str] = mapped_column(Text, nullable=False)


class RoleSkillRequirement(Base):
    __tablename__ = "role_skill_requirements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["catalog_version_id", "role_id"],
            ["role_source_records.catalog_version_id", "role_source_records.role_id"],
            ondelete="CASCADE",
            name="fk_role_skill_requirements_role_source",
        ),
        ForeignKeyConstraint(
            ["catalog_version_id", "skill_id", "source_record_id"],
            [
                "skill_source_records.catalog_version_id",
                "skill_source_records.skill_id",
                "skill_source_records.id",
            ],
            ondelete="RESTRICT",
            name="fk_role_skill_requirements_skill_source",
        ),
        CheckConstraint("weight > 0 AND weight <= 1", name="ck_role_skill_requirements_weight"),
        CheckConstraint("raw_weight > 0", name="ck_role_skill_requirements_raw_weight"),
    )

    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        primary_key=True,
    )
    skill_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        primary_key=True,
    )
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    raw_weight: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(12, 9), nullable=False)
    weight_method: Mapped[str] = mapped_column(String(64), nullable=False)
    source_measure: Mapped[str | None] = mapped_column(String(80), nullable=True)
    source_value: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    hot_technology: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    in_demand: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class WorkspaceCatalogBinding(Base):
    __tablename__ = "workspace_catalog_bindings"

    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="skill_catalog_binding")


class WorkspaceTargetRole(Base):
    __tablename__ = "workspace_target_roles"

    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        primary_key=True,
    )
    selected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="target_career_roles")


class WorkspaceSkillState(Base):
    __tablename__ = "workspace_skill_states"
    __table_args__ = (
        CheckConstraint(
            "state IN ('existing', 'learning')",
            name="ck_workspace_skill_states_state",
        ),
        CheckConstraint(
            "provenance_kind IN ('manual', 'resume_confirmed')",
            name="ck_workspace_skill_states_provenance_kind",
        ),
    )

    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    skill_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    provenance_kind: Mapped[str] = mapped_column(
        String(24), default="manual", server_default="manual", nullable=False
    )
    provenance_resume_version_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("resume_versions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="skill_states")


class ResumeSkillCandidate(Base):
    __tablename__ = "resume_skill_candidates"
    __table_args__ = (
        Index(
            "ix_resume_skill_candidates_workspace_id_resume_version_id",
            "workspace_id",
            "resume_version_id",
        ),
        Index(
            "ix_resume_skill_candidates_workspace_id_decision",
            "workspace_id",
            "decision",
        ),
        UniqueConstraint(
            "resume_version_id",
            "skill_id",
            name="uq_resume_skill_candidates_version_skill",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "resume_version_id"],
            ["resume_versions.workspace_id", "resume_versions.id"],
            ondelete="CASCADE",
            name="fk_resume_skill_candidates_resume_version",
        ),
        CheckConstraint(
            "match_method IN ('canonical', 'source', 'curated')",
            name="ck_resume_skill_candidates_match_method",
        ),
        CheckConstraint(
            "decision IN ('pending', 'confirmed', 'dismissed')",
            name="ck_resume_skill_candidates_decision",
        ),
        CheckConstraint(
            "confirmed_state IS NULL OR confirmed_state IN ('existing', 'learning')",
            name="ck_resume_skill_candidates_confirmed_state",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    resume_version_id: Mapped[str] = mapped_column(String(36), nullable=False)
    catalog_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skill_catalog_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    skill_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
    )
    matcher_version: Mapped[str] = mapped_column(String(32), nullable=False)
    match_method: Mapped[str] = mapped_column(String(16), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    confirmed_state: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
