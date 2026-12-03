# P2 Part A: Skill-Gap Architecture

**Status:** Approved architecture; P2 Part B implementation is recorded below. Part C resume matching remains deferred.

**Baseline:** `main` at `d242280`. P2 work is on `p2/skill-gap`.

## 1. Goals and boundaries

P2 adds a versioned, source-attributed skill catalog and workspace-specific skill-gap tracking for the 16 career-role labels currently exposed by the ML service. A user can choose target roles without running a prediction or accepting an ML suggestion.

P2 does not change `ROLE_MAPPING`, the 14-element feature order, the feature mapper, training data, model artifacts, or prediction outputs. The existing 4 technical and 10 personality/values inputs remain prediction features only; they are not catalog skills and must never create workspace skill states.

Role-specific source mappings, candidate skill anchors, and their licensing notes are in [role-skill-sources.md](./role-skill-sources.md).

## 2. Proposed decisions

| Topic | Proposal |
|---|---|
| Role coverage | Represent all 16 roles. Where no exact occupational concept exists, label the source mapping as a curated proxy and explain its limits; do not silently mark a proxy as exact. |
| User choice vs. ML | Persist selected career roles independently of predictions. A prediction may be displayed separately, but never selects or changes a target role automatically. |
| Catalog identity | Give each internal skill an immutable UUID string. Keep O*NET/ESCO identifiers as versioned external references, not primary keys. |
| Catalog releases | Publish immutable catalog versions containing role-skill requirements, source releases, and attribution. Pin each workspace to a version; upgrade it explicitly. |
| Skill progress | Store one workspace state per skill: `existing` or `learning`. Compute `missing` from a selected role's requirements and the workspace state; do not persist a duplicate missing state. |
| Coverage | Count only user-confirmed `existing` skills as covered. Report `learning` and `missing` weight separately, without treating learning as completion. |
| Resume suggestions | Use deterministic catalog-alias matching while uploaded text is transient. Persist only normalized skill candidates and coarse provenance; never persist resume text, excerpts, filenames, or raw files. Candidates do not affect coverage until the user confirms them. |
| Database | Use the current SQLAlchemy/Alembic stack, workspace ownership checks, and cross-database constraints compatible with SQLite tests and PostgreSQL. |

### Decisions for architecture review

1. Approve the O*NET occupation proxies and the distinction between the two security roles and the two support roles in the source map.
2. Approve the coverage interpretation: learning skills are reported separately and do not count as covered.
3. Approve the additional, separate opt-in for deriving skill suggestions from a resume, even though matching is local and deterministic.
4. Approve the initial source policy: O*NET 31.0 for role-profile ratings and ESCO 1.2.1 for multilingual terminology/crosswalks, subject to per-record license review.

## 3. Catalog and identity model

### Stable identifiers

- `career_roles.role_id` is an application-owned stable key such as `ai-ml-specialist`, not the sklearn class index or display label.
- `skills.skill_id` is an opaque UUID string. Names, translations, and aliases can change without changing this ID.
- External occupation and skill URIs/codes are retained in source-mapping tables with the exact source release. They are never substituted for internal IDs.
- If two concepts are later merged, keep the old skill ID as deprecated and point it to a replacement. Never reuse an ID or silently merge a user's progress.

### Versioning

A published `skill_catalog_version` is immutable. It includes the source release identifiers, attribution/license metadata, role-to-source mappings, role-skill relationships, aliases, and weights. Corrected or refreshed content creates a new version.

On first use of P2 in a workspace, bind it to the current published version. Return that version in all gap responses. A user-visible upgrade operation changes the binding explicitly; the API must report retired or replaced skills and preserve workspace progress by stable skill ID.

## 4. Relational schema proposal

Use normalized relations rather than storing catalog relationships or workspace skill IDs in JSON. IDs and foreign-key types should follow the current `String(36)` UUID-string convention. Use `VARCHAR` plus `CHECK` constraints for portable states rather than database-specific enums.

