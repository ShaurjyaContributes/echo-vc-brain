"use client";

import { use, useEffect, useState } from "react";
import { getDossier, type Dossier } from "@/lib/api";
import { ScoreWithInterval } from "@/components/ScoreWithInterval";
import { ScoreComponents } from "@/components/ScoreComponents";
import { TrustChip } from "@/components/TrustChip";
import { AxisTriple } from "@/components/AxisTriple";

export default function OpportunityPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [dossier, setDossier] = useState<Dossier | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [bear, setBear] = useState(false);

  useEffect(() => {
    getDossier(id).then(setDossier).catch((e) => setError(String(e)));
  }, [id]);

  if (error) return <p style={{ color: "#b33" }}>{error}</p>;
  if (!dossier) return <p>Loading dossier…</p>;

  const fs = dossier.founder_score;
  const dec = dossier.decision;
  return (
    <main>
      <h1>{dossier.company_name}</h1>

      <section style={{ marginTop: 8, padding: "10px 14px", background: "#eef3f8", borderRadius: 10 }}>
        <strong>Decision: {dec.action}</strong> — {dec.label}{" "}
        <small style={{ color: "#889" }}>({dec.rule_id})</small>
      </section>

      <section style={{ marginTop: 16 }}>
        <AxisTriple founder={dossier.screening.founder} market={dossier.screening.market} idea={dossier.screening.idea_vs_market} />
      </section>

      <section style={{ marginTop: 16, padding: 16, background: "#fff", borderRadius: 12, border: "1px solid #eee" }}>
        <h3 style={{ marginTop: 0 }}>
          Founder Score:{" "}
          <ScoreWithInterval value={fs.headline} lo={fs.interval_lo} hi={fs.interval_hi} confidence={fs.confidence} />
        </h3>
        <ScoreComponents shipping={fs.shipping} depth={fs.depth} pull={fs.pull} trajectory={fs.trajectory} />
      </section>

      <section style={{ marginTop: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h3>Memo</h3>
          <button onClick={() => setBear((b) => !b)} style={{ padding: "4px 10px", borderRadius: 6, border: "1px solid #ccd", background: bear ? "#f6dede" : "#fff" }}>
            {bear ? "Bear view" : "Bull view"}
          </button>
        </div>

        {dossier.memo.gaps.length > 0 && (
          <div style={{ background: "#f7f7fa", border: "1px solid #e6e6ea", borderRadius: 8, padding: 10, marginBottom: 10 }}>
            <strong style={{ fontSize: 13 }}>Gaps</strong>
            <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
              {dossier.memo.gaps.map((g, i) => <li key={i} style={{ fontSize: 13, color: "#667" }}>{g}</li>)}
            </ul>
          </div>
        )}

        {bear ? (
          <ul style={{ paddingLeft: 18 }}>
            {dossier.adversarial.conditions.map((c, i) => (
              <li key={i} style={{ marginBottom: 6 }}>
                <strong>{c.condition}</strong> — settle with: {c.evidence_that_would_settle}
              </li>
            ))}
          </ul>
        ) : (
          dossier.memo.sections.map((s, i) => (
            <div key={i} style={{ marginBottom: 10 }}>
              <strong>{s.title}</strong>
              <p style={{ margin: "2px 0", color: "#334" }}>{s.body}</p>
            </div>
          ))
        )}
      </section>

      <section style={{ marginTop: 16 }}>
        <h3>Claims ({dossier.claims.length})</h3>
        <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: 8 }}>
          {dossier.claims.map((c, i) => (
            <li key={i} style={{ padding: 12, background: "#fff", borderRadius: 10, border: "1px solid #eee", display: "flex", justifyContent: "space-between", gap: 12 }}>
              <span>
                {c.verification_state === "contradicted" && <span title="contradiction">⚑ </span>}
                {c.text} <small style={{ color: "#889" }}>· slide {c.locator.slide_no}</small>
              </span>
              <TrustChip state={c.verification_state} trust={c.trust_score} />
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
