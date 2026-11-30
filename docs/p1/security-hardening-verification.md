# P1 Security Hardening — Part A Verification Report

**Date:** 2026-11-30  
**Branch:** `p1/security-hardening`  
**Base Merge Commit:** `2ed4395` (`Merge pull request #4 from TANISH-88/p1/accounts`)  
**Scope:** P1 Security and Privacy Hardening — Part A (Items 1–10)

---

## 1. Executive Summary

All 10 required items for P1 Hardening Part A have been implemented and verified:
1. **Explicit Gemini Timeouts:** Configured 15,000 ms (`GEMINI_TIMEOUT_MS`) on both `genai.Client` and `GenerateContentConfig.http_options` with safe exception handling (`GeminiUnavailableError`).
2. **LLM Prompt Injection Protection & Strict Score Validation:** Untrusted resume content separated via `_SYSTEM_INSTRUCTION` and `<untrusted_resume_text>` tags with closing tag neutralization. All 14 returned fields strictly validated against missing values, invalid types, NaN, and non-finite numbers before clamping to `[1.0, 10.0]`.
3. **Bounded Reads & Extraction Limits:** Implemented streaming chunked reads (`read_bounded_upload`), capped PDF extraction at 20 pages (`MAX_PDF_PAGES`), DOCX decompression at 200 entries and 20 MB uncompressed, paragraph count at 2,000 (`MAX_DOCX_PARAGRAPHS`), and total extracted text at 50,000 characters (`MAX_EXTRACTED_TEXT_CHARS`).
4. **Explicit Consent on All Uploads:** Required explicit `consent: bool = Form(default=False)` on both anonymous (`/parse-resume`) and authenticated workspace uploads. Added consent checkbox and external Gemini data processing notice to `ResumeUpload.jsx`.
5. **AI Estimate & Career Suggestion Framing:** Inferred personality/values traits prominently labeled as "Unvalidated AI Estimates" with dedicated amber badges and disclaimers. Career predictions framed as informational suggestions rather than definitive evaluations across all frontend views.
6. **Gitleaks Scan:** Scanned full repository history (159 commits); zero leaks detected.
7. **Regression Test Suite:** Added 8 new backend regression tests (89 total backend tests passing) and expanded frontend test suite (11 passing tests).
8. **Live PDF & DOCX Verification:** Completed live end-to-end verification with Google Gemini using purely synthetic PDF and DOCX files.
9. **Audit Corrections:** Corrected AUD-06 (Docker proxy headers) and AUD-10 (dotenv drift) using current `main` (`2ed4395`) evidence.
10. **Documentation & CI Preparation:** Published verification report and updated audit document in `docs/p1/`.

---

## 2. Gitleaks Full History Scan

- **Tool:** Gitleaks v8.30.1 (Windows amd64)
- **Command:** `gitleaks git --redact=100 --no-banner .`
- **Output:**
  ```text
  159 commits scanned.
  scan completed in 294ms, no leaks found
  ```
- **Exit Code:** `0`
- **Result:** Confirmed zero secrets, credentials, or sensitive files in repository history.

---

## 3. Live End-to-End Verification (Synthetic Resumes)

Live verification was performed against a running FastAPI backend on `http://127.0.0.1:8001` with an active `GEMINI_API_KEY`. Only synthetic test files with zero real personally identifiable information were used.

### 3.1 Live PDF Verification (`synthetic_resume.pdf`)

- **File Details:** 1,084 bytes, synthetic test resume (PDF 1.4 specification).
- **Test 1 — Consent Enforcement (Missing Consent):**
  - **Request:** `POST /parse-resume` with `file=synthetic_resume.pdf` (no consent parameter)
  - **HTTP Status:** `422 Unprocessable Entity`
  - **Response:** `{"detail":"Explicit consent to parse resume and process data via external AI services is required."}`
- **Test 2 — Successful Extraction with Consent:**
  - **Request:** `POST /parse-resume` with `file=synthetic_resume.pdf` and `consent=true`
  - **HTTP Status:** `200 OK`
  - **Scores Returned:**
    - Technical: `programming_skills`: 9.0, `project_management`: 8.0, `computer_architecture`: 7.0, `communication_skills`: 8.0
    - Personality / Values (AI Estimates): `openness`: 8.0, `conscientiousness`: 8.0, `extraversion`: 6.0, `agreeableness`: 7.0, `emotional_range`: 4.0, `conversation`: 7.0, `openness_to_change`: 7.0, `hedonism`: 5.0, `self_enhancement`: 7.0, `self_transcendence`: 6.0
  - **Status:** **PASS**

### 3.2 Live DOCX Verification (`synthetic_resume.docx`)

- **File Details:** 36,856 bytes, synthetic test resume (OpenXML DOCX).
- **Test 1 — Consent Enforcement (Missing Consent):**
  - **Request:** `POST /parse-resume` with `file=synthetic_resume.docx` (no consent parameter)
  - **HTTP Status:** `422 Unprocessable Entity`
  - **Response:** `{"detail":"Explicit consent to parse resume and process data via external AI services is required."}`
