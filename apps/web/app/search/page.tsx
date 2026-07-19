"use client";

import Link from "next/link";
import { useState } from "react";
import { runQuery, type QueryResult, type QueryMatch } from "@/lib/api";

const SOURCE_META: Record<string, { label: string; cls: string }> = {
  github: { label: "GitHub", cls: "src-github" },
  hackernews: { label: "Hacker News", cls: "src-hackernews" },
  arxiv: { label: "arXiv", cls: "src-arxiv" },
};

function SourceBadge({ source }: { source: string | null }) {
  const meta = (source && SOURCE_META[source]) || { label: source ?? "unknown", cls: "chip-neutral" };
  return <span className={`badge ${meta.cls}`}>{meta.label}</span>;
}

function ScoreChip({ score }: { score: number }) {
  const cls = score >= 70 ? "chip-bull" : score >= 45 ? "chip-amber" : "chip-bear";
  return <span className={`chip ${cls}`}>score <span className="num">{Math.round(score)}</span></span>;
}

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

  // group matches by source, preserving order
  const groups: [string, QueryMatch[]][] = [];
  if (res) {
    for (const m of res.matches) {
      const key = m.source ?? "unknown";
      const g = groups.find(([k]) => k === key);
      if (g) g[1].push(m);
      else groups.push([key, [m]]);
    }
  }

  return (
    <main>
      <div className="page-head">
        <h1>Search Founders</h1>
        <p>Real people, sourced live from GitHub, Hacker News, and arXiv — every result links to their real profile and work.</p>
      </div>

      <div style={{ display: "flex", gap: 10, maxWidth: 640 }}>
        <div style={{ flex: 1, position: "relative", display: "flex", alignItems: "center" }}>
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
               style={{ position: "absolute", left: 12, color: "var(--text-muted)" }} aria-hidden="true">
            <circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" />
          </svg>
          <input
            className="input"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && q && search()}
            placeholder="ai agents · developer tools · rust database…"
            style={{ paddingLeft: 36 }}
          />
        </div>
        <button className="btn btn-primary" onClick={search} disabled={busy || !q}>
          {busy ? "Searching…" : "Search"}
        </button>
      </div>

      {error && <p className="error" style={{ marginTop: 12 }}>{error}</p>}

      {res && (
        <section style={{ marginTop: 20 }}>
          <div className="card-head">
            <p className="muted" style={{ fontSize: 13 }}>
              {res.live
                ? <>Sourced live from <strong>{res.sources.join(", ")}</strong></>
                : "No live results (rate-limited — set GITHUB_TOKEN for higher limits)"}
            </p>
            <span className="chip chip-neutral"><span className="num">{res.count}</span> matches</span>
          </div>

          <div className="stack">
            {groups.map(([source, matches]) => (
              <div key={source} className="table-wrap rise">
                <table className="table">
                  <thead>
                    <tr>
                      <th style={{ width: 150 }}><SourceBadge source={source} /></th>
                      <th>Founder / Work</th>
                      <th style={{ width: 130 }} className="num">Founder Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {matches.map((m) => (
                      <tr key={m.person_id} style={{ cursor: "default" }}>
                        <td>
                          {m.profile_url ? (
                            <a href={m.profile_url} target="_blank" rel="noreferrer" className="ext-link">{m.profile_url}</a>
                          ) : "—"}
                        </td>
                        <td>
                          <Link href={`/person/${m.person_id}`} className="link-strong">{m.name}</Link>
                          {m.item_name && m.item_url && (
                            <div style={{ marginTop: 3 }}>
                              <a href={m.item_url} target="_blank" rel="noreferrer" className="ext-link">{m.item_name}</a>
                            </div>
                          )}
                        </td>
                        <td className="num" style={{ textAlign: "right" }}><ScoreChip score={m.founder_score} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