| Table | Important fields and constraints |
|---|---|
| `skill_catalog_versions` | `id`, unique `version`, `status` (`draft`, `published`, `retired`), `source_releases`, `attribution`, `created_at`, `published_at`. Only `draft` versions are editable. |
| `career_roles` | Stable `role_id`, display name, selectable flag, and optional legacy ML label/class-index metadata. The index is informational only and is not an API or foreign-key identity. |
| `skills` | Stable `skill_id`, canonical name, description, family, `kind` (`technical` or `professional`), active flag, optional `replacement_skill_id`. No personality-feature kind. |
| `role_source_records` | `catalog_version_id`, `role_id`, source name/code/URI, match kind (`direct`, `proxy`), evidence URL, license identifier, attribution, and recorded modifications. |
| `skill_source_records` | `catalog_version_id`, `skill_id`, source name/concept URI, source release, source label, relation type, source URL, license identifier, attribution, and modifications. Multiple sources may map to one internal skill. |
| `skill_aliases` | Versioned alias, locale, `skill_id`, source record, and normalization notes. Enforce uniqueness for an alias/locale within a version where practical. |
| `role_skill_requirements` | Composite key `(catalog_version_id, role_id, skill_id)`, positive normalized `weight`, source evidence, and optional source importance/priority. A release must have at least one requirement and weights totaling 1 per role; validate aggregate totals before publication. |
| `workspace_catalog_bindings` | `workspace_id` primary key/FK (`ON DELETE CASCADE`), `catalog_version_id` FK, and timestamps. One active catalog version per workspace. |
| `workspace_target_roles` | `(workspace_id, role_id)` primary key, selection timestamp. Multiple target roles are allowed. |
| `workspace_skill_states` | `(workspace_id, skill_id)` primary key, `state` (`existing` or `learning`), provenance kind (`manual` or `resume_confirmed`), nullable `provenance_resume_version_id` (`ON DELETE SET NULL`), user confirmation/learning timestamps, and `updated_at`. Validate that a provenance resume belongs to the same workspace (prefer a composite FK if supported cleanly). |
| `resume_skill_candidates` | Candidate ID, resume-version FK (`ON DELETE CASCADE`), `skill_id`, catalog version, deterministic matcher version, confidence/match metadata, coarse section (optional), decision (`pending`, `confirmed`, `dismissed`), and timestamps. Unique per resume version and skill. No resume excerpt or filename. |

Relationships and deletion intent:

```mermaid
erDiagram
    workspaces ||--o| workspace_catalog_bindings : pins
    skill_catalog_versions ||--o{ role_skill_requirements : versions
    career_roles ||--o{ role_skill_requirements : requires
    skills ||--o{ role_skill_requirements : includes
    workspaces ||--o{ workspace_target_roles : selects
    career_roles ||--o{ workspace_target_roles : selected
    workspaces ||--o{ workspace_skill_states : tracks
    skills ||--o{ workspace_skill_states : tracked
    resume_versions ||--o{ resume_skill_candidates : suggests
    skills ||--o{ resume_skill_candidates : candidate
```

Deleting a workspace cascades to its role selections, catalog binding, skill states, resume versions, and resume candidates. Deleting a resume version cascades its unconfirmed/decision candidate rows; a user-confirmed workspace skill survives, with its resume provenance set to `NULL`. Deleting a workspace skill state removes it from inventory and causes its applicable role requirement to become missing on the next calculation. Catalog skills are deprecated, not physically deleted, while referenced.

## 5. Skill semantics and weighted coverage

1. **Existing:** A user explicitly confirms they have a skill. Resume extraction alone cannot set this state.
2. **Learning:** A user explicitly says they are currently learning the skill. It is not counted as existing.
3. **Missing:** A skill required by the selected role that has neither an `existing` nor `learning` workspace state. This is computed per role and catalog version.
4. **Other inventory:** A workspace may contain confirmed skills not required by the selected role. Show them in the inventory, but do not add them to that role's denominator.

For role `r`, release `v`, required skill set `R`, and published normalized weights `w_i`:

```text
total_weight    = sum(w_i for i in R)             # validated as 1 at publication
covered_weight  = sum(w_i where state(i) = existing)
learning_weight = sum(w_i where state(i) = learning)
missing_weight  = total_weight - covered_weight - learning_weight

coverage_pct = 100 * covered_weight / total_weight
learning_pct = 100 * learning_weight / total_weight
missing_pct  = 100 * missing_weight / total_weight
```

Each requirement belongs to exactly one of the three buckets, so the percentages sum to 100 before display rounding. The API rejects or the catalog publisher blocks a role with no requirements; do not silently return a fabricated score for a zero denominator.

O*NET importance ratings can inform weights where the chosen data field is appropriate. ESCO essential/optional relationships are categorical, not numeric weights; do not invent a numeric conversion. Where a role needs curated weights, record the curator, rationale, and evidence in the versioned source record.

## 6. Resume-derived skill confirmation and deletion

