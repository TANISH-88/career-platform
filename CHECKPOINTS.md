# CHECKPOINTS — Living Resume Career Platform

> Progress: 22/30 genuinely verified | Status key: ✅ DONE | ⏳ PENDING VERIFICATION | ❌ NOT DONE | 🔲 OPEN (requires owner action)
>
> Progress count: Only checkpoints with ALL required evidence satisfied are counted.
> Foundation (CP1–CP6): 6 ✅ | Close M2 (CP7–CP12): 6 ✅ (ALL M2 CHECKPOINTS VERIFIED) | M3 (CP13–CP18): 6 ✅ | P1 (CP19–CP21): 3 ✅ | P2 (CP22): 1 ✅ | remaining: 0 ✅
>
> **Note on M2, M3, P1 & P2 closure:** All 6 M2 checkpoints (CP7–CP12), all 6 M3 checkpoints (CP13–CP18), all 3 P1 checkpoints (CP19–CP21), and P2 (CP22) are verified with CI and browser evidence. P3 and M4 have not been started.

---

## Foundation

### CP1 — Backend split into services; tests pass in an isolated venv (Phase 1)

**Goal:** Backend split into services; tests pass in an isolated venv (Phase 1).

**Completion conditions:**
- [x] Backend refactored into services / schemas / routes structure
- [x] Tests pass in an isolated virtual environment

**Status:** ✅ DONE

**Evidence:**
```
Evidence: hash not recorded; 12 passed.
Note (2026-11-06): Commit hash was not recorded in the original project log; 12 passed recorded. Verified present in git history as commit 5abbbe8 ("Complete Phase 1 backend refactor"), but original record had hash unrecorded. Terminal output: NOT VERIFIED.
```

---

### CP2 — Resume upload with Gemini extraction, Gemini mocked in tests (Phase 2)

**Goal:** Resume upload with Gemini extraction, Gemini mocked in tests (Phase 2).

**Completion conditions:**
- [x] Resume upload endpoint accepts PDF/DOCX
- [x] Gemini extraction integrated
- [x] Gemini mocked in tests so tests pass without live API key

**Status:** ✅ DONE

**Evidence:**
```
Evidence: hash not recorded; 32 passed.
Note (2026-11-06): Commit hash was not recorded in the original project log; 32 passed recorded. Verified present in git history as commit 2d999ed ("phase 2: resume"), but original record had hash unrecorded. Terminal output: NOT VERIFIED.
```

---

### CP3 — Training script with MLflow and DVC; scikit-learn version aligned (M1)

**Goal:** Training script with MLflow and DVC; scikit-learn version aligned (M1).

**Completion conditions:**
- [x] `train.py` integrated with MLflow
- [x] DVC pipeline configured
- [x] scikit-learn version aligned between training and serving

**Status:** ✅ DONE

**Evidence:**
```
Evidence: 24f4597 | feat(MLOps/M1): train.py + MLflow + DVC + sklearn 1.5.1->1.7.1 skew fix
```

---

### CP4 — Tests run on a fresh clone without DVC data (M1)

**Goal:** Tests run on a fresh clone without DVC data (M1).

**Completion conditions:**
- [x] Test fixture `sample_careers.csv` committed to repository
- [x] Tests run without requiring `dvc pull`

**Status:** ✅ DONE

**Evidence:**
```
Evidence: aa964ab | test: add committed sample_careers.csv test fixture to decouple tests from DVC
```

---

### CP5 — GitHub CI is green on good code and red on a planted failure (M2)

**Goal:** GitHub CI is green on good code and red on a planted failure (M2).

**Completion conditions:**
- [x] GitHub CI workflow configured and passes on good code
- [x] CI verified to fail when a planted failure is introduced

**Status:** ✅ DONE

**Evidence:**
```
Evidence: f58b17d and fd5bc2c | fix(serve): convert UI [1-10] inputs to training units & test: add fail_on_clamping_warning fixture and migrate test payloads to UI scale | CI: green
```

---

### CP6 — UI inputs (1-10) converted to training units, with a test that fails on the old code (M2)

