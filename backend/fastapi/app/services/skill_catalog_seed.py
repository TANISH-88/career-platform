import hashlib
import json
import re
import uuid
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config.constants import ROLE_MAPPING
from app.db.models import (
    CareerRole,
    RoleSkillRequirement,
    RoleSourceRecord,
    Skill,
    SkillAlias,
    SkillCatalogVersion,
    SkillSourceRecord,
)
from app.services.skill_matching import normalized_skill_alias

CATALOG_DIR = Path(__file__).resolve().parents[1] / "catalog"
_WEIGHT_QUANTUM = Decimal("0.000000001")


class SkillCatalogSeedError(Exception):
    """Raised when a skill catalog is invalid or conflicts with an immutable release."""


def _version_key(version: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+(?:\.\d+)*", version):
        raise SkillCatalogSeedError(f"Catalog version must contain numeric dot-separated parts: {version}")
    return tuple(int(part) for part in version.split("."))


def _load_catalog(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as catalog_file:
        catalog = json.load(catalog_file)
    if not isinstance(catalog, dict):
        raise SkillCatalogSeedError(f"Catalog root must be an object: {path.name}")
    _validate_catalog(catalog, path.name)
    return catalog


def _validate_catalog(catalog: dict[str, Any], source_name: str) -> None:
    required_fields = {"id", "version", "status", "created_at", "source_releases", "curation", "roles", "skills", "skill_sources"}
    missing = required_fields - catalog.keys()
    if missing:
        raise SkillCatalogSeedError(f"Catalog {source_name} is missing fields: {sorted(missing)}")
    if catalog["status"] != "published":
        raise SkillCatalogSeedError(f"Only published catalogs can be seeded: {source_name}")
    _version_key(catalog["version"])
    if not catalog["source_releases"] or not catalog["curation"]:
        raise SkillCatalogSeedError(f"Catalog {source_name} needs source and curation metadata")

    expected_roles = {label: index for index, label in ROLE_MAPPING.items()}
    roles_by_label = {role.get("model_label"): role for role in catalog["roles"]}
    if len(roles_by_label) != len(catalog["roles"]) or set(roles_by_label) != set(expected_roles):
        raise SkillCatalogSeedError("Catalog roles must match all 16 existing ML role labels exactly")
    role_ids: set[str] = set()
    for role in catalog["roles"]:
        if not role.get("id") or role["id"] in role_ids:
            raise SkillCatalogSeedError("Catalog role IDs must be present and unique")
        role_ids.add(role["id"])
        if role.get("model_class_index") != expected_roles[role["model_label"]]:
            raise SkillCatalogSeedError(f"Catalog class metadata does not match ROLE_MAPPING for {role['id']}")
        source = role.get("source", {})
        if source.get("match_kind") not in {"direct", "proxy"}:
            raise SkillCatalogSeedError(f"Role {role['id']} needs a direct/proxy source classification")
        _validate_attribution(source, f"role {role['id']}")
        if not role.get("requirements"):
            raise SkillCatalogSeedError(f"Role {role['id']} has no skill requirements")

    skill_keys: set[str] = set()
    skill_ids: set[str] = set()
    for skill in catalog["skills"]:
        if not skill.get("key") or skill["key"] in skill_keys:
            raise SkillCatalogSeedError("Catalog skill keys must be present and unique")
        if not skill.get("id") or skill["id"] in skill_ids:
            raise SkillCatalogSeedError("Catalog skill IDs must be present and unique")
        if skill.get("kind") not in {"technical", "professional"}:
            raise SkillCatalogSeedError(f"Skill {skill.get('key')} has an unsupported kind")
        skill_keys.add(skill["key"])
        skill_ids.add(skill["id"])

    source_keys: dict[str, dict[str, Any]] = {}
    source_ids: set[str] = set()
    for source in catalog["skill_sources"]:
        source_key = source.get("source_key")
        if not source_key or source_key in source_keys:
            raise SkillCatalogSeedError("Skill source keys must be present and unique")
        if not source.get("id") or source["id"] in source_ids:
            raise SkillCatalogSeedError("Skill source IDs must be present and unique")
        if source.get("skill_key") not in skill_keys:
            raise SkillCatalogSeedError(f"Skill source {source_key} references an unknown skill")
        _validate_attribution(source, f"skill source {source_key}")
        source_keys[source_key] = source
        source_ids.add(source["id"])

    for role in catalog["roles"]:
        requirement_keys: set[str] = set()
        for requirement in role["requirements"]:
            skill_key = requirement.get("skill_key")
            source_key = requirement.get("source_key")
            source = source_keys.get(source_key)
            if skill_key not in skill_keys or source is None or source["skill_key"] != skill_key:
                raise SkillCatalogSeedError(
                    f"Role {role['id']} has a missing or mismatched skill source"
                )
            if skill_key in requirement_keys:
                raise SkillCatalogSeedError(f"Role {role['id']} repeats skill {skill_key}")
            requirement_keys.add(skill_key)
            if Decimal(str(requirement.get("raw_weight", 0))) <= 0:
                raise SkillCatalogSeedError(f"Role {role['id']} has a non-positive skill weight")
            if requirement.get("weight_method") not in {
                "onet_importance_im_v1",
                "curated_equal_technology_example_v1",
                "curated_role_domain_skill_v1",
            }:
                raise SkillCatalogSeedError(f"Role {role['id']} has an unsupported weight method")

    explicit_aliases: dict[tuple[str, str], str] = {}
    for skill in catalog["skills"]:
        for alias in skill.get("aliases", []):
            if not isinstance(alias, dict):
                raise SkillCatalogSeedError(f"Skill {skill['key']} has an invalid alias entry")
            value = alias.get("value")
            locale = alias.get("locale", "en")
            source = source_keys.get(alias.get("source_key"))
            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > 200
                or not isinstance(locale, str)
                or not locale
                or len(locale) > 16
                or not alias.get("normalization_notes")
                or source is None
                or source["skill_key"] != skill["key"]
            ):
                raise SkillCatalogSeedError(
                    f"Skill {skill['key']} has an invalid or mismatched alias source"
                )
            normalized = normalized_skill_alias(value)
            if not normalized or len(normalized) > 240:
                raise SkillCatalogSeedError(f"Skill {skill['key']} has an invalid normalized alias")
            alias_key = (locale, normalized)
            previous_skill = explicit_aliases.get(alias_key)
            if previous_skill is not None and previous_skill != skill["key"]:
                raise SkillCatalogSeedError(
                    f"Catalog alias {value!r} maps to multiple skills"
                )
            explicit_aliases[alias_key] = skill["key"]


def _validate_attribution(record: dict[str, Any], description: str) -> None:
    for field in ("source_name", "source_release", "source_code", "source_uri", "license", "license_url", "attribution", "modifications"):
        if not record.get(field):
            raise SkillCatalogSeedError(f"{description} is missing attribution field {field}")


def _catalog_checksum(catalog: dict[str, Any]) -> str:
    canonical = json.dumps(catalog, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _normalized_weights(requirements: list[dict[str, Any]]) -> list[Decimal]:
    raw_weights = [Decimal(str(requirement["raw_weight"])) for requirement in requirements]
    total = sum(raw_weights)
    if total <= 0:
        raise SkillCatalogSeedError("A role's total raw skill weight must be positive")
    weights = [(weight / total).quantize(_WEIGHT_QUANTUM, rounding=ROUND_HALF_UP) for weight in raw_weights]
    weights[-1] += Decimal("1") - sum(weights)
    if any(weight <= 0 or weight > 1 for weight in weights):
        raise SkillCatalogSeedError("Normalized role skill weights must be positive and sum to one")
    if sum(weights) != Decimal("1"):
        raise SkillCatalogSeedError("Normalized role skill weights do not sum exactly to one")
    return weights


def _assert_existing_role(role: CareerRole, record: dict[str, Any]) -> None:
    expected = (
        record["display_name"],
        record["model_label"],
        record["model_class_index"],
    )
    actual = (role.display_name, role.model_label, role.model_class_index)
    if actual != expected:
        raise SkillCatalogSeedError(f"Stable career role {record['id']} conflicts with catalog metadata")


def _assert_existing_skill(skill: Skill, record: dict[str, Any]) -> None:
    expected = (
        record["key"],
        record["canonical_name"],
        record["description"],
        record["family"],
        record["kind"],
    )
    actual = (
        skill.stable_key,
        skill.canonical_name,
        skill.description,
        skill.family,
        skill.kind,
    )
    if actual != expected:
        raise SkillCatalogSeedError(f"Stable skill ID {record['id']} conflicts with catalog metadata")


def _seed_skill_aliases(
    db: Session,
    catalog: dict[str, Any],
    catalog_version_id: str,
) -> None:
    source_records = list(
        db.scalars(
            select(SkillSourceRecord).where(
                SkillSourceRecord.catalog_version_id == catalog_version_id
            )
        ).all()
    )
    sources_by_key = {source.source_key: source for source in source_records}
    sources_by_skill: dict[str, list[SkillSourceRecord]] = {}
    for source in source_records:
        sources_by_skill.setdefault(source.skill_id, []).append(source)

    aliases_to_seed: dict[tuple[str, str], dict[str, Any]] = {}

    def add_alias(
        *,
        skill_id: str,
        value: str,
        locale: str,
        alias_kind: str,
        source_record: SkillSourceRecord,
        notes: str,
    ) -> None:
        normalized = normalized_skill_alias(value)
        if not normalized:
            raise SkillCatalogSeedError(f"Skill alias for {skill_id} cannot be empty")
        key = (locale, normalized)
        current = aliases_to_seed.get(key)
        if current is not None and current["skill_id"] != skill_id:
            raise SkillCatalogSeedError(
                f"Catalog alias {value!r} maps to multiple stable skill IDs"
            )
        new_record = {
            "skill_id": skill_id,
            "value": value,
            "locale": locale,
            "alias_kind": alias_kind,
            "source_record_id": source_record.id,
            "normalization_notes": notes,
        }
        if current is None or (
            {"canonical": 0, "source": 1, "curated": 2}[alias_kind]
            < {"canonical": 0, "source": 1, "curated": 2}[current["alias_kind"]]
        ):
            aliases_to_seed[key] = new_record

    for skill_record in catalog["skills"]:
        skill_id = skill_record["id"]
        source_records_for_skill = sorted(
            sources_by_skill.get(skill_id, []),
            key=lambda source: source.source_key,
        )
        if not source_records_for_skill:
            raise SkillCatalogSeedError(
                f"Skill {skill_record['key']} has no source record for alias attribution"
            )
        add_alias(
            skill_id=skill_id,
            value=skill_record["canonical_name"],
            locale="en",
            alias_kind="canonical",
            source_record=source_records_for_skill[0],
            notes="Canonical catalog name normalized to case-folded Unicode tokens.",
        )
        for source in source_records_for_skill:
            add_alias(
                skill_id=skill_id,
                value=source.source_label,
                locale="en",
                alias_kind="source",
                source_record=source,
                notes="Source label normalized to case-folded Unicode tokens.",
            )
        for alias in skill_record.get("aliases", []):
            source = sources_by_key[alias["source_key"]]
            add_alias(
                skill_id=skill_id,
                value=alias["value"],
                locale=alias.get("locale", "en"),
                alias_kind="curated",
                source_record=source,
                notes=alias["normalization_notes"],
            )

    for (locale, normalized), alias in aliases_to_seed.items():
        existing = db.scalar(
            select(SkillAlias).where(
                SkillAlias.catalog_version_id == catalog_version_id,
                SkillAlias.locale == locale,
                SkillAlias.normalized_alias == normalized,
            )
        )
        if existing is not None:
            expected = (
                alias["skill_id"],
                alias["source_record_id"],
                alias["alias_kind"],
                alias["value"],
            )
            actual = (
                existing.skill_id,
                existing.source_record_id,
                existing.alias_kind,
                existing.alias,
            )
            if actual != expected:
                raise SkillCatalogSeedError(
                    f"Immutable catalog alias {normalized!r} conflicts with stored alias data"
                )
            continue
        alias_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"career-platform:skill-alias:{catalog_version_id}:{locale}:{normalized}",
            )
        )
        db.add(
            SkillAlias(
                id=alias_id,
                catalog_version_id=catalog_version_id,
                skill_id=alias["skill_id"],
                source_record_id=alias["source_record_id"],
                locale=locale,
                alias=alias["value"],
                normalized_alias=normalized,
                alias_kind=alias["alias_kind"],
                normalization_notes=alias["normalization_notes"],
            )
        )


