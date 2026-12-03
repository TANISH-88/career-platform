import json
from pathlib import Path

import pytest

from app.services.skill_catalog_seed import CATALOG_DIR, SkillCatalogSeedError, _load_catalog


ROOT = Path(__file__).resolve().parents[3]
DRAFT_PATH = ROOT / "docs" / "p2" / "catalog-draft" / "skill_catalog_2026_2.json"
PUBLISHED_PATH = CATALOG_DIR / "skill_catalog_2026_1.json"
PUBLISHED_2026_2_PATH = CATALOG_DIR / "skill_catalog_2026_2.json"


def test_2026_2_catalog_covers_all_roles_and_stays_unpublished():
    draft = json.loads(DRAFT_PATH.read_text(encoding="utf-8"))
    published = json.loads(PUBLISHED_PATH.read_text(encoding="utf-8"))

    assert draft["version"] == "2026.2"
    assert draft["status"] == "draft"
    assert draft["curation"]["status"] == "pending_human_review"
    assert {role["id"] for role in draft["roles"]} == {
        role["id"] for role in published["roles"]
    }
    published_skill_ids = {skill["key"]: skill["id"] for skill in published["skills"]}
    draft_skill_ids = {skill["key"]: skill["id"] for skill in draft["skills"]}
    assert all(draft_skill_ids[key] == skill_id for key, skill_id in published_skill_ids.items())
    assert all(len(role["requirements"]) == 12 for role in draft["roles"])
    assert {
        "technical:software-python",
        "technical:machine-learning",
        "technical:database-sql",
        "technical:rest-api-development",
        "technical:api-testing",
    }.issubset({skill["key"] for skill in draft["skills"]})
    role_skills = {
        role["id"]: {requirement["skill_key"] for requirement in role["requirements"]}
        for role in draft["roles"]
    }
    assert {
        "technical:software-python",
        "technical:machine-learning",
        "technical:database-sql",
    }.issubset(role_skills["ai-ml-specialist"])
    assert {
        "technical:software-python",
        "technical:database-sql",
        "technical:rest-api-development",
    }.issubset(role_skills["api-specialist"])
    assert {
        "technical:database-sql",
        "technical:software-python",
    }.issubset(role_skills["database-administrator"])
    assert {
        "technical:software-python",
        "technical:database-sql",
        "technical:rest-api-development",
    }.issubset(role_skills["software-developer"])
    assert {
        "technical:rest-api-development",
        "technical:api-testing",
    }.issubset(role_skills["software-tester"])
    assert all(
        source["license"] and source["license_url"] and source["attribution"]
        for source in draft["skill_sources"]
    )
    assert DRAFT_PATH not in CATALOG_DIR.glob("skill_catalog_*.json")
    with pytest.raises(SkillCatalogSeedError, match="Only published catalogs"):
        _load_catalog(DRAFT_PATH)


def test_2026_2_published_catalog_records_approval_and_loads():
    published = _load_catalog(PUBLISHED_2026_2_PATH)
    assert published["version"] == "2026.2"
    assert published["status"] == "published"
    assert published["curation"]["status"] == "approved"
    assert published["curation"]["reviewed_by"] == "Tanish (Project Owner)"
    assert published["curation"]["reviewed_on"] == "2026-12-04"
    assert len(published["roles"]) == 16
    assert len(published["skills"]) == 53