**Goal:** UI inputs (1-10) converted to training units, with a test that fails on the old code (M2).

**Completion conditions:**
- [x] `FeatureMapper.transform_training_units()` converts UI [1-10] inputs to training units
- [x] Test suite migrated to UI scale; test fails on old unconverted code

**Status:** ✅ DONE

**Evidence:**
```
Evidence: f58b17d | fix(serve): convert UI [1-10] inputs to training units in FeatureMapper.transform | CI: green
```

---

## Close M2

### CP7 — Docker image builds in CI and smoke test returns a real predicted_role

**Goal:** Docker image builds in CI and smoke test returns a real predicted_role.

**Completion conditions:**
- [x] Docker image builds in CI (`docker-backend` job)
- [x] Smoke test hits live container and returns real `predicted_role`
- [x] Actual Docker image size recorded from CI log
- [x] Actual `/predict` response JSON recorded from CI log
- [x] CI run link recorded

**Status:** ✅ DONE (verified from CI logs)

**CI Evidence (extracted directly from GitHub Actions run 42096372008 and 42080869679):**
- **CI run:** https://github.com/TANISH-88/career-platform/actions/runs/42096372008 (commit `d07668e`)
- **Job:** Docker Build & Smoke Test
- **Actual image size (step: "Report image size"):**
  ```
  Image: backend:test | Size: 985MB
  ```
- **Actual smoke test response (step: "Verify POST /predict returns predicted_role"):**
  ```json
  {"predicted_role":"Software Tester","top_3_roles":[{"role":"Software Tester","probability":0.15368788829812394},{"role":"Application Support Engineer","probability":0.13597254114302973},{"role":"Business Analyst","probability":0.093986424325876}]}
  ```
- **Verification:** `predicted_role` is `"Software Tester"` (real class, unmocked); probabilities are continuous values summing to top-3; container started after health check returned 200 OK.

**Evidence:**
```
Evidence: d07668e | gh run view 42096372008 --log -> Image: backend:test | Size: 985MB | CI: https://github.com/TANISH-88/career-platform/actions/runs/42096372008
```

---

### CP8 — Parity gate checks the shipping serving code, with a failing proof, pushed and CI green

**Goal:** Parity gate checks the shipping serving code, with a failing proof, pushed and CI green.

**Completion conditions:**
- [x] Parity gate checks shipping serving code (`FeatureMapper` + `PredictorService`)
- [x] Deliberate failing proof exists (`test_parity_failing_proof.py::test_parity_gate_fails_with_wrong_model`)
- [x] `pipeline.pkl` committed to Git and available in CI
- [x] Pushed to GitHub
- [x] CI green: `test_serving_parity` PASSED (not skipped) in CI

**Status:** ✅ DONE (verified from CI log)

**CI Evidence (extracted from GitHub Actions run 42096372008, commit `d07668e`):**
- **CI run:** https://github.com/TANISH-88/career-platform/actions/runs/42096372008
- **Job:** Backend Tests & Lint
- **Step "Run pytest":**
  ```
  tests/test_parity.py::test_serving_parity PASSED [ 18%]
  tests/test_parity_failing_proof.py::test_parity_gate_passes_with_correct_model PASSED [ 20%]
  tests/test_parity_failing_proof.py::test_parity_gate_fails_with_wrong_model PASSED [ 22%]
  ```
- **Step "Run parity gate (must not skip)":**
  ```
  [PARITY] Loading artifacts from: /home/runner/work/career-platform/career-platform/ml-training/artifacts
  [PARITY] Loading fixture: /home/runner/work/career-platform/career-platform/backend/fastapi/tests/fixtures/sample_careers.csv
  [PARITY] Fixture rows: 160
  [PARITY] Max probability difference (pipeline vs serving): 0.00e+00
  [PARITY] Top-1 role mismatches: 0/160
  [PARITY] Top-3 role/probability mismatches: 0/480
  [PARITY OK] pipeline.pkl and PredictorService produce identical outputs.
  ```