def _seed_catalog(db: Session, catalog: dict[str, Any]) -> bool:
    checksum = _catalog_checksum(catalog)
    existing = db.scalar(
        select(SkillCatalogVersion).where(SkillCatalogVersion.version == catalog["version"])
    )
    if existing is not None:
        if existing.checksum != checksum:
            raise SkillCatalogSeedError(
                f"Published catalog version {catalog['version']} is immutable and has a checksum conflict"
            )
        _seed_skill_aliases(db, catalog, existing.id)
        db.commit()
        return False

    version_id = catalog["id"]
    version = SkillCatalogVersion(
        id=version_id,
        version=catalog["version"],
        status=catalog["status"],
        checksum=checksum,
        source_releases=catalog["source_releases"],
        curation=catalog["curation"],
        created_at=_parse_timestamp(catalog["created_at"]),
        published_at=_parse_timestamp(catalog["created_at"]),
    )
    db.add(version)
    db.flush()

    for role_record in catalog["roles"]:
        existing_role = db.get(CareerRole, role_record["id"])
        if existing_role is None:
            duplicate_label = db.scalar(
                select(CareerRole).where(CareerRole.display_name == role_record["display_name"])
            )
            if duplicate_label is not None:
                raise SkillCatalogSeedError(
                    f"Career role label {role_record['display_name']} is already assigned to another ID"
                )
            db.add(
                CareerRole(
                    id=role_record["id"],
                    display_name=role_record["display_name"],
                    model_label=role_record["model_label"],
                    model_class_index=role_record["model_class_index"],
                    selectable=True,
                )
            )
        else:
            _assert_existing_role(existing_role, role_record)
    db.flush()

    skills_by_key: dict[str, Skill] = {}
    for skill_record in catalog["skills"]:
        existing_skill = db.get(Skill, skill_record["id"])
        if existing_skill is None:
            duplicate_key = db.scalar(
                select(Skill).where(Skill.stable_key == skill_record["key"])
            )
            if duplicate_key is not None:
                raise SkillCatalogSeedError(
                    f"Stable skill key {skill_record['key']} is already assigned to another ID"
                )
            existing_skill = Skill(
                id=skill_record["id"],
                stable_key=skill_record["key"],
                canonical_name=skill_record["canonical_name"],
                description=skill_record["description"],
                family=skill_record["family"],
                kind=skill_record["kind"],
                active=True,
            )
            db.add(existing_skill)
        else:
            _assert_existing_skill(existing_skill, skill_record)
        skills_by_key[skill_record["key"]] = existing_skill
    db.flush()

    sources_by_key: dict[str, SkillSourceRecord] = {}
    for source_record in catalog["skill_sources"]:
        skill = skills_by_key[source_record["skill_key"]]
        source = SkillSourceRecord(
            id=source_record["id"],
            catalog_version_id=version_id,
            skill_id=skill.id,
            source_key=source_record["source_key"],
            source_name=source_record["source_name"],
            source_release=source_record["source_release"],
            source_code=source_record["source_code"],
            source_label=source_record["source_label"],
            relation_type=source_record["relation_type"],
            source_uri=source_record["source_uri"],
            license=source_record["license"],
            license_url=source_record["license_url"],
            attribution=source_record["attribution"],
            modifications=source_record["modifications"],
        )
        db.add(source)
        sources_by_key[source_record["source_key"]] = source

    for role_record in catalog["roles"]:
        source_record = role_record["source"]
        source = RoleSourceRecord(
            id=source_record["id"],
            catalog_version_id=version_id,
            role_id=role_record["id"],
            source_name=source_record["source_name"],
            source_release=source_record["source_release"],
            source_code=source_record["source_code"],
            source_uri=source_record["source_uri"],
            match_kind=source_record["match_kind"],
            match_notes=source_record["match_notes"],
            license=source_record["license"],
            license_url=source_record["license_url"],
            attribution=source_record["attribution"],
            modifications=source_record["modifications"],
        )
        db.add(source)

    db.flush()
    requirements_to_add: list[RoleSkillRequirement] = []
    for role_record in catalog["roles"]:
        weights = _normalized_weights(role_record["requirements"])
        for requirement, normalized_weight in zip(role_record["requirements"], weights):
            skill = skills_by_key[requirement["skill_key"]]
            source = sources_by_key[requirement["source_key"]]
            if source.skill_id != skill.id:
                raise SkillCatalogSeedError(
                    f"Role {role_record['id']} source does not match skill {skill.stable_key}"
                )
            source_value = requirement.get("source_value")
            requirements_to_add.append(
                RoleSkillRequirement(
                    catalog_version_id=version_id,
                    role_id=role_record["id"],
                    skill_id=skill.id,
                    source_record_id=source.id,
                    raw_weight=Decimal(str(requirement["raw_weight"])),
                    weight=normalized_weight,
                    weight_method=requirement["weight_method"],
                    source_measure=requirement.get("source_measure"),
                    source_value=Decimal(str(source_value)) if source_value is not None else None,
                    hot_technology=bool(requirement.get("hot_technology", False)),
                    in_demand=bool(requirement.get("in_demand", False)),
                )
            )
    db.add_all(requirements_to_add)
    _seed_skill_aliases(db, catalog, version_id)
    db.commit()
    return True


def seed_skill_catalogs(db: Session) -> SkillCatalogVersion:
    catalog_paths = sorted(CATALOG_DIR.glob("skill_catalog_*.json"))
    if not catalog_paths:
        raise SkillCatalogSeedError(f"No skill catalog JSON files found in {CATALOG_DIR}")
    catalogs = [_load_catalog(path) for path in catalog_paths]
    catalogs.sort(key=lambda catalog: _version_key(catalog["version"]))
    for catalog in catalogs:
        try:
            _seed_catalog(db, catalog)
        except IntegrityError as exc:
            db.rollback()
            existing = db.scalar(
                select(SkillCatalogVersion).where(
                    SkillCatalogVersion.version == catalog["version"]
                )
            )
            if existing is None:
                raise
            if existing.checksum != _catalog_checksum(catalog):
                raise SkillCatalogSeedError(
                    f"Published catalog version {catalog['version']} conflicts with concurrent seed data"
                ) from exc

    versions = list(
        db.scalars(
            select(SkillCatalogVersion).where(SkillCatalogVersion.status == "published")
        ).all()
    )
    if not versions:
        raise SkillCatalogSeedError("No published skill catalog version is available")
    return max(versions, key=lambda version: _version_key(version.version))
