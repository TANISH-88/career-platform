from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    CareerRole,
    RoleSkillRequirement,
    RoleSourceRecord,
    Skill,
    SkillCatalogVersion,
    SkillSourceRecord,
    WorkspaceCatalogBinding,
    WorkspaceSkillState,
    WorkspaceTargetRole,
)
from app.services.skill_catalog_seed import _version_key
from app.services.workspace_service import get_workspace_for_user


class CatalogVersionNotFoundError(Exception):
    """Raised when a requested catalog release does not exist or is not published."""


class CareerRoleNotFoundError(Exception):
    """Raised when a role is not present in the workspace's pinned catalog."""


class InvalidCareerRoleSelectionError(Exception):
    """Raised when a role selection contains unsupported IDs."""


class SkillNotFoundError(Exception):
    """Raised when a skill is not part of the workspace's pinned catalog."""


class CareerRoleNotSelectedError(Exception):
    """Raised when a skill gap is requested for a role not selected by the workspace."""


class CatalogIntegrityError(Exception):
    """Raised when persisted catalog weights or references violate published invariants."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_catalog_version(db: Session, requested_version: str = "current") -> SkillCatalogVersion:
    if requested_version == "current":
        return get_current_catalog_version(db)
    version = db.scalar(
        select(SkillCatalogVersion).where(
            SkillCatalogVersion.version == requested_version,
            SkillCatalogVersion.status == "published",
        )
    )
    if version is None:
        raise CatalogVersionNotFoundError(f"Published catalog version {requested_version} was not found")
    return version


def get_current_catalog_version(db: Session) -> SkillCatalogVersion:
    versions = list(
        db.scalars(
            select(SkillCatalogVersion).where(SkillCatalogVersion.status == "published")
        ).all()
    )
    if not versions:
        raise CatalogVersionNotFoundError("No published skill catalog version is available")
    return max(versions, key=lambda version: _version_key(version.version))


def _role_item(role: CareerRole, source: RoleSourceRecord) -> dict:
    return {
        "id": role.id,
        "display_name": role.display_name,
        "source": {
            "source_name": source.source_name,
            "source_release": source.source_release,
            "source_code": source.source_code,
            "source_uri": source.source_uri,
            "match_kind": source.match_kind,
            "match_notes": source.match_notes,
            "license": source.license,
            "license_url": source.license_url,
            "attribution": source.attribution,
            "modifications": source.modifications,
        },
    }


def _skill_source_item(source: SkillSourceRecord) -> dict:
    return {
        "source_name": source.source_name,
        "source_release": source.source_release,
        "source_code": source.source_code,
        "source_label": source.source_label,
        "relation_type": source.relation_type,
        "source_uri": source.source_uri,
        "license": source.license,
        "license_url": source.license_url,
        "attribution": source.attribution,
        "modifications": source.modifications,
    }


def _catalog_skill_item(skill: Skill, sources: list[SkillSourceRecord]) -> dict:
    return {
        "id": skill.id,
        "stable_key": skill.stable_key,
        "name": skill.canonical_name,
        "description": skill.description,
        "family": skill.family,
        "kind": skill.kind,
        "sources": [_skill_source_item(source) for source in sources],
    }


def list_career_roles(db: Session, requested_version: str = "current") -> dict:
    version = get_catalog_version(db, requested_version)
    records = db.execute(
        select(CareerRole, RoleSourceRecord)
        .join(RoleSourceRecord, RoleSourceRecord.role_id == CareerRole.id)
        .where(
            RoleSourceRecord.catalog_version_id == version.id,
            CareerRole.selectable.is_(True),
        )
        .order_by(CareerRole.display_name)
    ).all()
    return {
        "catalog_version": version.version,
        "roles": [_role_item(role, source) for role, source in records],
    }


def get_skill_catalog(db: Session, requested_version: str = "current") -> dict:
    version = get_catalog_version(db, requested_version)
    rows = db.execute(
        select(Skill, SkillSourceRecord)
        .join(SkillSourceRecord, SkillSourceRecord.skill_id == Skill.id)
        .where(
            SkillSourceRecord.catalog_version_id == version.id,
            Skill.active.is_(True),
        )
        .order_by(Skill.canonical_name, SkillSourceRecord.source_name, SkillSourceRecord.source_code)
    ).all()
    grouped: dict[str, tuple[Skill, list[SkillSourceRecord]]] = {}
    for skill, source in rows:
        grouped.setdefault(skill.id, (skill, []))[1].append(source)
    return {
        "version": version.version,
        "source_releases": version.source_releases,
        "curation": version.curation,
        "skills": [
            _catalog_skill_item(skill, sources)
            for skill, sources in grouped.values()
        ],
    }


def _role_for_version(
    db: Session,
    role_id: str,
    catalog_version_id: str,
) -> tuple[CareerRole, RoleSourceRecord]:
    result = db.execute(
        select(CareerRole, RoleSourceRecord)
        .join(RoleSourceRecord, RoleSourceRecord.role_id == CareerRole.id)
        .where(
            CareerRole.id == role_id,
            RoleSourceRecord.catalog_version_id == catalog_version_id,
            CareerRole.selectable.is_(True),
        )
    ).first()
    if result is None:
        raise CareerRoleNotFoundError(f"Career role {role_id} was not found in the selected catalog")
    return result


def get_career_role_skills(db: Session, role_id: str, requested_version: str = "current") -> dict:
    version = get_catalog_version(db, requested_version)
    role, role_source = _role_for_version(db, role_id, version.id)
    rows = db.execute(
        select(RoleSkillRequirement, Skill, SkillSourceRecord)
        .join(Skill, Skill.id == RoleSkillRequirement.skill_id)
        .join(SkillSourceRecord, SkillSourceRecord.id == RoleSkillRequirement.source_record_id)
        .where(
            RoleSkillRequirement.catalog_version_id == version.id,
            RoleSkillRequirement.role_id == role_id,
        )
        .order_by(Skill.kind, Skill.canonical_name)
    ).all()
    if not rows:
        raise CatalogIntegrityError(f"Published role {role_id} has no skill requirements")
    return {
        "catalog_version": version.version,
        "role": _role_item(role, role_source),
        "skills": [
            {
                **_catalog_skill_item(skill, [source]),
                "weight": float(requirement.weight),
                "raw_weight": float(requirement.raw_weight),
                "weight_method": requirement.weight_method,
                "source_measure": requirement.source_measure,
                "source_value": (
                    float(requirement.source_value)
                    if requirement.source_value is not None
                    else None
                ),
                "hot_technology": requirement.hot_technology,
                "in_demand": requirement.in_demand,
            }
            for requirement, skill, source in rows
        ],
    }


def _workspace_catalog_version(
    db: Session,
    workspace_id: str,
    user_id: str,
) -> tuple[SkillCatalogVersion, str]:
    workspace = get_workspace_for_user(db, workspace_id=workspace_id, user_id=user_id)
    binding = db.get(WorkspaceCatalogBinding, workspace.id)
    if binding is not None:
        version = db.get(SkillCatalogVersion, binding.catalog_version_id)
        if version is None:
            raise CatalogIntegrityError(
                f"Workspace {workspace.id} has a catalog binding to a missing version"
            )
        return version, workspace.id

    version = get_current_catalog_version(db)
    binding = WorkspaceCatalogBinding(
        workspace_id=workspace.id,
        catalog_version_id=version.id,
    )
    db.add(binding)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        binding = db.get(WorkspaceCatalogBinding, workspace.id)
        if binding is None:
            raise
        version = db.get(SkillCatalogVersion, binding.catalog_version_id)
        if version is None:
            raise CatalogIntegrityError(
                f"Workspace {workspace.id} has a catalog binding to a missing version"
            )
    return version, workspace.id


def get_workspace_career_roles(db: Session, workspace_id: str, user_id: str) -> dict:
    version, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    records = db.execute(
        select(CareerRole, RoleSourceRecord)
        .join(RoleSourceRecord, RoleSourceRecord.role_id == CareerRole.id)
        .join(
            WorkspaceTargetRole,
            WorkspaceTargetRole.role_id == CareerRole.id,
        )
        .where(
            WorkspaceTargetRole.workspace_id == owned_workspace_id,
            RoleSourceRecord.catalog_version_id == version.id,
        )
        .order_by(CareerRole.display_name)
    ).all()
    return {
        "catalog_version": version.version,
        "roles": [_role_item(role, source) for role, source in records],
    }


def replace_workspace_career_roles(
    db: Session,
    workspace_id: str,
    user_id: str,
    role_ids: list[str],
) -> dict:
    version, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    valid_role_ids = set(
        db.scalars(
            select(RoleSourceRecord.role_id)
            .join(CareerRole, CareerRole.id == RoleSourceRecord.role_id)
            .where(
                RoleSourceRecord.catalog_version_id == version.id,
                CareerRole.selectable.is_(True),
            )
        ).all()
    )
    invalid_role_ids = set(role_ids) - valid_role_ids
    if invalid_role_ids:
        raise InvalidCareerRoleSelectionError(
            f"Unsupported career role IDs: {', '.join(sorted(invalid_role_ids))}"
        )

    existing_rows = list(
        db.scalars(
            select(WorkspaceTargetRole).where(
                WorkspaceTargetRole.workspace_id == owned_workspace_id
            )
        ).all()
    )
    existing_ids = {row.role_id for row in existing_rows}
    requested_ids = set(role_ids)
    for row in existing_rows:
        if row.role_id not in requested_ids:
            db.delete(row)
    for role_id in sorted(requested_ids - existing_ids):
        db.add(WorkspaceTargetRole(workspace_id=owned_workspace_id, role_id=role_id))
    db.commit()
    return get_workspace_career_roles(db, workspace_id, user_id)


def get_workspace_skills(db: Session, workspace_id: str, user_id: str) -> dict:
    version, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    catalog_skill_ids = select(SkillSourceRecord.skill_id).where(
        SkillSourceRecord.catalog_version_id == version.id
    )
    rows = db.execute(
        select(WorkspaceSkillState, Skill)
        .join(Skill, Skill.id == WorkspaceSkillState.skill_id)
        .where(
            WorkspaceSkillState.workspace_id == owned_workspace_id,
            Skill.id.in_(catalog_skill_ids),
            Skill.active.is_(True),
        )
        .order_by(Skill.canonical_name)
    ).all()
    return {
        "catalog_version": version.version,
        "skills": [
            {
                "id": skill.id,
                "stable_key": skill.stable_key,
                "name": skill.canonical_name,
                "description": skill.description,
                "family": skill.family,
                "kind": skill.kind,
                "state": state.state,
            }
            for state, skill in rows
        ],
    }


def set_workspace_skill_state(
    db: Session,
    workspace_id: str,
    user_id: str,
    skill_id: str,
    state: str,
) -> dict:
    version, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    skill = db.scalar(
        select(Skill)
        .join(SkillSourceRecord, SkillSourceRecord.skill_id == Skill.id)
        .where(
            Skill.id == skill_id,
            SkillSourceRecord.catalog_version_id == version.id,
            Skill.active.is_(True),
        )
    )
    if skill is None:
        raise SkillNotFoundError(f"Skill {skill_id} was not found in the workspace's catalog")

    skill_state = db.get(WorkspaceSkillState, (owned_workspace_id, skill.id))
    if skill_state is None:
        skill_state = WorkspaceSkillState(
            workspace_id=owned_workspace_id,
            skill_id=skill.id,
            state=state,
        )
        db.add(skill_state)
    else:
        skill_state.state = state
        skill_state.updated_at = _utcnow()
    db.commit()
    return {
        "id": skill.id,
        "stable_key": skill.stable_key,
        "name": skill.canonical_name,
        "description": skill.description,
        "family": skill.family,
        "kind": skill.kind,
        "state": skill_state.state,
    }


def delete_workspace_skill_state(
    db: Session,
    workspace_id: str,
    user_id: str,
    skill_id: str,
) -> None:
    _, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    state = db.get(WorkspaceSkillState, (owned_workspace_id, skill_id))
    if state is not None:
        db.delete(state)
        db.commit()


def _role_skill_item(
    requirement: RoleSkillRequirement,
    skill: Skill,
    source: SkillSourceRecord,
) -> dict:
    return {
        **_catalog_skill_item(skill, [source]),
        "weight": float(requirement.weight),
        "raw_weight": float(requirement.raw_weight),
        "weight_method": requirement.weight_method,
        "source_measure": requirement.source_measure,
        "source_value": (
            float(requirement.source_value)
            if requirement.source_value is not None
            else None
        ),
        "hot_technology": requirement.hot_technology,
        "in_demand": requirement.in_demand,
    }


def get_workspace_skill_gap(
    db: Session,
    workspace_id: str,
    user_id: str,
    role_id: str,
) -> dict:
    version, owned_workspace_id = _workspace_catalog_version(db, workspace_id, user_id)
    role_selection = db.get(WorkspaceTargetRole, (owned_workspace_id, role_id))
    if role_selection is None:
        raise CareerRoleNotSelectedError(
            f"Career role {role_id} is not selected in this workspace"
        )
    role, role_source = _role_for_version(db, role_id, version.id)
    rows = db.execute(
        select(RoleSkillRequirement, Skill, SkillSourceRecord)
        .join(Skill, Skill.id == RoleSkillRequirement.skill_id)
        .join(SkillSourceRecord, SkillSourceRecord.id == RoleSkillRequirement.source_record_id)
        .where(
            RoleSkillRequirement.catalog_version_id == version.id,
            RoleSkillRequirement.role_id == role_id,
        )
        .order_by(Skill.kind, Skill.canonical_name)
    ).all()
    if not rows:
        raise CatalogIntegrityError(f"Published role {role_id} has no skill requirements")

    skill_ids = [skill.id for _, skill, _ in rows]
    states = {
        state.skill_id: state.state
        for state in db.scalars(
            select(WorkspaceSkillState).where(
                WorkspaceSkillState.workspace_id == owned_workspace_id,
                WorkspaceSkillState.skill_id.in_(skill_ids),
            )
        ).all()
    }
    grouped: dict[str, list[dict]] = {"existing": [], "learning": [], "missing": []}
    weighted: dict[str, Decimal] = {
        "existing": Decimal("0"),
        "learning": Decimal("0"),
        "missing": Decimal("0"),
    }
    for requirement, skill, source in rows:
        state = states.get(skill.id, "missing")
        if state not in grouped:
            raise CatalogIntegrityError(f"Unsupported persisted workspace skill state: {state}")
        grouped[state].append(_role_skill_item(requirement, skill, source))
        weighted[state] += requirement.weight

    total_weight = sum(weighted.values())
    if total_weight <= 0 or total_weight != Decimal("1"):
        raise CatalogIntegrityError(
            f"Published role {role_id} has normalized total weight {total_weight}, expected 1"
        )
    percent = Decimal("100")
    return {
        "catalog_version": version.version,
        "role": _role_item(role, role_source),
        "counts": {
            "existing": len(grouped["existing"]),
            "learning": len(grouped["learning"]),
            "missing": len(grouped["missing"]),
            "total": len(rows),
        },
        "weights": {
            "existing": float(weighted["existing"]),
            "learning": float(weighted["learning"]),
            "missing": float(weighted["missing"]),
            "total": float(total_weight),
        },
        "weighted_coverage_pct": float(weighted["existing"] * percent / total_weight),
        "weighted_learning_pct": float(weighted["learning"] * percent / total_weight),
        "weighted_missing_pct": float(weighted["missing"] * percent / total_weight),
        "existing": grouped["existing"],
        "learning": grouped["learning"],
        "missing": grouped["missing"],
    }
