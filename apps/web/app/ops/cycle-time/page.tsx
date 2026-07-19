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
  const fmt = (h: number | null) => (h === null ? "—" : `${h.toFixed(2)}`);

  return (
    <main>
      <div className="page-head">
        <h1>Cycle Time</h1>
        <p>The 24-hour clock — the most falsifiable claim in the product, on screen.</p>
      </div>

      <div className="card rise" style={{ maxWidth: 420, marginBottom: 20 }}>
        <div className="kpi-label">Within 24h SLA</div>
        <div className="stat-big" style={{ margin: "8px 0" }}>{pct}</div>
        <div className="kpi-sub">of decisions within 24h · <span className="mono">{m.count}</span> decided</div>
      </div>

      <div className="grid kpi-row" style={{ maxWidth: 640 }}>
        <div className="kpi rise" style={{ animationDelay: "60ms" }}>
          <div className="kpi-label">p50 latency</div>
          <div className="kpi-value">{fmt(m.p50_hours)}<span className="muted" style={{ fontSize: 16 }}> h</span></div>
          <div className="kpi-sub">first signal → decision</div>
        </div>
        <div className="kpi rise" style={{ animationDelay: "120ms" }}>
          <div className="kpi-label">p90 latency</div>
          <div className="kpi-value">{fmt(m.p90_hours)}<span className="muted" style={{ fontSize: 16 }}> h</span></div>
          <div className="kpi-sub">tail decisions</div>
        </div>
      </div>
    </main>
  );
}
