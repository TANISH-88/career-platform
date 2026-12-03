import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable


_TOKEN_PATTERN = re.compile(r"[\w]+(?:[+#]+)?", re.UNICODE)
_MATCH_METHOD_ORDER = {"canonical": 0, "source": 1, "curated": 2}


@dataclass(frozen=True)
class SkillAliasEntry:
    skill_id: str
    stable_key: str
    canonical_name: str
    normalized_alias: str
    alias_kind: str


@dataclass(frozen=True)
class SkillMatch:
    skill_id: str
    match_method: str


def normalize_skill_phrase(value: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFKC", value).casefold().replace("_", " ")
    return tuple(_TOKEN_PATTERN.findall(normalized))


def normalized_skill_alias(value: str) -> str:
    return " ".join(normalize_skill_phrase(value))


def find_resume_skill_matches(
    text: str,
    aliases: Iterable[SkillAliasEntry],
) -> list[SkillMatch]:
    text_tokens = normalize_skill_phrase(text)
    if not text_tokens:
        return []

    aliases_by_first_token: dict[str, list[tuple[tuple[str, ...], SkillAliasEntry]]] = {}
    for alias in aliases:
        alias_tokens = normalize_skill_phrase(alias.normalized_alias)
        if not alias_tokens or all(len(token) < 2 for token in alias_tokens):
            continue
        aliases_by_first_token.setdefault(alias_tokens[0], []).append((alias_tokens, alias))

    for entries in aliases_by_first_token.values():
        entries.sort(key=lambda item: (-len(item[0]), item[1].skill_id, item[1].alias_kind))

    best_match_by_skill: dict[str, SkillMatch] = {}
    for start, token in enumerate(text_tokens):
        for alias_tokens, alias in aliases_by_first_token.get(token, ()):
            end = start + len(alias_tokens)
            if text_tokens[start:end] != alias_tokens:
                continue
            match = SkillMatch(skill_id=alias.skill_id, match_method=alias.alias_kind)
            previous = best_match_by_skill.get(alias.skill_id)
            if previous is None or _MATCH_METHOD_ORDER[match.match_method] < _MATCH_METHOD_ORDER[
                previous.match_method
            ]:
                best_match_by_skill[alias.skill_id] = match

    return sorted(best_match_by_skill.values(), key=lambda item: item.skill_id)
