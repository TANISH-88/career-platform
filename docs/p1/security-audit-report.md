# P1 Security and Privacy Audit Report (Updated — Post-Merge `main` at `2ed4395`)

**Audit Scope:** Security and privacy audit against `main` (`2ed4395`, which merged P1 PR #4) and hardening on `p1/security-hardening`.  
**Baseline Commit:** `2ed4395` (`Merge pull request #4 from TANISH-88/p1/accounts`).  
**Updated Status:** Corrections applied to AUD-06 and AUD-10 reflecting merged `main` state; security hardening implementations tracked under P1 Hardening Part A and Part B.

---

## Executive Summary & Findings Matrix

| ID | Severity | Area | Status | Summary & Evidence |
|---|---|---|---|---|
| **AUD-01** | **High** | Gemini Timeout / DoS | **RESOLVED (Part A)** | Explicit 15s timeout configured via `types.HttpOptions(timeout=GEMINI_TIMEOUT_MS)` on both `genai.Client` init and `GenerateContentConfig.http_options`. Upstream errors safely wrapped in `GeminiUnavailableError` with sanitized user messages. |
| **AUD-02** | **Medium** | Prompt Injection | **RESOLVED (Part A)** | Untrusted resume text structurally isolated using system instruction (`_SYSTEM_INSTRUCTION`), `<untrusted_resume_text>` tags, and closing-tag neutralization. Strict field-by-field validation of all 14 scores (rejects null, non-numeric, NaN, +/-Inf). |
| **AUD-03** | **Medium** | Resource Exhaustion | **RESOLVED (Part A)** | Enforced `MAX_PDF_PAGES = 20`, `MAX_DOCX_ZIP_ENTRIES = 200`, `MAX_DOCX_UNCOMPRESSED_BYTES = 20 MB`, `MAX_DOCX_PARAGRAPHS = 2000`, `MAX_EXTRACTED_TEXT_CHARS = 50000`, and streaming upload cap via `read_bounded_upload()`. |
| **AUD-04** | **Medium** | Anonymous Consent | **RESOLVED (Part A)** | Explicit consent required on anonymous `POST /parse-resume` (`consent: bool = Form(default=False)`) returning 422 if false; UI includes required consent checkbox explaining external Gemini processing. |
| **AUD-05** | **Medium** | Distributed Rate Limiting | **DEFERRED (M4)** | Per project roadmap, distributed rate limiting via Redis is explicitly scheduled for M4. Process-local rate limiting remains active. |
| **AUD-06** | **Medium** | Docker Proxy Headers | **CLOSED (Resolved on `main`)** | **Correction:** `infra/docker/Dockerfile.backend` on `main` (`2ed4395`) already specifies: `CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips \"${FORWARDED_ALLOW_IPS:-127.0.0.1}\""]`. Verified present on commit `2ed4395`. |
| **AUD-07** | **Medium** | Prediction / Personality Framing | **RESOLVED (Part A)** | Inferred personality/values scores explicitly labeled as "Unvalidated AI Estimates" with amber styling and disclaimer. Career predictions framed as informational suggestions rather than definitive assessments across all frontend views. |
| **AUD-08** | **Low** | Live DOCX Verification Evidence | **RESOLVED (Part A)** | Live end-to-end verification executed against live Gemini API using synthetic DOCX file (`synthetic_resume.docx`, 36,856 bytes), confirming 200 OK and 14 valid scores. |
| **AUD-09** | **Low** | PostgreSQL Migrations | **RESOLVED (Part B)** | Alembic migrations verified against PostgreSQL 16 in GitHub Actions service-container CI job. `psycopg2-binary==2.9.10` added. `batch_alter_table` usage left as-is (safe on PostgreSQL; only SQLite rewrite concern). |
| **AUD-10** | **Low** | Main Branch Drift | **CLOSED (Resolved on `main`)** | **Correction:** `ResumeParser.__init__` on `main` (`2ed4395`) does NOT call `load_dotenv()`. The `PYTEST_CURRENT_TEST` environment guard in `backend/fastapi/app/main.py` is fully merged into `main`. Zero drift remains. |

**Part B additional findings resolved (AUD-11 through AUD-14):**

| ID | Severity | Area | Status | Summary |
|---|---|---|---|---|
| **AUD-11** | **Medium** | Async Server Safety | **RESOLVED (Part B)** | `extract_and_score_resume` (synchronous PDF/DOCX parsing and Gemini SDK call) was called directly from async route handlers, blocking the event loop under load. Wrapped in `run_in_threadpool` on both upload routes. |
| **AUD-12** | **Medium** | Pre-multipart Body Limit | **RESOLVED (Part B)** | No HTTP body size limit was enforced before multipart parsing; large streaming bodies could exhaust memory before the application-layer 5 MB check. `RequestBodyLimitMiddleware` now enforces `MAX_REQUEST_BODY_BYTES` via Content-Length fast-reject and in-band streaming guard before multipart parsing begins. |
| **AUD-13** | **Low** | Gemini Free-Tier Data Disclosure | **RESOLVED (Part B)** | Consent notices did not disclose that Google's free-tier API may use submitted data to improve its models. Both consent checkboxes and `README.md` now include an explicit free-tier data usage warning advising against uploading sensitive PII. |
| **AUD-14** | **Low** | M3 Holdout Over-triggering | **RESOLVED (Part B)** | The `m3-candidate.yml` workflow included `backend/fastapi/app/services/**` and `constants.py` as trigger paths, causing holdout evaluations to fire on unrelated security hardening commits (run `46421656105` was triggered this way). These paths are removed; only ML pipeline and data changes now trigger holdout re-evaluation. |

---

## 1. Git History & Credential Scan

- **Tooling:** Gitleaks v8.30.1 executed against full repository history (`gitleaks git --redact=100 --no-banner .`).
- **Commits Scanned:** 159 commits across all branches and tags.
- **Findings:** `0 leaks found` (exit code `0`).
- **Manual Verification:** Full history audit confirmed zero `.env`, `.db`, `.sqlite`, `.pdf`, or `.docx` files committed. All environment variables use placeholders in `.env.example`.

---

## 2. AUD-06 Correction (Docker Proxy Headers)

### Initial Finding:
The initial audit reported that `infra/docker/Dockerfile.backend` invoked `uvicorn` without `--proxy-headers` or `--forwarded-allow-ips`, which would cause reverse-proxy environments to misattribute client IP addresses.

### Current Main Evidence:
Inspection of `infra/docker/Dockerfile.backend` on merge commit `2ed4395` confirms that proxy headers were already added in the P1 merge:
```dockerfile
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips \"${FORWARDED_ALLOW_IPS:-127.0.0.1}\""]
```
**Conclusion:** AUD-06 is **CLOSED**.

---

## 3. AUD-10 Correction (Main Branch Drift)

### Initial Finding:
The initial audit noted that `load_dotenv()` was called unconditionally in `ResumeParser.__init__` on `main`, potentially overriding test environments.

### Current Main Evidence:
Inspection of `backend/fastapi/app/services/resume_parser.py` on merge commit `2ed4395` demonstrates that `load_dotenv()` is NOT called in `ResumeParser.__init__`. Furthermore, `backend/fastapi/app/main.py` guards `load_dotenv()` with:
```python
if "PYTEST_CURRENT_TEST" not in os.environ:
    load_dotenv()
```
**Conclusion:** AUD-10 is **CLOSED**.

---

## 4. Holdout Evaluation Count Verification

Inspection of local `mlflow.db` and evaluation documentation in `docs/m3/`:
- **Local `mlflow.db` Recorded Runs (`career-prediction`):** **6** runs (`rf_train_v1` ×3, `frf_baseline`, `career-rf-m3-champion`, `career-rf-legacy`).
- **M3 GitHub Actions Holdout Evaluation Runs:** **7** recorded workflow runs:
  1. `45485958127` (CI #66, commit `5557227`)
  2. `45487237769` (Frozen champion reproduction)
  3. `45487330393` (Missing reference failure)
  4. `45487376480` (Candidate-only evaluation)
  5. `45487439466` (Intentional tamper rejection)
  6. `45491652918` (Candidate #14 evaluation)
  7. `45492166328` (Synthetic addendum proof)

---

## 5. Security & Privacy Controls Summary

1. **Authentication & Session Security:** Refresh token rotation with atomic revocation (`jti_hash`), single-flight client refreshes, cross-tab coordination via Web Locks, and Google OAuth account linking with ownership verification.
2. **Resume Privacy & Retention:** Zero persistence of raw resume files or extracted text in database. Strict 10-version capacity per workspace enforced with thread-safe locking and unique database constraints.
3. **LLM Safety:** System prompt isolation, XML tag delimiter protection, strict response schema enforcement with 14-field validation and clamping, bounded streaming reads, and decompression limits.
4. **User Framing:** Full transparency regarding external AI processing (Google Gemini), explicit consent requirements on all upload paths, and prominent labeling of personality estimates and career suggestions.
