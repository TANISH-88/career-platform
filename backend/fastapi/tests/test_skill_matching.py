from app.services.skill_matching import (
    SkillAliasEntry,
    SkillMatch,
    find_resume_skill_matches,
    normalized_skill_alias,
)


def test_resume_matching_uses_normalized_whole_phrases_and_stable_skill_ids():
    aliases = [
        SkillAliasEntry(
            skill_id="python-id",
            stable_key="technical:software-python",
            canonical_name="Python",
            normalized_alias="PYTHON",
            alias_kind="canonical",
        ),
        SkillAliasEntry(
            skill_id="python-id",
            stable_key="technical:software-python",
            canonical_name="Python",
            normalized_alias="python",
            alias_kind="source",
        ),
        SkillAliasEntry(
            skill_id="sql-id",
            stable_key="technical:database-sql",
            canonical_name="SQL",
            normalized_alias="structured_query_language",
            alias_kind="curated",
        ),
        SkillAliasEntry(
            skill_id="csharp-id",
            stable_key="technical:software-c-sharp",
            canonical_name="C#",
            normalized_alias="c#",
            alias_kind="source",
        ),
    ]

    matches = find_resume_skill_matches(
        "Built Python tools, used structured query language, and maintained C# services. "
        "Pythonic is not the same token as Python.",
        aliases,
    )

    assert matches == [
        SkillMatch(skill_id="csharp-id", match_method="source"),
        SkillMatch(skill_id="python-id", match_method="canonical"),
        SkillMatch(skill_id="sql-id", match_method="curated"),
    ]
    assert normalized_skill_alias("REST_API") == "rest api"
