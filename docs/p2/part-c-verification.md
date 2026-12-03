# P2 Part C Verification Report

**Branch:** `p2/skill-gap`  
**Status:** Implemented & verified locally; **2026.2 catalog kept in `draft` pending human review.**

---

## 1. Scope Implemented

Part C completes resume-derived skill candidate matching, explicit user confirmation/dismissal workflows, provenance-preserving deletion rules, and the isolated `2026.2` draft catalog:

1. **Deterministic Local Skill Matcher (`backend/fastapi/app/services/skill_matching.py`):**
   - Implements Unicode normalization, case-folding, and punctuation/token-boundary matching (`catalog-phrase-v1`) over the workspace's pinned published catalog (`canonical`, `source`, and `curated` aliases).
   - Consumes extracted resume text only transiently in memory during upload; zero raw text, filenames, excerpts, or file bytes are logged or persisted.
   - Never reads Gemini scores, ML predictions, or the 14 ML feature inputs as skill evidence.
2. **Schema & Migration (`backend/fastapi/alembic/versions/e6f4a1b2c3d4_p2_resume_skill_candidates.py`, `app/db/models.py`):**
   - Adds `skill_suggestions_consented_at` and `skill_suggestions_catalog_version_id` to `resume_versions`, plus unique constraint `uq_resume_versions_workspace_id` (`workspace_id`, `id`).
   - Adds `provenance_kind` (`manual` / `resume_confirmed`) and `provenance_resume_version_id` (`ON DELETE SET NULL`) to `workspace_skill_states`.
   - Creates `skill_aliases` and `resume_skill_candidates` with composite FK `(workspace_id, resume_version_id)` (`ON DELETE CASCADE`) and CHECK/UNIQUE constraints portable across SQLite and PostgreSQL.
3. **Consent-Gated API & Provenance Rules (`app/routes/workspaces.py`, `app/routes/skill_gap.py`, `app/services/skill_gap_service.py`):**
   - `POST /workspaces/{id}/resume-versions` accepts independent `consent` (Gemini scoring) and `skill_matching_consent` (local catalog matching, default `false`). P1-only uploads do not populate `resume_skill_candidates`.
   - Adds `GET /workspaces/{id}/resume-skill-candidates`, `POST /workspaces/{id}/resume-skill-candidates/{candidate_id}/confirm`, `POST /workspaces/{id}/resume-skill-candidates/{candidate_id}/dismiss`, and `DELETE /workspaces/{id}/resume-skill-candidates/{candidate_id}` with strict `404` owner isolation.
   - Confirmed candidates cannot silently overwrite manually tracked states (`409` conflict guard). Deleting a resume version or candidate removes candidate rows while keeping user-confirmed `workspace_skill_states` intact (converting provenance to `manual` and clearing `provenance_resume_version_id`).
4. **Frontend UI & Client (`my-app/app/components/WorkspaceResumeVersions.jsx`, `SkillGap.jsx`, `lib/apiClient.mjs`):**
   - Separate unchecked local-matching consent toggle on resume upload, pending candidate review actions (`Confirm existing`, `Confirm learning`, `Dismiss`, `Delete`), and explicit deletion/provenance messaging.
5. **2026.2 Draft Catalog (`docs/p2/catalog-draft/skill_catalog_2026_2.json`, `docs/p2/catalog-draft/README.md`):**
   - Stored outside `backend/fastapi/app/catalog/` with `status: "draft"` and `curation.status: "pending_human_review"`. Runtime seeding rejects drafts; published API continues serving `2026.1` exclusively until human approval.

---

## 2. Verification Results (Local Run Prior to Commit)

| Check | Command | Observed Result |
|---|---|---|
| Backend Pytest (SQLite + unit/route/draft tests) | `backend\fastapi\venv\Scripts\python.exe -m pytest tests/ -v --tb=short` (from `backend/fastapi`) | **`96 passed, 5 skipped`** (`test_postgres_integration.py` skipped locally because `TEST_POSTGRES_URL` is unset) |
| Catalog `2026.2` Draft Isolation & Schema Guard | `test_2026_2_catalog_covers_all_roles_and_stays_unpublished` + simulated `_validate_catalog` check | **Passed** (`status: draft`, excluded from `CATALOG_DIR`, `_load_catalog` rejects draft; schema/attribution/weights valid) |
| Ruff Lint | `backend\fastapi\venv\Scripts\python.exe -m ruff check --select E9,F63,F7,F82 backend/fastapi` | **`All checks passed!`** |
| ML Training Regression Tests | `backend\fastapi\venv\Scripts\python.exe -m pytest ml-training/tests/ -v` | **`17 passed`** |
| Serving Parity Gate | `backend\fastapi\venv\Scripts\python.exe ml-training/check_parity.py` | **`[PARITY OK]`** (`0.00e+00` max prob diff, `0/160` top-1 mismatches) |
| Frontend Unit Tests | `npm test` (in `my-app`) | **`12 passed, 0 failed`** |
| Frontend Production Build | `npm run build` (in `my-app`) | **`✓ Compiled successfully`** (`7/7` routes) |

> **PostgreSQL Integration & Full CI:** `backend/fastapi/tests/test_postgres_integration.py` (5 PostgreSQL tests including `test_postgres_resume_skill_confirmation_and_resume_deletion_provenance`) and `alembic upgrade head` against PostgreSQL 16 execute in the GitHub Actions `postgres-integration` job on push (Docker Desktop daemon is not active locally).

---

## 3. Human Review Checklist (`2026.2` Catalog Draft)

Before publishing `2026.2` in a future reviewed change (do **not** publish in Part C):
- Review [`docs/p2/catalog-draft/README.md`](./catalog-draft/README.md) and [`docs/p2/catalog-draft/skill_catalog_2026_2.json`](./catalog-draft/skill_catalog_2026_2.json).
- Verify the 4 added skills (`Machine Learning`, `SQL`, `REST API Development`, `API Testing`), 10 aliases, 6 updated technical roles, equal raw weight `1.0` (`curated_role_domain_skill_v1`), and O*NET 31.0 CC BY 4.0 attribution.
- Record `reviewed_by` and `reviewed_on` when approved.
