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

  if (error) return <p style={{ color: "#b33" }}>{error}</p>;
  if (!m) return <p>Loading…</p>;

  const pct = m.pct_within_sla === null ? "—" : `${Math.round(m.pct_within_sla * 100)}%`;
  const fmt = (h: number | null) => (h === null ? "—" : `${h.toFixed(2)} h`);
  return (
    <main>
      <h1>Cycle Time</h1>
      <div style={{ fontSize: 64, fontVariantNumeric: "tabular-nums", color: "#1f4e79" }}>{pct}</div>
      <p style={{ color: "#667", marginTop: -8 }}>of decisions within 24h ({m.count} decided)</p>
      <div style={{ display: "flex", gap: 24, marginTop: 16 }}>
        <div><div style={{ color: "#889", fontSize: 13 }}>p50 first-signal → decision</div><strong>{fmt(m.p50_hours)}</strong></div>
        <div><div style={{ color: "#889", fontSize: 13 }}>p90</div><strong>{fmt(m.p90_hours)}</strong></div>
      </div>
    </main>
  );
}
