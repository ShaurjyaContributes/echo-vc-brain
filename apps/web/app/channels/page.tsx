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

  return (
    <main>
      <div className="page-head">
        <h1>Channel Yield</h1>
        <p>Budget follows outcomes, not volume — channels that fund deals earn spend.</p>
      </div>

      {rows.length === 0 ? (
        <div className="empty">No channels yet — ingest cohort/program signals to populate the sourcing graph.</div>
      ) : (
        <div className="table-wrap rise">
          <table className="table">
            <thead>
              <tr>
                <th>Channel</th>
                <th className="num">Candidates</th>
                <th className="num">Funded</th>
                <th className="num">Yield</th>
                <th className="num">Suggested Budget</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.channel} style={{ cursor: "default" }}>
                  <td><strong>{r.channel}</strong></td>
                  <td className="num">{r.candidates}</td>
                  <td className="num">{r.funded}</td>
                  <td className="num">{(r.yield * 100).toFixed(0)}%</td>
                  <td className="num" style={{ textAlign: "right" }}>
                    <span className="chip chip-bull"><span className="num">{(r.suggested_budget * 100).toFixed(0)}%</span></span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