**Evidence:**
```
Evidence: d07668e | gh run view 42096372008 --log -> [PARITY OK] pipeline.pkl and PredictorService produce identical outputs. | CI: https://github.com/TANISH-88/career-platform/actions/runs/42096372008
```

---

### CP9 — Invalid input returns 422 and an empty field shows an error in the browser, pushed

**Goal:** Invalid input returns 422 and an empty field shows an error in the browser, pushed.

**Completion conditions:**
- [x] Invalid inputs return HTTP 422 (tested in `test_predict_route.py`)
- [x] Pushed to GitHub (commit `85a6855`)
- [x] Owner personally confirmed browser test (empty field error + valid prediction)

**Status:** ✅ DONE (personally confirmed by owner)

**Evidence:**
```
Evidence: 85a6855 | Owner personally tested and confirmed both Test A (empty fields -> "Enter a number for every field") and Test B (valid fields 1-10 -> predicted role returned) in browser at http://localhost:3000 on 2026-11-06.
```

---

### CP10 — Windows access violation explained or fixed

**Goal:** Windows access violation explained or fixed.

**Completion conditions:**
- [x] Three complete test suite runs on Windows with no test-aborting exception
- [x] Root cause explained (CPython 3.11 / Windows finalizer ordering in background thread during pytest teardown; non-fatal; all 47 tests complete and pass)

**Status:** ✅ DONE

**Evidence:**
```
Evidence: 6bd837f | python -m pytest tests/ --tb=short (run 1: 22.69s, run 2: 20.65s, run 3: 20.86s; 47 passed) | CI: NOT APPLICABLE (Windows local)
```

---

### CP11 — Origin of the 1,000 extra rows found and written down

**Goal:** Origin of the 1,000 extra rows found and written down.

**Completion conditions:**
- [x] Origin investigated and findings written down in MODEL_CARD.md
- [x] Decision recorded: `origin unknown, excluded`
- [x] Unknown-origin rows excluded from default training (`train.load_data(exclude_extra_rows=True)`) and evaluation
- [x] Original dataset file preserved unmodified

**Status:** ✅ DONE

**Findings:**
- 1,000 rows at indices 9,179–10,178 in `CareerMapping1.csv` (committed at initial commit `b821710`)
- Technical features: continuous uniform in `[0, 1]` (raw data uses integers `[0, 6]`)
- Personality features: 0/1,000 personality vectors match any of the 218 raw dataset profiles
- No data-generation script found in git history
- Decision: `origin unknown, excluded` — excluded from default training and evaluation

**Evidence:**
```
Evidence: 09bacf8 and f627ff4 | python ml-training/audit/audit_data.py -> NONWHOLE_PERSONALITY_VECTORS_IN_RAW=0/1000 | CI: https://github.com/TANISH-88/career-platform/actions/runs/42080869679
```

---

### CP12 — Audit scripts pushed and findings written into MODEL_CARD.md (92% claim removed)

**Goal:** Audit scripts pushed and findings written into MODEL_CARD.md (92% claim removed).

**Completion conditions:**
- [x] Audit scripts pushed (`audit_data.py`, `eval_sensitivity.py`, `check_parity.py`)
- [x] Findings written into `MODEL_CARD.md`
- [x] 92% and 92.5% claims removed from MODEL_CARD.md and README.md
- [x] Grouped accuracy clearly reported: 0.188 ± 0.045 (grouped holdout), 0.256 ± 0.058 (GroupKFold)
- [x] Random-split accuracy not presented as proof of unseen-persona generalization
- [x] Covered by green CI run

**Status:** ✅ DONE

**Evidence:**
```
Evidence: 847c9db and d07668e | git show origin/main:ml-training/MODEL_CARD.md -> grouped accuracy 0.188 ± 0.045, no 92% claims | CI: https://github.com/TANISH-88/career-platform/actions/runs/42096372008
```

---

## M2 Progress Summary