The P1 `ResumeVersion` stores no original bytes, filename, or extracted text. P2 additionally stores an optional local-matching consent timestamp and the pinned catalog version used for that upload; candidates store stable skill/catalog IDs and match/decision metadata only. Existing P1 versions cannot be retroactively mined for catalog skills.

Implemented flow:

1. Keep the existing P1 consent for sending extracted text to Gemini for score estimation. A separate, unchecked `skill_matching_consent` opt-in is required for local catalog matching.
2. During the same request, run deterministic whole-phrase/alias matching against the workspace's pinned published catalog. The optional callback sees plaintext only in memory; no text is returned from the parser helper, logged, or persisted.
3. Persist matched skill IDs, matcher/catalog versions, match method, and decision state. Do not store the resume phrase, excerpt, page text, filename, or binary.
4. Show candidates with **Confirm existing**, **Confirm learning**, and **Dismiss** actions. Pending or dismissed candidates never contribute to coverage. Confirmation creates/updates `workspace_skill_states`; learning remains excluded from completed coverage.
5. A candidate cannot overwrite a manually tracked state. If the requested state conflicts with the manual state, the user must change it in the tracked-skills section first.

Deletion rules:

- Deleting one or all resume versions removes linked candidate records. Confirmed skill state remains because the user separately affirmed it; its provenance is converted to manual and the resume reference is cleared.
- Deleting a candidate never silently removes confirmed workspace progress. If that candidate was the active resume provenance, the skill state remains and its provenance becomes manual.
- Deleting a workspace cascades all workspace-owned P2 data.
- Deleting a skill from a workspace removes only that workspace's state. It does not delete the global catalog concept or an unrelated role selection.
- Deleting or retiring a catalog concept does not erase historical progress; publish a replacement mapping and require explicit migration/review.

## 7. API proposal

Paths are relative to the existing backend API root. Workspace operations use the existing bearer-authenticated `current_user` dependency and return `404` for missing or non-owned workspaces.

| Method and path | Auth | Request/behavior |
|---|---|---|
| `GET /skill-catalog?version=current` | Public | Return published version, skill IDs, names, descriptions, categories, aliases as appropriate, and source attribution. |
| `GET /career-roles?version=current` | Public | Return all 16 independently selectable roles, proxy status, and catalog version. |
| `GET /career-roles/{role_id}/skills?version=current` | Public | Return the versioned requirement list and weights with source evidence. |
| `GET /workspaces/{id}/career-roles` | Authenticated | Return user-selected target roles; never infer these from predictions. |
| `PUT /workspaces/{id}/career-roles` | Authenticated | Idempotently replace the selected role set after validating all role IDs. |
| `GET /workspaces/{id}/skills` | Authenticated | Return the workspace skill inventory and state/provenance summaries. |
| `PUT /workspaces/{id}/skills/{skill_id}` | Authenticated | Body `{ "state": "existing" | "learning" }`; records an explicit user assertion. |
| `DELETE /workspaces/{id}/skills/{skill_id}` | Authenticated | Remove that workspace state. |
| `GET /workspaces/{id}/skill-gaps?role_id=...` | Authenticated | Return pinned version, role, weighted percentages, and required skills partitioned into existing/learning/missing. |
| `PUT /workspaces/{id}/skill-catalog-version` | Authenticated | Explicitly upgrade/rebind to a published version; return changed, retired, and replacement concepts. |
| `POST /workspaces/{id}/resume-versions` | Authenticated + existing consent | Optional `skill_matching_consent=false`; if true, locally matches against the pinned catalog and records consent/catalog metadata. |
| `GET /workspaces/{id}/resume-skill-candidates?resume_version_id=...` | Authenticated | List pending/decided candidates for the workspace or one owned resume version. |
| `POST /workspaces/{id}/resume-skill-candidates/{candidate_id}/confirm` | Authenticated | Body `{ "state": "existing" | "learning" }`; records user confirmation and candidate decision. |
| `POST /workspaces/{id}/resume-skill-candidates/{candidate_id}/dismiss` | Authenticated | Record dismissal without creating a workspace skill state. |
| `DELETE /workspaces/{id}/resume-skill-candidates/{candidate_id}` | Authenticated | Delete suggestion metadata; confirmed skill state is retained and provenance detached. |

Use `422` for malformed/unsupported states, `404` for ownership or missing-resource failures, and `409` for stale catalog versions or conflicting candidate decisions. Keep existing prediction and resume-score response fields unchanged; skill catalog IDs are separate from ML output labels.

