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

  if (error) return <p style={{ color: "#b33" }}>{error}</p>;
  if (!spec) return <p>Loading probe…</p>;

  if (grade) {
    return (
      <main>
        <h1>Submission received</h1>
        <p style={{ color: grade.passed ? "#276749" : "#b33" }}>
          {grade.passed ? "Passed" : "Below bar"} — {grade.total}/{grade.max_total}
        </p>
      </main>
    );
  }

  return (
    <main>
      <h1>Your ECHO probe</h1>
      <p style={{ color: "#667" }}>
        {spec.kind.replace("_", " ")} · time box {spec.time_box_minutes} min
      </p>
      <p style={{ padding: 12, background: "#fff", borderRadius: 10, border: "1px solid #eee" }}>{spec.prompt}</p>
      <p style={{ fontSize: 13, color: "#889" }}>Expected artefact: {spec.expected_artefact}</p>
      {spec.anti_llm_controls.length > 0 && (
        <p style={{ fontSize: 13, color: "#889" }}>Please: {spec.anti_llm_controls.join("; ")}</p>
      )}
      <textarea
        value={artefact}
        onChange={(e) => setArtefact(e.target.value)}
        rows={10}
        placeholder="Paste your artefact (repo link, memo, answers)…"
        style={{ width: "100%", padding: 10, borderRadius: 8, border: "1px solid #ccd", fontFamily: "inherit", marginTop: 8 }}
      />
      <button
        onClick={submit}
        disabled={busy || !artefact}
        style={{ marginTop: 8, padding: "10px 16px", borderRadius: 8, background: "#1f4e79", color: "#fff", border: 0 }}
      >
        {busy ? "Submitting…" : "Submit"}
      </button>
    </main>
  );
}
