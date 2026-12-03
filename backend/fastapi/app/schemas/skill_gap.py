from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class CatalogSourceRelease(BaseModel):
    source_name: str
    release: str
    release_date: str
    source_uri: str
    license: str
    license_url: str
    attribution: str
    trademark_notice: str | None = None


class CatalogSkillSource(BaseModel):
    source_name: str
    source_release: str
    source_code: str
    source_label: str
    relation_type: str
    source_uri: str
    license: str
    license_url: str
    attribution: str
    modifications: str


class CatalogSkill(BaseModel):
    id: str
    stable_key: str
    name: str
    description: str
    family: str
    kind: Literal["technical", "professional"]
    sources: list[CatalogSkillSource]


class SkillCatalogResponse(BaseModel):
    version: str
    source_releases: list[CatalogSourceRelease]
    curation: dict
    skills: list[CatalogSkill]


class CareerRoleSource(BaseModel):
    source_name: str
    source_release: str
    source_code: str
    source_uri: str
    match_kind: Literal["direct", "proxy"]
    match_notes: str
    license: str
    license_url: str
    attribution: str
    modifications: str


class CareerRoleItem(BaseModel):
    id: str
    display_name: str
    source: CareerRoleSource


class CareerRolesResponse(BaseModel):
    catalog_version: str
    roles: list[CareerRoleItem]


class RoleSkillItem(CatalogSkill):
    weight: float
    raw_weight: float
    weight_method: str
    source_measure: str | None = None
    source_value: float | None = None
    hot_technology: bool
    in_demand: bool


class CareerRoleSkillsResponse(BaseModel):
    catalog_version: str
    role: CareerRoleItem
    skills: list[RoleSkillItem]


class CareerRoleSelectionRequest(BaseModel):
    role_ids: list[str] = Field(max_length=16)

    @field_validator("role_ids")
    @classmethod
    def role_ids_must_be_unique(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("role_ids must not contain duplicates")
        return value


class WorkspaceCareerRolesResponse(BaseModel):
    catalog_version: str
    roles: list[CareerRoleItem]


class WorkspaceSkillStateRequest(BaseModel):
    state: Literal["existing", "learning"]


class WorkspaceSkillItem(BaseModel):
    id: str
    stable_key: str
    name: str
    description: str
    family: str
    kind: Literal["technical", "professional"]
    state: Literal["existing", "learning"]


class WorkspaceSkillsResponse(BaseModel):
    catalog_version: str
    skills: list[WorkspaceSkillItem]


class ResumeSkillCandidateDecisionRequest(BaseModel):
    state: Literal["existing", "learning"]


class ResumeSkillCandidateItem(BaseModel):
    id: str
    workspace_id: str
    resume_version_id: str
    resume_version_number: int
    skill_id: str
    stable_key: str
    name: str
    description: str
    family: str
    kind: Literal["technical", "professional"]
    matcher_version: str
    match_method: Literal["canonical", "source", "curated"]
    decision: Literal["pending", "confirmed", "dismissed"]
    confirmed_state: Literal["existing", "learning"] | None
    created_at: datetime
    decided_at: datetime | None


class SkillGapCounts(BaseModel):
    existing: int
    learning: int
    missing: int
    total: int


class SkillGapWeights(BaseModel):
    existing: float
    learning: float
    missing: float
    total: float


class SkillGapResponse(BaseModel):
    catalog_version: str
    role: CareerRoleItem
    counts: SkillGapCounts
    weights: SkillGapWeights
    weighted_coverage_pct: float
    weighted_learning_pct: float
    weighted_missing_pct: float
    existing: list[RoleSkillItem]
    learning: list[RoleSkillItem]
    missing: list[RoleSkillItem]
