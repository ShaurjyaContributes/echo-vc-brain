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

  if (error) return <p style={{ color: "#b33" }}>{error}</p>;
  if (!rows) return <p>Loading…</p>;

  return (
    <main>
      <h1>Channel Yield</h1>
      {rows.length === 0 ? (
        <p style={{ color: "#889" }}>No channels yet — ingest cohort/program signals to populate the sourcing graph.</p>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse", fontVariantNumeric: "tabular-nums" }}>
          <thead>
            <tr style={{ textAlign: "left", color: "#889", fontSize: 13 }}>
              <th>Channel</th><th>Candidates</th><th>Funded</th><th>Yield</th><th>Suggested budget</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.channel} style={{ borderTop: "1px solid #eee" }}>
                <td style={{ padding: "6px 0" }}>{r.channel}</td>
                <td>{r.candidates}</td>
                <td>{r.funded}</td>
                <td>{(r.yield * 100).toFixed(0)}%</td>
                <td>{(r.suggested_budget * 100).toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
