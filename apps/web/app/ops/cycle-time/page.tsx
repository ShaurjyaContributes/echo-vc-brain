"use client";

import { useEffect, useState } from "react";
import { getCycleTime, type CycleTime } from "@/lib/api";

// Distribution of decision latency, bucketed, with the 24h SLA line drawn in. Shows the
// shape a p50/p90 pair hides — is the tail one outlier or a fat cluster?
const BUCKETS: [string, number, number][] = [
  ["0–2h", 0, 2], ["2–4h", 2, 4], ["4–8h", 4, 8], ["8–12h", 8, 12], ["12–24h", 12, 24], ["24h+", 24, Infinity],
];
function CycleHistogram({ recent }: { recent: { hours: number; within_sla: boolean }[] }) {
  const counts = BUCKETS.map(([, lo, hi]) => recent.filter((r) => r.hours >= lo && r.hours < hi).length);
  const max = Math.max(1, ...counts);
  return (
    <div className="card">
      <div className="card-head"><h3>Decision-time distribution</h3><span className="muted" style={{ fontSize: 12 }}>SLA = 24h</span></div>
      <div style={{ display: "flex", alignItems: "flex-end", gap: 12, height: 150, padding: "0 4px" }}>
        {BUCKETS.map(([label, lo], i) => {
          const breach = lo >= 24;
          return (
            <div key={label} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, height: "100%", justifyContent: "flex-end" }}>
              <span className="mono" style={{ fontSize: 12 }}>{counts[i] || ""}</span>
              <div
                style={{
                  width: "100%", maxWidth: 54,
                  height: `${(counts[i] / max) * 110}px`,
                  minHeight: counts[i] ? 4 : 0,
                  background: breach ? "var(--bear)" : "var(--primary)",
                  borderRadius: "4px 4px 0 0", transition: "height 250ms ease",
                }}
              />
              <span style={{ fontSize: 11, color: "var(--text-muted)" }}>{label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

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

      {recent.length > 0 && <CycleHistogram recent={recent} />}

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