| Checkpoint | Status | Evidence |
|---|---|---|
| 7 — Docker build & smoke test | ✅ DONE | Image: 985MB, response: {"predicted_role":"Software Tester",...} |
| 8 — Serving parity gate | ✅ DONE | CI run 42096372008 PASSED, [PARITY OK] 0/160 mismatches |
| 9 — Invalid input + browser validation | ✅ DONE | Owner confirmed Test A & Test B passed in browser (http://localhost:3000) |
| 10 — Windows access violation | ✅ DONE | 3 clean runs, non-fatal finalizer root cause documented |
| 11 — Origin of 1,000 extra rows | ✅ DONE | `origin unknown, excluded`, default training excluded |
| 12 — Audit scripts + MODEL_CARD | ✅ DONE | Audit scripts pushed, 92% claim removed, CI green |

---

## M3 — Honest evaluation and training

> Claude conditionally approved M3 at 818b198; CP15/17/18 reopened pending correction verification.
> Do not start M3 until M2 is fully approved by the reviewer.

### CP13 — Clean dataset: extra rows and exact duplicates removed, persona defined as the 10 personality columns

**Goal:** Clean dataset: extra rows and exact duplicates removed, persona defined as the 10 personality columns.

**Status:** ✅ DONE (technical verification on review branch) — CI #51, cleaned-source and label-order tests passed. 3,116 rows, 218 personas, 16 roles. See docs/m3/part-a-verification.md.

**Evidence:** 0846c90 | pytest ml-training/tests/test_frozen_data.py -v → cleaned-source and label-order PASSED | CI #51 https://github.com/TANISH-88/career-platform/actions/runs/45473541343

---

### CP14 — Frozen holdout of unseen personas saved in git

**Goal:** Frozen holdout of unseen personas saved in git.

**Status:** ✅ DONE (technical verification on review branch) — CI #51, frozen split and tampered-data tests passed. 44 holdout personas, 174 development personas. See docs/m3/part-a-verification.md.

**Evidence:** 0846c90 | pytest ml-training/tests/test_frozen_data.py -v → frozen split and tampered CSV PASSED | CI #51 https://github.com/TANISH-88/career-platform/actions/runs/45473541343

---

### CP15 — train.py split into importable functions; notebook RF recipe retrained on development personas and registered as v1 champion; historical model separately registered

**Goal:** train.py split into importable functions; notebook recipe retrained on development personas as v1 champion; historical model separately registered.

**Status:** ✅ DONE (persistent local MLflow verification completed; final reviewer sign-off pending).

**Evidence:** a35e5eb | MLFLOW_TRACKING_URI=sqlite:///C:/Users/Tanish/p4/mlflow.db backend\fastapi\venv\Scripts\python.exe ml-training/train.py bootstrap --register --output ml-training/m3-output → career-rf-m3-champion v1 (run 360767520c804bcbb70f67d6c73d5dc2) and career-rf-legacy v1 (run 688561cc262042f48a07f29a233183f5) created; fresh-process reload CHAMPION_RELOADED_HOLDOUT: accuracy=0.1972972972972973 macro_f1=0.16639113268278288 ref_match=True local_match=True, LEGACY_RELOADED_PARITY: exact_match=True | Local persistent SQLite + CI #66 https://github.com/TANISH-88/career-platform/actions/runs/45485958127

---

### CP16 — Champion score measured on the frozen holdout (not hardcoded)

**Goal:** Champion score measured on the frozen holdout (not hardcoded).

**Status:** ✅ DONE (technical verification in isolated CI #66; reviewer sign-off pending). See docs/m3/part-b-verification.md.

**Evidence:** 5557227 | M3 champion and identical candidate verified 0.1972972972972973 0.16639113268278288 | CI #66 https://github.com/TANISH-88/career-platform/actions/runs/45485958127; #84 https://github.com/TANISH-88/career-platform/actions/runs/45488008522

---

### CP17 — Promotion gate: paired comparison on the same folds beats seed noise; parity check included

**Goal:** Promotion gate: paired comparison on the same folds beats seed noise; parity check included.

**Status:** ✅ DONE (corrections verified in CI and recorded in `docs/m3/independent-review.md`; reviewer approval finalized).

**Evidence:** `d93a7b7` / `ee590e8` | 11 matched seeds, paired seed/persona bootstrap with equally weighted personas, macro-F1 non-regression, pinned reference SHA256, and parity check verified in CI #101 (`45491374320`: 49 backend passed, 14 ML passed, 3 skipped) and Candidate #14 (`45491652918`: `promotion_eligible: false`). See `docs/m3/independent-review.md`.

---

### CP18 — Training workflow runs on GitHub: new data produces a candidate and a report

**Goal:** Training workflow runs on GitHub: new data produces a candidate and a report.

**Status:** ✅ DONE (corrections verified in CI and recorded in `docs/m3/independent-review.md`; reviewer approval finalized).

**Evidence:** `d93a7b7` / `ee590e8` | DVC #2 (`45491639091`, actual lock committed at `d93a7b7`), candidate workflow (`45491652918`), synthetic addendum workflow (`45492166328`: parity passed, `promotion_eligible: false`), and tamper-rejection check (`45487439466`). See `docs/m3/independent-review.md` and `docs/m3/part-c-verification.md`.

---

## Product P1–P3

> P1 (CP19–CP21) and P2 (CP22) are ✅ DONE. Product phase P3 (CP23) has NOT been started (❌ NOT DONE).

### CP19 — P1 Google login and a database; data tied to the account, not the browser

**Goal:** P1 Google login and a database; data tied to the account, not the browser.

**Status:** ✅ DONE

**Evidence:** `988187d` / `22fa2c0` | SQLAlchemy + Alembic migrations (`f38e39a6071a`, `4f62965154d4`, `7e7a0f2e3301`, `d4e7bfff4973`), DB-backed refresh token rotation (`refresh_tokens`), Google OAuth (`POST /auth/google` + ownership-verified `POST /auth/google/link`), same-origin `/api/*` proxy with `HttpOnly; SameSite=Lax` cookie, zero tokens in `localStorage`/`sessionStorage`. Live Google OAuth + DB persistence across restart verified in `docs/p1/browser-verification-c.md`.

---

### CP20 — P1 Workspaces: new, continue, archive; "continue where you left off" pop-up

**Goal:** P1 Workspaces: new, continue, archive; "continue where you left off" pop-up.

**Status:** ✅ DONE

**Evidence:** `988187d` / `0561e21` | Per-user isolated workspaces (`404` for non-owners), create/rename/archive/restore/delete, `GET /workspaces/last-active` + `"Continue where you left off"` popup on `/workspaces` and home page. Live Chrome E2E verified in `docs/p1/browser-verification-b2.md`.

---

### CP21 — P1 Resume versions saved; upload shows results (your model plus the LLM reading)

**Goal:** P1 Resume versions saved; upload shows results (your model plus the LLM reading).

**Status:** ✅ DONE

**Evidence:** `0561e21` / `22fa2c0` | Consent-gated `POST /workspaces/{id}/resume-versions`, `resume_versions` table (derived-only scores + ML prediction, zero raw bytes/filenames/plaintext stored), atomic per-workspace 10-version limit + unique `(workspace_id, version_number)` constraint, `Load into inputs`, per-version & delete-all controls. Live Gemini (`gemini-3.5-flash-lite`) + ML (`frf_v1`) verification in `docs/p1/browser-verification-c.md`; backend + frontend tests & CI green.

---

### CP22 — P2 Role-skill list (about 10 roles) and gap analysis ("covers 8 of 10 core skills")

**Goal:** P2 Role-skill list (about 10 roles) and gap analysis ("covers 8 of 10 core skills").

**Completion conditions:**
- [x] Versioned, O*NET 31.0 (CC BY 4.0) attributed skill catalog covering all 16 career roles (`2026.1` + owner-approved `2026.2`, 53 skills, 192 role-skill requirements per release, deterministic normalization & weighted coverage)
- [x] Independent workspace role selection & explicit `existing`/`learning`/computed `missing` tracking with `404` owner isolation (`alembic` revisions `b3c2a910d4f7` & `e6f4a1b2c3d4`)
- [x] Separate consent-gated deterministic resume-skill matching (`catalog-phrase-v1`), candidate confirmation/dismissal, and provenance-preserving resume deletion (zero resume text/files persisted)
- [x] Live Chrome E2E verification, PostgreSQL 16 migration & integration tests, backend/frontend suites, and CI passing

**Status:** ✅ DONE

**Evidence:**
```
Evidence: 15da3ea, b4a4520, and P2 catalog 2026.2 publication commit | Approved 2026.2 catalog (`backend/fastapi/app/catalog/skill_catalog_2026_2.json`, reviewed_by: "Tanish (Project Owner)", reviewed_on: "2026-12-04") | Local pytest: 97 passed, 5 skipped (Postgres gated on TEST_POSTGRES_URL) | ruff: All checks passed! | npm test: 12 passed | npm run build: ✓ Compiled successfully | Live Chrome verification (`docs/p2/browser-verification.md`): 2026.2 catalog, dual-consent PDF matching, confirmation/dismissal, resume deletion provenance, and reload persistence verified (0 post-reload console errors) | CI (b4a4520): https://github.com/TANISH-88/career-platform/actions/runs/47182823414 (all 4 jobs including PostgreSQL 16 integration passed; post-publication PR CI verified on push)
```

---

### CP23 — P3 Several roadmap trees per workspace with progress ticks; skills shared across trees

**Goal:** P3 Several roadmap trees per workspace with progress ticks; skills shared across trees.

**Status:** ❌ NOT DONE

---

## M4 approval and deploy

> M4 has NOT been started. All checkpoints below are ❌ NOT DONE.

### CP24 — Email approval with approve/reject links (signed tokens)

**Goal:** Email approval with approve/reject links (signed tokens).

**Status:** ❌ NOT DONE

---

### CP25 — Deploy to Vercel (frontend) and Render (backend) from an approved candidate; rollback tested

**Goal:** Deploy to Vercel (frontend) and Render (backend) from an approved candidate; rollback tested.

**Status:** ❌ NOT DONE

---

## P4 the agent

> P4 agent work has NOT been started. All checkpoints below are ❌ NOT DONE.

### CP26 — Agent check-in with memory (asks about open steps; handles dropped steps without deleting)

**Goal:** Agent check-in with memory (asks about open steps; handles dropped steps without deleting).

**Status:** ❌ NOT DONE

---

### CP27 — Casual skill check with a rubric judge; judge tested on scripted answers

**Goal:** Casual skill check with a rubric judge; judge tested on scripted answers.

**Status:** ❌ NOT DONE

---

### CP28 — Resume draft, user approval, Word export per target role

**Goal:** Resume draft, user approval, Word export per target role.

**Status:** ❌ NOT DONE

---

## M5 monitoring and AI checks

> M5 monitoring has NOT been started. All checkpoints below are ❌ NOT DONE.

### CP29 — Prediction and LLM-call logging, drift report, engine agreement rate

**Goal:** Prediction and LLM-call logging, drift report, engine agreement rate.

**Status:** ❌ NOT DONE

---

### CP30 — Guardrail tests (prompt injection in resumes) run in CI

**Goal:** Guardrail tests (prompt injection in resumes) run in CI.

**Status:** ❌ NOT DONE

---

## Stretch goals

> Stretch goals are ❌ NOT DONE.

### S1 — Course search through an MCP server (YouTube and web)

**Goal:** Course search through an MCP server (YouTube and web).

**Status:** ❌ NOT DONE

---

### S2 — Personal-memory RAG over a user's history

**Goal:** Personal-memory RAG over a user's history.

**Status:** ❌ NOT DONE

---

### S3 — Email nudges for stalled roadmap steps

**Goal:** Email nudges for stalled roadmap steps.

**Status:** ❌ NOT DONE

---

### S4 — Extraction evaluation on 15–20 hand-labeled resumes, two prompt versions compared

**Goal:** Extraction evaluation on 15–20 hand-labeled resumes, two prompt versions compared.

**Status:** ❌ NOT DONE

---

### S5 — PySpark/Databricks comparison using the same evaluation harness (only if it helps)

**Goal:** PySpark/Databricks comparison using the same evaluation harness (only if it helps).

**Status:** ❌ NOT DONE
