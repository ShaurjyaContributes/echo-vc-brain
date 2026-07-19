"use client";

import { useEffect, useState } from "react";
import { getChannelYield, type ChannelRow } from "@/lib/api";

// Channel yield from OUTCOMES, not volume (C6): channels that fund deals earn budget.
export default function ChannelsPage() {
  const [rows, setRows] = useState<ChannelRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getChannelYield().then((r) => setRows(r.channels)).catch((e) => setError(String(e)));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!rows) return <p className="muted">Loading…</p>;

  const totalCand = rows.reduce((a, r) => a + r.candidates, 0);
  const totalFunded = rows.reduce((a, r) => a + r.funded, 0);
  const best = rows[0];
  const maxYield = Math.max(0.0001, ...rows.map((r) => r.yield));

  return (
    <main className="stack">
      <div className="page-head">
        <h1>Channel Yield</h1>
        <p>Budget follows outcomes, not volume — channels that fund deals earn spend.</p>
      </div>

      {rows.length === 0 ? (
        <div className="empty">No channels yet — ingest cohort/program signals to populate the sourcing graph.</div>
      ) : (
        <>
          <div className="kpi-row">
            <div className="kpi"><span className="kpi-label">Channels</span><span className="stat-big mono">{rows.length}</span><span className="kpi-sub">tracked sources</span></div>
            <div className="kpi"><span className="kpi-label">Candidates</span><span className="stat-big mono">{totalCand}</span><span className="kpi-sub">founders sourced</span></div>
            <div className="kpi"><span className="kpi-label">Funded</span><span className="stat-big mono" style={{ color: "var(--bull)" }}>{totalFunded}</span><span className="kpi-sub">deals closed</span></div>
            <div className="kpi"><span className="kpi-label">Top channel</span><span className="stat-big" style={{ fontSize: 22 }}>{best?.channel}</span><span className="kpi-sub mono">{(best ? best.yield * 100 : 0).toFixed(0)}% yield</span></div>
          </div>

          <div className="card">
            <div className="card-head"><h3>By yield</h3><span className="muted" style={{ fontSize: 12 }}>ranked by P(funded | channel)</span></div>
            <table className="table">
              <thead>
                <tr>
                  <th>Channel</th>
                  <th style={{ width: "34%" }}>Yield</th>
                  <th className="num">Candidates</th>
                  <th className="num">Funded</th>
                  <th className="num">Budget</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.channel}>
                    <td><strong>{r.channel}</strong></td>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <div className="bar-track" style={{ maxWidth: 220 }}>
                          <div className="bar-fill" style={{ width: `${(r.yield / maxYield) * 100}%` }} />
                        </div>
                        <span className="mono" style={{ fontSize: 13 }}>{(r.yield * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="num mono">{r.candidates}</td>
                    <td className="num mono">{r.funded}</td>
                    <td className="num"><span className="chip chip-bull"><span className="num">{(r.suggested_budget * 100).toFixed(0)}%</span></span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </main>
  );
}
