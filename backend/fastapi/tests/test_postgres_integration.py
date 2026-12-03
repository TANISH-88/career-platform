"""PostgreSQL integration tests covering Alembic migrations, auth, concurrent
refresh rotation, workspace isolation, and resume persistence/deletion.

Runs against a real PostgreSQL instance when ``TEST_POSTGRES_URL`` is set
(e.g. in the GitHub Actions ``postgres-integration`` service-container job).
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.config.constants import ALL_FEATURES
from app.config.settings import reset_ephemeral_jwt_secret
from app.db.engine import create_db_engine
from app.db.models import (
    ResumeSkillCandidate,
    ResumeVersion,
    RoleSkillRequirement,
    WorkspaceSkillState,
    WorkspaceTargetRole,
)
from app.db.session import create_session_factory, get_db
from app.main import app
from app.services.rate_limiter import InMemoryRateLimiter

POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="TEST_POSTGRES_URL is not set; skipping PostgreSQL integration tests.",
)


def _alembic_config(db_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


@pytest.fixture()
def pg_client(monkeypatch):
    """Reset PostgreSQL public schema, run all Alembic migrations, and wire FastAPI app."""
    assert POSTGRES_URL.startswith("postgresql"), f"Expected PostgreSQL URL, got {POSTGRES_URL}"

    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL)
    monkeypatch.setenv("JWT_SECRET", "pg-integration-test-secret-32bytes!")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-pg-test-key")
    monkeypatch.setenv("MLFLOW_ENABLED", "false")
    reset_ephemeral_jwt_secret()

    bootstrap_engine = create_db_engine(POSTGRES_URL)
    with bootstrap_engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    bootstrap_engine.dispose()

    command.upgrade(_alembic_config(POSTGRES_URL), "head")

    engine = create_db_engine(POSTGRES_URL)
    session_factory = create_session_factory(engine)

    def _override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        app.state.db_engine = engine
        app.state.db_session_factory = session_factory
        app.state.auth_rate_limiter = InMemoryRateLimiter(max_requests=100, window_seconds=60)
        app.state.login_email_rate_limiter = InMemoryRateLimiter(max_requests=100, window_seconds=60)
        app.state.resume_rate_limiter = InMemoryRateLimiter(max_requests=100, window_seconds=60)
        yield client, engine, session_factory

    app.dependency_overrides.clear()
    engine.dispose()


def _register_and_login(client: TestClient, email: str):
    registration = client.post(
        "/auth/register",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert registration.status_code == 201, registration.text

    login = client.post(
        "/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    return login


def test_alembic_migrations_create_expected_postgresql_schema(pg_client):
    _, engine, _ = pg_client
    inspector = inspect(engine)
    assert engine.dialect.name == "postgresql"
    tables = set(inspector.get_table_names())
    assert {
        "alembic_version",
        "users",
        "refresh_tokens",
        "workspaces",
        "predictions",
        "skill_profiles",
        "resume_versions",
        "skill_catalog_versions",
        "career_roles",
        "skills",
        "role_source_records",
        "skill_source_records",
        "role_skill_requirements",
        "workspace_catalog_bindings",
        "workspace_target_roles",
        "workspace_skill_states",
        "skill_aliases",
        "resume_skill_candidates",
    }.issubset(tables)


def test_postgres_auth_and_concurrent_refresh_rotation(pg_client):
    client, engine, _ = pg_client
    assert engine.dialect.name == "postgresql"

    login = _register_and_login(client, "pguser@example.com")
    access_token = login.json()["access_token"]
    refresh_cookie = login.cookies.get("refresh_token")
    assert refresh_cookie

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "pguser@example.com"

    # Concurrent refresh rotation against PostgreSQL (SELECT ... FOR UPDATE + atomic UPDATE)
    def attempt_refresh(cookie_val: str) -> int:
        with TestClient(app) as c:
            c.cookies.set("refresh_token", cookie_val)
            resp = c.post("/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"})
            return resp.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(attempt_refresh, [refresh_cookie, refresh_cookie]))

    assert statuses == [200, 401]


def test_postgres_workspace_isolation_resume_persistence_and_deletion(pg_client, monkeypatch):
    client, engine, session_factory = pg_client
    assert engine.dialect.name == "postgresql"

    # Register User A and User B
    a_login = _register_and_login(client, "owner@example.com")
    a_headers = {"Authorization": f"Bearer {a_login.json()['access_token']}"}

    b_login = _register_and_login(client, "other@example.com")
    b_headers = {"Authorization": f"Bearer {b_login.json()['access_token']}"}

    # User A creates a workspace
    ws = client.post("/workspaces", json={"name": "PG Career WS"}, headers=a_headers)
    assert ws.status_code == 201
    ws_id = ws.json()["id"]

    # User B cannot access User A's workspace
    assert client.get(f"/workspaces/{ws_id}", headers=b_headers).status_code == 404

    # Mock resume extraction to avoid external Gemini network calls in CI
    fake_parsed = {
        "computer_architecture": 7.0,
        "programming_skills": 9.0,
        "project_management": 8.0,
        "communication_skills": 8.0,
        "openness": 7.5,
        "conscientiousness": 8.0,
        "extraversion": 6.0,
        "agreeableness": 7.0,
        "emotional_range": 4.0,
        "conversation": 7.0,
        "openness_to_change": 6.5,
        "hedonism": 5.0,
        "self_enhancement": 7.0,
        "self_transcendence": 6.0,
    }
    ordered_scores = [8.0] * len(ALL_FEATURES)
    monkeypatch.setattr(
        "app.routes.workspaces.extract_and_score_resume",
        lambda **kwargs: (fake_parsed, ordered_scores),
    )

    # Upload resume version with explicit consent
    up = client.post(
        f"/workspaces/{ws_id}/resume-versions",
        headers=a_headers,
        files={"file": ("secret_cv_name.pdf", b"%PDF-1.4 synthetic", "application/pdf")},
        data={"consent": "true"},
    )
    assert up.status_code == 201
    version_id = up.json()["id"]
    assert up.json()["version_number"] == 1
    assert up.json()["predicted_role"]

    # Verify PostgreSQL row persists derived data only (no raw bytes/filename/plaintext)
    with session_factory() as db:
        row = db.query(ResumeVersion).filter(ResumeVersion.id == version_id).one()
        assert row.workspace_id == ws_id
        assert len(row.parsed_skills) == len(ALL_FEATURES)
        assert not hasattr(row, "raw_bytes")
        assert not hasattr(row, "filename")
        assert not hasattr(row, "extracted_text")

    # User B cannot list or delete User A's resume versions
    assert client.get(f"/workspaces/{ws_id}/resume-versions", headers=b_headers).status_code == 404
    assert (
        client.delete(
            f"/workspaces/{ws_id}/resume-versions/{version_id}", headers=b_headers
        ).status_code
        == 404
    )

    # User A lists and deletes the resume version from PostgreSQL
    listed = client.get(f"/workspaces/{ws_id}/resume-versions", headers=a_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    deleted = client.delete(f"/workspaces/{ws_id}/resume-versions/{version_id}", headers=a_headers)
    assert deleted.status_code == 204

    listed_after = client.get(f"/workspaces/{ws_id}/resume-versions", headers=a_headers)
    assert listed_after.status_code == 200
    assert listed_after.json() == []


def test_postgres_skill_gap_persists_selection_and_weighted_progress(pg_client):
    client, engine, session_factory = pg_client
    assert engine.dialect.name == "postgresql"
    login = _register_and_login(client, "skillgap-pg@example.com")
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    workspace = client.post(
        "/workspaces",
        json={"name": "PostgreSQL Skill Gap"},
        headers=headers,
    )
    assert workspace.status_code == 201
    workspace_id = workspace.json()["id"]

    roles = client.get("/career-roles")
    assert roles.status_code == 200
    assert len(roles.json()["roles"]) == 16

    selected = client.put(
        f"/workspaces/{workspace_id}/career-roles",
        json={"role_ids": ["api-specialist", "software-developer"]},
        headers=headers,
    )
    assert selected.status_code == 200
    assert {role["id"] for role in selected.json()["roles"]} == {
        "api-specialist",
        "software-developer",
    }

    requirements = client.get("/career-roles/api-specialist/skills").json()["skills"]
    skill_id = requirements[0]["id"]
    updated = client.put(
        f"/workspaces/{workspace_id}/skills/{skill_id}",
        json={"state": "existing"},
        headers=headers,
    )
    assert updated.status_code == 200

    gap = client.get(
        f"/workspaces/{workspace_id}/skill-gaps",
        params={"role_id": "api-specialist"},
        headers=headers,
    )
    assert gap.status_code == 200
    assert gap.json()["counts"] == {
        "existing": 1,
        "learning": 0,
        "missing": 11,
        "total": 12,
    }
    assert gap.json()["weighted_coverage_pct"] > 0
    assert gap.json()["weights"]["total"] == 1

    with session_factory() as db:
        from app.db.models import SkillCatalogVersion

        assert db.query(SkillCatalogVersion).count() == 2
        latest = db.query(SkillCatalogVersion).filter_by(version="2026.2").one()
        assert db.query(WorkspaceTargetRole).filter_by(workspace_id=workspace_id).count() == 2
        assert db.query(WorkspaceSkillState).filter_by(workspace_id=workspace_id).count() == 1
        assert (
            db.query(RoleSkillRequirement)
            .filter_by(catalog_version_id=latest.id, role_id="api-specialist")
            .count()
            == 12
        )


def test_postgres_resume_skill_confirmation_and_resume_deletion_provenance(pg_client, monkeypatch):
    client, engine, session_factory = pg_client
    assert engine.dialect.name == "postgresql"
    login = _register_and_login(client, "pg-resume-skill@example.com")
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    workspace = client.post(
        "/workspaces",
        json={"name": "PostgreSQL Resume Matching"},
        headers=headers,
    )
    assert workspace.status_code == 201
    workspace_id = workspace.json()["id"]

    ordered_scores = [7.0] * len(ALL_FEATURES)

    def synthetic_resume_extract(**kwargs):
        on_extracted_text = kwargs.get("on_extracted_text")
        if on_extracted_text is not None:
            on_extracted_text("Python engineer")
        return object(), ordered_scores

    monkeypatch.setattr(
        "app.routes.workspaces.extract_and_score_resume",
        synthetic_resume_extract,
    )
    upload = client.post(
        f"/workspaces/{workspace_id}/resume-versions",
        headers=headers,
        files={"file": ("synthetic.pdf", b"%PDF-1.4 synthetic", "application/pdf")},
        data={"consent": "true", "skill_matching_consent": "true"},
    )
    assert upload.status_code == 201, upload.text
    resume_version_id = upload.json()["id"]

    candidates = client.get(
        f"/workspaces/{workspace_id}/resume-skill-candidates",
        headers=headers,
    )
    assert candidates.status_code == 200
    assert len(candidates.json()) == 1
    candidate = candidates.json()[0]
    assert candidate["stable_key"] == "technical:software-python"

    confirmation = client.post(
        f"/workspaces/{workspace_id}/resume-skill-candidates/{candidate['id']}/confirm",
        json={"state": "existing"},
        headers=headers,
    )
    assert confirmation.status_code == 200, confirmation.text
    with session_factory() as db:
        resume = db.get(ResumeVersion, resume_version_id)
        assert resume.skill_suggestions_consented_at is not None
        assert resume.skill_suggestions_catalog_version_id
        confirmed_state = db.query(WorkspaceSkillState).filter_by(
            workspace_id=workspace_id,
            skill_id=candidate["skill_id"],
        ).one()
        assert confirmed_state.provenance_kind == "resume_confirmed"
        assert confirmed_state.provenance_resume_version_id == resume_version_id
        assert len(db.query(ResumeSkillCandidate).all()) == 1

    assert client.delete(
        f"/workspaces/{workspace_id}/resume-versions/{resume_version_id}",
        headers=headers,
    ).status_code == 204
    with session_factory() as db:
        confirmed_state = db.query(WorkspaceSkillState).filter_by(
            workspace_id=workspace_id,
            skill_id=candidate["skill_id"],
        ).one()
        assert confirmed_state.state == "existing"
        assert confirmed_state.provenance_kind == "manual"
        assert confirmed_state.provenance_resume_version_id is None
        assert db.query(ResumeSkillCandidate).all() == []
