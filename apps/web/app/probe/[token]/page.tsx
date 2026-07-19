"use client";

import { use, useEffect, useState } from "react";
import { getProbe, submitProbe, type ProbeGrade, type ProbeSpec } from "@/lib/api";

// Founder-facing, unauthenticated, tokenized. The rubric is never sent here — the founder
// is judged on what they make this week, not on gaming the grade.
export default function ProbePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const [spec, setSpec] = useState<ProbeSpec | null>(null);
  const [artefact, setArtefact] = useState("");
  const [grade, setGrade] = useState<ProbeGrade | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getProbe(token).then(setSpec).catch((e) => setError(String(e)));
  }, [token]);

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      const res = await submitProbe(token, artefact);
      setGrade(res.grade);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  if (error) return <p className="error">{error}</p>;
  if (!spec) return <p className="muted">Loading probe…</p>;

  if (grade) {
    return (
      <main>
        <div className="page-head">
          <h1>Submission received</h1>
        </div>
        <div className={`banner ${grade.passed ? "banner-primary" : "banner-warn"}`} style={{ maxWidth: 480 }}>
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            {grade.passed ? <path d="M20 6 9 17l-5-5" /> : <><circle cx="12" cy="12" r="9" /><path d="M12 8v4" /><path d="M12 16h.01" /></>}
          </svg>
          <span><strong>{grade.passed ? "Passed" : "Below bar"}</strong></span>
          <span className="mono" style={{ marginLeft: "auto", fontSize: 16 }}>{grade.total}/{grade.max_total}</span>
        </div>
      </main>
    );
  }

  return (
    <main style={{ maxWidth: 720 }}>
      <div className="page-head">
        <h1>Your ECHO probe</h1>
        <p>
          {spec.kind.replace("_", " ")} · time box <span className="mono">{spec.time_box_minutes}</span> min
        </p>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <p style={{ fontSize: 15 }}>{spec.prompt}</p>
        <div className="muted" style={{ fontSize: 13, marginTop: 12, display: "grid", gap: 4 }}>
          <div>Expected artefact: <strong style={{ color: "var(--text)" }}>{spec.expected_artefact}</strong></div>
          {spec.anti_llm_controls.length > 0 && <div>Please: {spec.anti_llm_controls.join("; ")}</div>}
        </div>
      </div>

      <textarea
        className="textarea"
        value={artefact}
        onChange={(e) => setArtefact(e.target.value)}
        rows={10}
        placeholder="Paste your artefact (repo link, memo, answers)…"
      />
      <button className="btn btn-primary" onClick={submit} disabled={busy || !artefact} style={{ marginTop: 12 }}>
        {busy ? "Submitting…" : "Submit"}
      </button>
    </main>
  );
}