## 8. UI proposal

Add a **Skill Gap** section to the existing workspace detail page (`/workspaces/[id]`), alongside but visually separate from manual prediction, prediction history, and resume-score versions.

- Provide a searchable multi-select of all 16 roles. It is usable before any prediction. Do not preselect the ML result; an explicit “Add suggested role” action may be offered but must require a click.
- For each selected role, show catalog version, weighted coverage, learning weight, and missing weight. Label that learning is not counted as completed coverage.
- List required skills in three groups: Existing, Learning, Missing. Let the user change a state or remove it. Include a separate “My other skills” inventory.
- Show source/proxy notes and source links on role and skill detail. Keep source attribution visible in the catalog/about view.
- In the resume upload form, show a separate local-matching opt-in for skill suggestions. Present suggestions as pending review; do not mark them existing or update percentages until confirmation.
- Deleting a resume should explain that pending suggestions from that resume are removed, while previously confirmed workspace skills remain until the user removes them.
- Preserve the current disclaimer that predictions and personality estimates are informational, and do not present personality dimensions as skills or readiness measures.

## 9. PostgreSQL and P3 compatibility

- Follow current SQLAlchemy 2.x and Alembic conventions. Use string UUIDs, timezone-aware timestamps, portable `VARCHAR` plus `CHECK` constraints, `Numeric` weights, normal foreign keys, and `ON DELETE` actions.
- Keep relationships in normalized tables. Use JSON only for ancillary source-release metadata where it is not queried as a relationship.
- Add Alembic migrations; do not rely on `create_all` in application startup. Test migrations and constraint behavior against PostgreSQL as well as SQLite.
- Add ordinary indexes for workspace foreign keys and lookup keys `(catalog_version_id, role_id)`, `(workspace_id, skill_id)`, and `(resume_version_id, skill_id)`.
- P3 roadmap items can reference stable `skill_id` and the selected catalog version, with optional links to `role_skill_requirements`. A roadmap can evolve independently of `workspace_skill_states`; completing an item can offer a user-confirmed state transition but must not mark a skill existing automatically.
- Keep existing `ResumeVersion` records, feature mapper, prediction API, and 14-value model contract untouched.

## 10. Testing strategy

### Catalog and domain unit tests

- Every current role label has exactly one stable selectable role ID; role IDs are independent of numeric model class order.
- Catalog import preserves IDs across source releases, records aliases/source releases/licenses, and does not publish an unlicensed or incomplete source record.
- Verify the role-weight normalization and exact coverage/learning/missing partition, including multiple roles, duplicate skills, rounding, and invalid empty requirements.
- Verify changing a skill state recomputes gaps for all selected roles without changing prediction data.

### API and privacy tests

- A user can select any role with no prediction; selecting a target never calls the predictor or changes prediction history.
- Workspace endpoints reject cross-user access consistently and validate role/version/skill IDs.
- Candidate creation does not create skill state; confirm/dismiss is idempotent and confirmation requires an explicit `existing` or `learning` action.
- Confirmed candidates do not overwrite existing manual states. Resume deletion removes candidates, preserves confirmed state, and clears only its nullable provenance reference. Workspace deletion cascades all P2 rows.
- Resume-derived records contain no raw text, excerpt, filename, or file bytes. Test that P1-only uploads do not create candidates and that the separate opt-in is required.
- Existing upload consent and limits remain enforced.

### Database and frontend tests

- Run migration up/down and foreign-key, uniqueness, check-constraint, and cascade/`SET NULL` tests on SQLite and PostgreSQL integration CI.
- Test browser flows for independent role selection, opt-in and candidate review, state changes, version display, and deletion behavior.
- Keep `test_feature_mapper.py`'s 14-value contract and current prediction/serving parity checks unchanged.

## 11. Part B implementation and verification

Part B publishes `skill_catalog_2026_1.json` as catalog version `2026.1`. It covers all 16 selectable roles with 49 stable skills, 50 source records, and 192 role-skill requirements. This release imports O*NET 31.0 only. ESCO 1.2.1 remains a researched source for a possible future release; no ESCO concepts are claimed as imported or mapped in this catalog.

The catalog uses the six highest unsuppressed O*NET Essential Skills importance (`IM`) values for each role and six distinct hot/in-demand software examples where available. Essential Skills use the recorded O*NET `IM` value as their raw weight; curated software examples use raw weight `1.0`, as documented in the catalog curation metadata. Raw weights are normalized per role to a deterministic total of `1.0`. Every role and skill source record carries the release, source URI, license, attribution, and modification notes.

