# P2 Skill Gap & `2026.2` Catalog — Live Browser Verification Report

**Date:** 2026-12-04  
**Branch:** `p2/skill-gap`  
**Frontend Target:** `http://localhost:3000` (`next start` production build)  
**Backend Target:** `http://127.0.0.1:8000` (`uvicorn app.main:app` with clean Alembic-migrated SQLite DB at `e6f4a1b2c3d4`, `2026.1` and approved `2026.2` catalogs seeded)  
**Synthetic Account:** `p2_browser_verify@example.com` (zero real PII; synthetic PDF only)

---

## Verified Flows

### 1. Registration, Login & Workspace Creation
- Registered `p2_browser_verify@example.com` on `http://localhost:3000/register`, navigated to `/workspaces`, and created `"P2 Verification Workspace"` (`/workspaces/4591cf4d-c0d7-4a8b-9b7b-f2633510e686`).
- Verified session sign-in persistence across isolated Chrome contexts (`p2_verify` → `p2-verify` → `p2-verify-2` → `p2-final`).

### 2. Published `2026.2` Catalog & Independent Role Selection (Pre-Prediction)
- Confirmed **Skill Gap** section rendered **`Skill catalog version 2026.2`** prior to any ML prediction or resume upload.
- Verified `#skill-gap-role-select` lists all 16 career roles and added **`API Specialist`** and **`AI ML Specialist`** via **Add career target**.
- Confirmed initial cards showed **`0 of 12 skills`**, **`0.0%` Weighted coverage**, **`Weighted learning: 0.0% · Weighted missing: 100.0%`**, O*NET `31.0` occupation proxy attribution, and newly published `2026.2` technical skills (`Python`, `Machine Learning`, `SQL`, `REST API Development`, `API Testing`).
- Expanded **`Catalog sources and licensing`** and verified `O*NET Database 31.0`, CC BY 4.0 license link, USDOL/ETA attribution, and O*NET trademark notice.

### 3. Manual Skill State Transitions & Weighted Coverage Math
- Marked **`Critical Thinking`** as `existing`:
  - `AI ML Specialist` updated to **`14.5%`** (`1 of 12 skills`, `0 learning · 11 missing`, `Weighted missing: 85.5%`).
  - `API Specialist` updated to **`14.6%`** (`1 of 12 skills`, `0 learning · 11 missing`, `Weighted missing: 85.4%`).
- Marked **`REST API Development`** (`3.8%` role weight) as `existing`, then toggled it to `learning`:
  - `API Specialist` updated to **`14.6%` weighted coverage** (`1 of 12 skills`, **`1 learning · 10 missing`**, **`Weighted learning: 3.8% · Weighted missing: 81.7%`**) — confirming `learning` skills are excluded from completed coverage.
- Confirmed **`My tracked skills`** displayed `Critical Thinking · existing` and `REST API Development · learning`.

### 4. Dual-Consent Live Resume Upload, Deterministic Matching & Candidate Review
- Verified both consent checkboxes in **Upload Resume & Compare Career Suggestions** started unchecked (with the external Gemini free-tier data disclosure visible) and **Save Resume Version** started disabled.
- Attached `synthetic_resume.pdf` (`1833` bytes), checked both the external Google Gemini AI consent box and the separate local deterministic skill-matching consent box, and clicked **Save Resume Version**.
- Verified `v1` persisted with live Gemini (`gemini-3.5-flash-lite`) + ML (`frf_v1`) output: `Application Support Engineer` (`15.2%`), `Networking Engineer` (`12.3%`), `Project Manager` (`9.2%`), and 14 non-stub Gemini scores (`8.5, 9.0, 8.0, 8.5, 8.0, 9.0, 7.0, 8.0, 6.0, 7.5, 8.0, 5.0, 6.5, 6.5`).
- Verified **`Resume skill suggestions`** (`catalog-phrase-v1`) displayed **`Machine Learning`** and **`Python`** (`Technical skill · matched by canonical catalog name · pending`), and confirmed coverage did **not** change before explicit user confirmation.
- Clicked **Confirm existing** on **`Python`**:
  - Status updated to **`confirmed as existing`**.
  - `AI ML Specialist` updated to **`17.9%`** (`2 of 12 skills`, `0 learning · 10 missing`, `Weighted missing: 82.1%`) with `Python` (`3.4% role weight`) in `Existing (2)`.
  - `API Specialist` updated to **`18.3%`** (`2 of 12 skills`, `1 learning · 9 missing`, `Weighted learning: 3.8% · Weighted missing: 77.9%`) with `Python` (`3.8% role weight`) in `Existing (2)`.
  - `My tracked skills` added `Python · existing`.
- Clicked **Dismiss** on **`Machine Learning`**:
  - Status updated to `dismissed`; `AI ML Specialist` coverage stayed at **`17.9%`** (`10 missing`).

### 5. Resume Deletion Provenance & Full Page Reload Persistence
- Clicked **Delete** on resume version `v1` (`DELETE /api/workspaces/.../resume-versions/...` → `204`):
  - `v1` and all `Resume skill suggestions` disappeared (`0/10 versions`).
  - **`Python` remained** in `Existing (2)` for both `AI ML Specialist` (`17.9%`) and `API Specialist` (`18.3%`) and in `My tracked skills`.
  - Direct SQLite inspection (`p2_browser_verify.db`) confirmed `resume_versions = []`, `resume_skill_candidates = []`, while `workspace_skill_states` retained `Critical Thinking` (`existing`), `REST API Development` (`learning`), and `Python` (`existing`) with `provenance_kind = 'manual'` and `provenance_resume_version_id = NULL`.
- Executed full browser page reload on `/workspaces/4591cf4d-c0d7-4a8b-9b7b-f2633510e686`:
  - Session remained signed in; `Skill catalog version 2026.2`, `0/10 versions`, both target roles, exact weighted percentages (`17.9%`, `18.3%`), and all 3 tracked skills persisted cleanly.

---

## Console & Network Audit (`p2-final`)
- **Post-reload page (`includePreservedMessages: false`):** `0` console errors, `0` warnings (`2` informational Chromium form-field accessibility issues only); `36/36` network requests returned HTTP `200`.
- **Full `p2-final` session (`includePreservedRequests: true`):** `90` total network requests (`88` HTTP `200`, `1` HTTP `204` on `DELETE .../resume-versions/...`, `1` expected HTTP `401` on initial unauthenticated `POST /api/auth/refresh` on `/login`); zero unexpected console or HTTP errors.
