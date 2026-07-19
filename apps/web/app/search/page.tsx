"use client";

import { useState } from "react";
import { runQuery, type QueryResult } from "@/lib/api";

// Compound NL query -> constraints -> matches with per-constraint evidence + relaxations.
export default function SearchPage() {
  const [q, setQ] = useState("");
  const [res, setRes] = useState<QueryResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function search() {
    setBusy(true);
    setError(null);
    try {
      setRes(await runQuery(q));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>Search</h1>
      <div style={{ display: "flex", gap: 8 }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="technical founder, DACH, from MIT delta v…"
          style={{ flex: 1, padding: 10, borderRadius: 8, border: "1px solid #ccd" }}
        />
        <button onClick={search} disabled={busy || !q} style={{ padding: "10px 16px", borderRadius: 8, background: "#1f4e79", color: "#fff", border: 0 }}>
          {busy ? "…" : "Search"}
        </button>
      </div>
      {error && <p style={{ color: "#b33" }}>{error}</p>}
      {res && (
        <section style={{ marginTop: 16 }}>
          {res.relaxed_constraints.length > 0 && (
            <p style={{ color: "#7a5", fontSize: 13 }}>Relaxed to return results: {res.relaxed_constraints.join(", ")}</p>
          )}
          {res.matches.length === 0 ? (
            <p style={{ color: "#889" }}>No matches.</p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: 8 }}>
              {res.matches.map((m) => (
                <li key={m.person_id} style={{ padding: 12, background: "#fff", borderRadius: 10, border: "1px solid #eee" }}>
                  <strong>{m.name}</strong> · founder {m.founder_score}
                  <div style={{ fontSize: 12, color: "#889" }}>
                    {Object.entries(m.matched).map(([k, v]) => `${k}: ${v ? "✓" : "✗"}`).join(" · ")}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </main>
  );
}