The migration adds normalized catalog-version, role, skill, source, role-requirement, workspace catalog-binding, selected-role, and workspace-skill-state tables. Startup seeds published JSON catalog releases only after the migration schema exists. Seeding is repeatable, validates all role labels against `ROLE_MAPPING`, and rejects changed content under an already-published version checksum.

Implemented API surface:

- Public catalog reads: `GET /skill-catalog`, `GET /career-roles`, and `GET /career-roles/{role_id}/skills`, each accepting an optional catalog `version`.
- Authenticated workspace operations: `GET`/`PUT /workspaces/{workspace_id}/career-roles`; `GET /workspaces/{workspace_id}/skills`; `PUT`/`DELETE /workspaces/{workspace_id}/skills/{skill_id}`; and `GET /workspaces/{workspace_id}/skill-gaps?role_id=...`.
- Workspace role selections and skill states are independent of ML predictions. Workspace endpoints enforce ownership; a workspace is pinned to the current catalog release on first use.
- Gap responses partition required skills into `existing`, `learning`, and computed `missing`; they include plain counts, normalized weights, and weighted percentages. Only `existing` contributes to weighted coverage.

The Skill Gap workspace section supports independent role selection, manual `existing`/`learning` state changes and deletion, weighted coverage, plain counts, and visible catalog source/license details. Part C adds the separate consent-gated local matcher and candidate review flow described below.

Verification completed locally:

| Check | Result |
|---|---|
| Backend suite | 93 passed, 4 skipped; PostgreSQL cases skipped locally because `TEST_POSTGRES_URL` is unset. |
| SQLite catalog migration, seeding, and workspace tests | Passed locally. |
| PostgreSQL migration and integration tests | Passed in GitHub CI. |
| Frontend tests | 12 passed. |
| Next.js production build | Passed; emitted existing stale browser-data warnings. |
| ML training regression tests | 17 passed. |
| Serving parity | Passed; zero probability difference and zero top-1 mismatches. |
| Ruff CI rule set | Passed. |
| ML-training requirements dry-run | Passed. |
| Docker build and smoke test | Passed in GitHub CI. |

GitHub CI run [46488500300](https://github.com/TANISH-88/career-platform/actions/runs/46488500300) passed all backend, frontend, PostgreSQL integration, and Docker jobs for commit `15da3ea`. The candidate-evaluation workflow was not triggered. No holdout evaluation, candidate training, ML pipeline change, deployment, or merge was performed as part of Part B.

## 12. Part C implementation and review gate

Part C adds deterministic phrase matching over the pinned catalog's canonical/source/curated aliases. The matcher applies Unicode normalization, case folding, token boundaries, stable skill IDs, and a recorded matcher version (`catalog-phrase-v1`). It does not use Gemini output, model predictions, or the 14 ML features as skill evidence.

`POST /workspaces/{workspace_id}/resume-versions` now accepts separate `consent` (existing Gemini processing) and `skill_matching_consent` booleans. With local matching consent, the resume text is consumed in memory, then discarded; only pending candidate IDs and match metadata persist. Candidates require an explicit confirmation before creating/updating workspace skill progress. Cross-user candidate requests return 404. Removing a candidate or deleting its resume cannot erase the separately confirmed workspace skill.

Catalog relevance changes were reviewed in [the 2026.2 draft](./catalog-draft/skill_catalog_2026_2.json), verified on CI run [`47182823414`](https://github.com/TANISH-88/career-platform/actions/runs/47182823414) (commit `b4a4520`), approved by the project owner (`Tanish (Project Owner)`, `2026-12-04`), and published at [`backend/fastapi/app/catalog/skill_catalog_2026_2.json`](../../backend/fastapi/app/catalog/skill_catalog_2026_2.json) alongside immutable `2026.1`. It preserves all 49 `2026.1` skill UUIDs and all 16 role IDs, keeps 12 requirements per role, adds Machine Learning, SQL, REST API Development, and API Testing skills, adds role-specific Python/SQL/API requirements and 10 aliases, retains O*NET 31.0 CC BY 4.0 attribution with Lightcast demand counts/labels excluded, and uses version-scoped UUIDv5 source-record IDs.

Verification evidence, live Chrome browser walkthrough, and the human-review approval record are in [Part C verification](./part-c-verification.md) and [P2 browser verification](./browser-verification.md).
