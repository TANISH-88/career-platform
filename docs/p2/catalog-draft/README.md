# Skill Catalog `2026.2` — Review Record (APPROVED & PUBLISHED)

- **Draft Snapshot:** [`skill_catalog_2026_2.json`](./skill_catalog_2026_2.json) *(pre-publication draft retained for audit history)*
- **Published Catalog:** [`backend/fastapi/app/catalog/skill_catalog_2026_2.json`](../../../backend/fastapi/app/catalog/skill_catalog_2026_2.json)
- **Version:** `2026.2` (`id`: `41c6d386-1dfd-559b-926f-462999d96d08`)
- **Current Status:** `published` (`curation.status`: `approved`, `reviewed_by`: `Tanish (Project Owner)`, `reviewed_on`: `2026-12-04`)
- **Publication Note:** Carried-over `role_source_records` (16) and `skill_source_records` (50) received deterministic version-scoped UUIDv5 primary keys so immutable `2026.1` and `2026.2` rows coexist cleanly in SQLite and PostgreSQL while all 49 `skill_id`s and 16 `role_id`s remain identical.

---

## 1. Summary Diff vs. Published `2026.1`

| Metric | `2026.1` (Published) | `2026.2` (Draft) | Change |
|---|---:|---:|---|
| Roles | 16 | 16 | Preserved all 16 `role_id`s |
| Skills | 49 | 53 | +4 curated technical skills (all `2026.1` UUIDs preserved) |
| Skill Sources | 50 | 57 | +7 CC BY 4.0 attributed source records |
| Role-Skill Requirements | 192 (12/role) | 192 (12/role) | Updated 6 technical roles; 10 other roles unchanged |
| Skill Aliases | 0 | 10 | +8 aliases on new skills, +2 aliases on `technical:software-python` |

**Validation Check:** Simulating `status = "published"` against `_validate_catalog()` in `backend/fastapi/app/services/skill_catalog_seed.py` passes all role coverage, stable-ID, attribution, and weight checks (`test_2026_2_catalog_covers_all_roles_and_stays_unpublished` also verifies draft constraints).

---

## 2. Proposed New Skills & Aliases

All existing `2026.1` skill IDs remain identical. Four technical skills and ten case-folded English aliases are proposed:

| Skill Key | Canonical Name | Stable `skill_id` | Proposed Aliases | Source Record Context |
|---|---|---|---|---|
| `technical:machine-learning` | Machine Learning | `4c0a8dd0-4f10-5ac4-9398-b99136b8f90e` | `machine-learning` | O*NET Data Scientists (`15-2051.00`), curated domain skill |
| `technical:database-sql` | SQL | `8db749e5-9ee5-5598-8fab-d8e4683c6a4b` | `structured query language`, `Structured Query Language SQL` | O*NET DBAs (`15-1242.00`), Data Scientists (`15-2051.00`), Software Developers (`15-1252.00`), Systems Analysts (`15-1211.00`) |
| `technical:rest-api-development` | REST API Development | `666120ea-f071-5aa8-942f-30244d2ee273` | `REST API`, `RESTful API`, `RESTful APIs` | O*NET Software Developers (`15-1252.00`), curated specialization |
| `technical:api-testing` | API Testing | `a1f36c0c-a3aa-521b-9cc3-871d5912cbed` | `API tests`, `API test automation` | O*NET QA Analysts & Testers (`15-1253.00`), curated specialization |
| `technical:software-python` *(existing)* | Python | *(unchanged)* | `Python 3`, `Python programming` | O*NET 31.0 Software Skills (`2.E.7.e`) |

---

## 3. Proposed Role Requirement Swaps (6 Roles Modified, 12 Requirements Kept)

Each modified role keeps its 6 O*NET Essential Skills (`IM`-weighted) untouched and updates only technical workplace/domain entries (`raw_weight: 1.0`):

- **`ai-ml-specialist`**:
  - Removed: `Apache Hadoop`, `C++`, `Microsoft Azure`
  - Added: `Python`, `Machine Learning`, `SQL`
- **`api-specialist`**:
  - Removed: `Atlassian JIRA`, `C`, `C++`, `C#`
  - Added: `Python`, `SQL`, `REST API Development`, `API Testing`
- **`application-support-engineer`**:
  - Removed: `Microsoft PowerPoint`, `Microsoft SharePoint`
  - Added: `SQL`, `REST API Development`
- **`database-administrator`**:
  - Removed: `Apache Hadoop`, `Apache Kafka`
  - Added: `SQL`, `Python`
- **`software-developer`**:
  - Removed: `Atlassian JIRA`, `C`, `C++`, `C#`
  - Added: `Python`, `SQL`, `REST API Development`, `Git`
- **`software-tester`**:
  - Removed: `C++`, `C#`
  - Added: `REST API Development`, `API Testing`

---

## 4. Licensing, Weighting & Boundary Compliance

- **O*NET 31.0 Attribution & Trademark:** Retained USDOL/ETA CC BY 4.0 license (`https://creativecommons.org/licenses/by/4.0/`), modification disclosures, and O*NET trademark notice.
- **No Lightcast / Job-Posting Data:** O*NET OnLine demand labels/counts (Lightcast) are explicitly excluded.
- **Weight Transparency:** O*NET Essential Skills retain source `Importance (IM)` raw weights (`onet_importance_im_v1`); curated role-domain skills use raw weight `1.0` (`curated_role_domain_skill_v1`), not presented as an O*NET rating.
- **Personality Boundary:** All new skills are observable technical skills (`kind: "technical"`); zero ML personality/values dimensions are imported.

---

## 5. Human Reviewer Sign-Off Checklist (Approved `2026-12-04`)

- [x] Confirm new stable `skill_id` UUIDs, canonical names, descriptions, and `kind: "technical"` classification.
- [x] Verify proposed aliases and token-normalization behavior produce no false positives against resume text.
- [x] Approve or adjust the 12-skill requirement sets across the 6 modified roles above.
- [x] Approve raw weight `1.0` (`curated_role_domain_skill_v1`) for curated domain additions vs. source `IM` weights.
- [x] Verify O*NET 31.0 CC BY 4.0 attribution, modification statements, and absence of Lightcast demand metrics.
- [x] Record reviewer name/date and rationale in the release metadata and publish `backend/fastapi/app/catalog/skill_catalog_2026_2.json` (`reviewed_by: "Tanish (Project Owner)"`, `reviewed_on: "2026-12-04"`).
