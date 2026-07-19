"use client";

import { use, useEffect, useState } from "react";
import { getDossier, type Dossier } from "@/lib/api";
import { ScoreWithInterval } from "@/components/ScoreWithInterval";
import { ScoreComponents } from "@/components/ScoreComponents";
import { TrustChip } from "@/components/TrustChip";
import { AxisTriple } from "@/components/AxisTriple";

function decisionTone(action: string): string {
  const a = action.toLowerCase();
  if (a.includes("advance") || a.includes("fund") || a.includes("yes") || a.includes("invest")) return "banner-primary";
  if (a.includes("pass") || a.includes("reject") || a.includes("no")) return "banner-warn";
  return "banner-primary";
}

export default function OpportunityPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [dossier, setDossier] = useState<Dossier | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [bear, setBear] = useState(false);

  useEffect(() => {
    getDossier(id).then(setDossier).catch((e) => setError(String(e)));
  }, [id]);

  if (error) return <p className="error">{error}</p>;
  if (!dossier) return <p className="muted">Loading dossier…</p>;

  const fs = dossier.founder_score;
  const dec = dossier.decision;

  return (
    <main className="stack">
      <div className="page-head" style={{ marginBottom: 0 }}>
        <h1>{dossier.company_name}</h1>
        <p>Contradiction-checked dossier · opportunity {dossier.opportunity_id}</p>
      </div>

      <div className={`banner ${decisionTone(dec.action)}`}>
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
        </svg>
        <span><strong>Decision: {dec.action}</strong> — {dec.label}</span>
        <span className="muted" style={{ marginLeft: "auto", fontSize: 12 }}>{dec.rule_id}</span>
      </div>

      <AxisTriple founder={dossier.screening.founder} market={dossier.screening.market} idea={dossier.screening.idea_vs_market} />

      <div className="card">
        <div className="card-head">
          <h3>Founder Score</h3>
          <ScoreWithInterval value={fs.headline} lo={fs.interval_lo} hi={fs.interval_hi} confidence={fs.confidence} />
        </div>
        <ScoreComponents shipping={fs.shipping} depth={fs.depth} pull={fs.pull} trajectory={fs.trajectory} />
      </div>

      <div className="card">
        <div className="card-head">
          <h3>Investment Memo</h3>
          <div className="toggle" role="group" aria-label="Memo perspective">
            <button className={bear ? "" : "on-bull"} onClick={() => setBear(false)} aria-pressed={!bear}>Bull</button>
            <button className={bear ? "on-bear" : ""} onClick={() => setBear(true)} aria-pressed={bear}>Bear</button>
          </div>
        </div>

        {dossier.memo.gaps.length > 0 && (
          <div className="banner banner-warn" style={{ marginBottom: 14, alignItems: "flex-start" }}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ marginTop: 2 }}>
              <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4" /><path d="M12 17h.01" />
            </svg>
            <div>
              <strong style={{ fontSize: 13 }}>Gaps ({dossier.memo.gaps.length})</strong>
              <ul style={{ margin: "4px 0 0", paddingLeft: 16, fontWeight: 400 }}>
                {dossier.memo.gaps.map((g, i) => <li key={i} style={{ fontSize: 13 }}>{g}</li>)}
              </ul>
            </div>
          </div>
        )}

        {bear ? (
          <ul style={{ display: "grid", gap: 10 }}>
            {dossier.adversarial.conditions.map((c, i) => (
              <li key={i} style={{ paddingLeft: 12, borderLeft: "3px solid var(--bear)" }}>
                <strong>{c.condition}</strong>
                <div className="muted" style={{ fontSize: 13, marginTop: 2 }}>Settle with: {c.evidence_that_would_settle}</div>
              </li>
            ))}
          </ul>
        ) : (
          <div style={{ display: "grid", gap: 14 }}>
            {dossier.memo.sections.map((s, i) => (
              <div key={i} style={{ paddingLeft: 12, borderLeft: "3px solid var(--secondary)" }}>
                <strong>{s.title}</strong>
                <p style={{ marginTop: 3, color: "var(--text)" }}>{s.body}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-head">
          <h3>Claims</h3>
          <span className="chip chip-neutral"><span className="num">{dossier.claims.length}</span></span>
        </div>
        <div className="stack" style={{ gap: 8 }}>
          {dossier.claims.map((c, i) => {
            const contradicted = c.verification_state === "contradicted";
            return (
              <div key={i} style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "flex-start",
                                     padding: "10px 12px", border: "1px solid var(--border)", borderRadius: 8,
                                     background: contradicted ? "#FEF2F2" : "var(--surface)" }}>
                <span style={{ fontSize: 13.5 }}>
                  {contradicted && (
                    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="var(--bear)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
                         aria-label="contradiction" style={{ verticalAlign: "-2px", marginRight: 5 }}>
                      <path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z" /><path d="M4 22v-7" />
                    </svg>
                  )}
                  {c.text}
                  <span className="muted"> · slide {c.locator.slide_no}</span>
                </span>
                <TrustChip state={c.verification_state} trust={c.trust_score} />
              </div>
            );
          })}
        </div>
      </div>
    </main>
  );
}
