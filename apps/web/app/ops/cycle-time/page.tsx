"use client";

import { useEffect, useState } from "react";
import { getCycleTime, type CycleTime } from "@/lib/api";

// The most falsifiable claim in the product — put the number on screen (spec §7).
export default function CycleTimePage() {
  const [m, setM] = useState<CycleTime | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getCycleTime().then(setM).catch((e) => setError(String(e)));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!m) return <p className="muted">Loading…</p>;

  const pct = m.pct_within_sla === null ? "—" : `${Math.round(m.pct_within_sla * 100)}%`;
  const fmt = (h: number | null) => (h === null ? "—" : `${h.toFixed(1)}h`);
  const recent = m.recent ?? [];
  const maxH = Math.max(24, ...recent.map((r) => r.hours));

  return (
    <main className="stack">
      <div className="page-head">
        <h1>Cycle Time</h1>
        <p>First signal → decision. The 24-hour clock, measured — not a slogan.</p>
      </div>

      <div className="kpi-row">
        <div className="kpi">
          <span className="kpi-label">Within 24h SLA</span>
          <span className="stat-big mono" style={{ color: "var(--bull)" }}>{pct}</span>
          <span className="kpi-sub">{m.count} decisions measured</span>
        </div>
        <div className="kpi">
          <span className="kpi-label">p50 (median)</span>
          <span className="stat-big mono">{fmt(m.p50_hours)}</span>
          <span className="kpi-sub">half of decisions faster than this</span>
        </div>
        <div className="kpi">
          <span className="kpi-label">p90</span>
          <span className="stat-big mono">{fmt(m.p90_hours)}</span>
          <span className="kpi-sub">9 in 10 faster than this</span>
        </div>
        <div className="kpi">
          <span className="kpi-label">SLA</span>
          <span className="stat-big mono">24h</span>
          <span className="kpi-sub">target ceiling</span>
        </div>
      </div>

      <div className="card">
        <div className="card-head"><h3>Recent decisions</h3><span className="chip chip-neutral"><span className="num">{recent.length}</span></span></div>
        <table className="table">
          <thead>
            <tr><th>Company</th><th>Time to decision</th><th className="num">Hours</th><th>SLA</th></tr>
          </thead>
          <tbody>
            {recent.map((r) => (
              <tr key={r.company}>
                <td><strong>{r.company}</strong></td>
                <td style={{ width: "55%" }}>
                  <div className="bar-track" style={{ maxWidth: 420 }}>
                    <div className="bar-fill" style={{ width: `${Math.min(100, (r.hours / maxH) * 100)}%`, background: r.within_sla ? "var(--primary)" : "var(--bear)" }} />
                  </div>
                </td>
                <td className="num mono">{r.hours.toFixed(1)}</td>
                <td>
                  <span className={`chip ${r.within_sla ? "chip-bull" : "chip-bear"}`}>{r.within_sla ? "within" : "breach"}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  );
}
