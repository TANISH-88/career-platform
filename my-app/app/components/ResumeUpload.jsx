"use client";

import { useState } from "react";

const technicalFields = [
  ["Computer Architecture", "computer_architecture"],
  ["Programming Skills", "programming_skills"],
  ["Project Management", "project_management"],
  ["Communication Skills", "communication_skills"],
];

const personalityFields = [
  ["Openness", "openness"],
  ["Conscientiousness", "conscientiousness"],
  ["Extraversion", "extraversion"],
  ["Agreeableness", "agreeableness"],
  ["Emotional Range", "emotional_range"],
  ["Conversation", "conversation"],
  ["Openness Change", "openness_change"],
  ["Hedonism", "hedonism"],
  ["Self-Enhancement", "self_enhancement"],
  ["Self-Transcendence", "self_transcendence"],
];

const scoreFields = [...technicalFields, ...personalityFields];

export default function ResumeUpload({ onApplyScores = null }) {
  const [file, setFile] = useState(null);
  const [consent, setConsent] = useState(false);
  const [status, setStatus] = useState("Upload a PDF or DOCX resume to estimate scores.");
  const [result, setResult] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleUpload() {
    if (!file) {
      setStatus("Choose a PDF or DOCX file first.");
      return;
    }
    if (!consent) {
      setStatus("Please check the consent box before sending resume text to Google Gemini.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    formData.append("consent", "true");

    setIsSubmitting(true);
    setStatus("Parsing resume...");
    setResult(null);

    try {
      const response = await fetch("/api/parse-resume", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        setStatus(data.detail || "Resume parsing failed.");
        return;
      }

      setResult(data);
      setStatus("Resume parsed successfully.");
    } catch (error) {
      console.error(error);
      setStatus("Resume API error.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function applyScoresToForm() {
    if (!result || typeof onApplyScores !== "function") return;
    const mapped = {};
    for (const [, key] of scoreFields) {
      if (result[key] !== undefined && result[key] !== null) {
        mapped[key] = String(result[key]);
      }
    }
    onApplyScores(mapped);
  }

  return (
    <section className="px-6 py-12">
      <div className="mx-auto max-w-5xl rounded-3xl border border-gray-200 bg-white/80 p-8 shadow-2xl backdrop-blur">
        <div className="flex flex-col gap-3">
          <p className="text-xs font-semibold uppercase tracking-[0.35em] text-indigo-600">
            Resume Scan
          </p>
          <h2 className="text-3xl font-bold text-gray-900">Estimate resume scores for career suggestions</h2>
          <p className="max-w-2xl text-sm text-gray-600">
            Upload a PDF or DOCX file (max 5 MB). With your consent, extracted text is sent
            externally to Google Gemini AI to estimate 4 technical skills and 10 unvalidated
            personality/values dimensions for informational career suggestions.
          </p>
        </div>

        <div className="mt-8 grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
          <label className="flex flex-col gap-2 text-sm font-semibold text-gray-800">
            Resume file
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              className="block w-full rounded-2xl border border-dashed border-gray-300 bg-gray-50 px-4 py-3 text-sm text-gray-700 file:mr-4 file:rounded-xl file:border-0 file:bg-black file:px-4 file:py-2 file:text-white hover:border-gray-400"
            />
          </label>

          <button
            type="button"
            onClick={handleUpload}
            disabled={isSubmitting || !consent}
            className="rounded-2xl bg-black px-6 py-3 text-sm font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? "Parsing..." : "Parse resume"}
          </button>
        </div>

        <label className="mt-4 flex items-start gap-2.5 rounded-2xl border border-gray-200 bg-gray-50 p-3.5 text-xs text-gray-700">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 rounded border-gray-300"
          />
          <span>
            I consent to sending extracted text from this file externally to Google Gemini AI for
            one-time estimation. <strong>Google&apos;s free-tier API may use submitted data to improve
            its models. Do not upload files containing sensitive personal information
            (SSN, banking details, medical records, passwords, or PII beyond a standard resume).</strong>{" "}
            External API processing is subject to Google Gemini&apos;s data usage terms;
            neither the uploaded file nor extracted text is stored by this application.
          </span>
        </label>

        <p className="mt-4 text-sm text-gray-600">{status}</p>

        {result ? (
          <div className="mt-8 space-y-6">
            {typeof onApplyScores === "function" ? (
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={applyScoresToForm}
                  className="rounded-xl border border-indigo-600 px-4 py-2 text-sm font-semibold text-indigo-600 hover:bg-indigo-50"
                >
                  Apply estimated scores to inputs
                </button>
              </div>
            ) : null}
            <div>
              <p className="mb-3 text-xs font-semibold uppercase tracking-[0.25em] text-gray-500">
                Technical &amp; Communication Estimates
              </p>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {technicalFields.map(([label, key]) => (
                  <div key={key} className="rounded-2xl border border-gray-200 bg-gray-50 p-4">
                    <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gray-500">{label}</p>
                    <p className="mt-2 text-2xl font-bold text-gray-900">{Number(result[key]).toFixed(1)}</p>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-[0.25em] text-amber-700">
                Personality &amp; Values (Unvalidated AI Estimates)
              </p>
              <p className="mb-3 text-xs text-gray-500">
                Inferred from resume wording by an LLM; not a validated psychometric assessment.
              </p>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
                {personalityFields.map(([label, key]) => (
                  <div key={key} className="rounded-2xl border border-amber-200/70 bg-amber-50/40 p-4">
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] text-gray-600">{label}</p>
                    <p className="mt-2 text-2xl font-bold text-gray-900">{Number(result[key]).toFixed(1)}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </section>
  );
}