- **Test 2 — Successful Extraction with Consent:**
  - **Request:** `POST /parse-resume` with `file=synthetic_resume.docx` and `consent=true`
  - **HTTP Status:** `200 OK`
  - **Scores Returned:**
    - Technical: `programming_skills`: 8.0, `project_management`: 8.0, `computer_architecture`: 7.0, `communication_skills`: 8.0
    - Personality / Values (AI Estimates): `openness`: 8.0, `conscientiousness`: 8.0, `extraversion`: 6.0, `agreeableness`: 8.0, `emotional_range`: 4.0, `conversation`: 7.0, `openness_to_change`: 7.0, `hedonism`: 5.0, `self_enhancement`: 7.0, `self_transcendence`: 7.0
  - **Status:** **PASS**

---

## 4. Extraction & Safety Boundary Details

| Guard | Constant | Value | Enforcement Location |
|---|---|---|---|
| Gemini Request Timeout | `GEMINI_TIMEOUT_MS` | 15,000 ms | `ResumeParser.__init__` & `extract_skills` |
| Maximum PDF Pages | `MAX_PDF_PAGES` | 20 pages | `ResumeParser._extract_pdf` |
| Maximum DOCX Zip Entries | `MAX_DOCX_ZIP_ENTRIES` | 200 entries | `ResumeParser._extract_docx` |
| Maximum DOCX Uncompressed Bytes | `MAX_DOCX_UNCOMPRESSED_BYTES` | 20 MB | `ResumeParser._extract_docx` |
| Maximum DOCX Paragraphs | `MAX_DOCX_PARAGRAPHS` | 2,000 paragraphs | `ResumeParser._extract_docx` |
| Maximum Extracted Text | `MAX_EXTRACTED_TEXT_CHARS` | 50,000 characters | `ResumeParser.extract_text` |
| Streaming Upload Cap | `MAX_RESUME_BYTES` | 5 MB | `read_bounded_upload()` helper |

All extraction limit violations raise `ResumeLimitError` and are mapped to `422 Unprocessable Entity` without invoking upstream LLM APIs.

---

## 5. UI & Wording Updates

1. **Anonymous Resume Upload (`my-app/app/components/ResumeUpload.jsx`):**
   - Added required consent checkbox with link to Google Gemini external processing terms.
   - Distinctly partitioned display: 4 Technical Skills shown in standard neutral styling; 10 Personality & Values traits grouped under an amber "Unvalidated AI Estimates" badge with explanatory disclaimer.
   - Heading updated to "Estimate resume scores for career suggestions".
2. **Workspace Resume Versions (`my-app/app/components/WorkspaceResumeVersions.jsx`):**
   - Header updated to "Compare Career Suggestions".
   - Version cards labeled "Informational suggestion only" with "Top 3 Suggestions:".
   - Inferred personality scores styled with amber warning badge and disclaimer.
3. **Career Prediction Landing & Workspace Pages:**
   - Predictions explicitly framed as "Suggested Career Role" with clear guidance that outputs are informational suggestions, not definitive psychometric or hiring evaluations.

---

## 6. Test Suite Execution Results

### 6.1 Backend Test Suite (Pytest)
```text
pytest tests/ -v
================== 89 passed, 16 warnings in 10.42s ==================
Exit Code: 0
```
- Full suite covering auth, workspaces, resume limits, timeouts, prompt injection, and response validation.

### 6.2 Frontend Test Suite (Node.js)
```text
npm test
✔ same-origin Next.js rewrite maps /api/:path* to backend origin
✔ register, login, and logout keep token strictly in memory and send CSRF header
✔ Google login handles 409 ownership conflict and completes via /auth/google/link
✔ single-flight refresh prevents concurrent /auth/refresh calls on parallel 401s
✔ session expiry triggers callback when refresh fails after prior auth, not on anonymous boot
✔ workspace isolation surfaces 404 NotFoundError and lifecycle + Continue popup logic works
✔ concurrent browser tabs serialize refresh via Web Lock + BroadcastChannel and sync logout
✔ delayed 401 response reuses newer rotated token without issuing a duplicate refresh
✔ logout during in-flight refresh prevents stale refresh response from resurrecting session
✔ CP21 workspace resume versions client enforces consent, lists, deletes, and surfaces 404 isolation
✔ anonymous parseResume sends explicit consent flag and omits Authorization header
ℹ tests 11
ℹ suites 0
ℹ pass 11
ℹ fail 0
Exit Code: 0
```

### 6.3 Next.js Build
```text
npm run build
   ▲ Next.js 15.0.3

   Creating an optimized production build ...
 ✓ Compiled successfully
   Collecting page data ...
   Generating static pages (7/7) ...
   Finalizing page optimization ...

Route (app)                              Size     First Load JS
┌ ○ /                                    6.42 kB         105 kB
├ ○ /_not-found                          873 B          88.2 kB
├ ○ /login                               3.03 kB        90.4 kB
├ ○ /privacy                             1.67 kB        88.9 kB
├ ○ /register                            2.9 kB         90.3 kB
├ ○ /terms                               1.72 kB        89.1 kB
└ λ /workspaces/[id]                     8.41 kB         107 kB
+ First Load JS shared by all            87.4 kB

Exit Code: 0
```
