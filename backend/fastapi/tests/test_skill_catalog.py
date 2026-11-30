from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select

from app.db.engine import create_db_engine
from app.db.models import CareerRole, RoleSkillRequirement, SkillCatalogVersion
from app.db.session import create_session_factory
from app.services.skill_catalog_seed import seed_skill_catalogs


def _alembic_config() -> Config:
    backend_dir = Path(__file__).resolve().parents[1]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    return config


def test_sqlite_migration_and_catalog_seeding_are_reversible_and_idempotent(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "skill-catalog.sqlite"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    config = _alembic_config()
    command.upgrade(config, "head")
    engine = create_db_engine(database_url)
    inspector = inspect(engine)
    assert {
        "skill_catalog_versions",
        "career_roles",
        "skills",
        "role_source_records",
        "skill_source_records",
        "role_skill_requirements",
        "workspace_catalog_bindings",
        "workspace_target_roles",
        "workspace_skill_states",
    }.issubset(set(inspector.get_table_names()))

    session_factory = create_session_factory(engine)
    with session_factory() as db:
        assert seed_skill_catalogs(db).version == "2026.1"
        assert seed_skill_catalogs(db).version == "2026.1"
        assert db.scalar(select(func.count()).select_from(SkillCatalogVersion)) == 1
        assert db.scalar(select(func.count()).select_from(CareerRole)) == 16
        assert db.scalar(select(func.count()).select_from(RoleSkillRequirement)) == 192
    engine.dispose()

    command.downgrade(config, "d4e7bfff4973")
    downgraded_engine = create_db_engine(database_url)
    assert not inspect(downgraded_engine).has_table("skill_catalog_versions")
    assert inspect(downgraded_engine).has_table("resume_versions")
    downgraded_engine.dispose()
