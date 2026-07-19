"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createProbe, getPerson, type Person } from "@/lib/api";
import { ScoreWithInterval } from "@/components/ScoreWithInterval";
import { ScoreComponents } from "@/components/ScoreComponents";

// The screen no competitor has: a Person that outlives any single company (P5).
export default function PersonPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [person, setPerson] = useState<Person | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [probeMsg, setProbeMsg] = useState<string | null>(null);

  useEffect(() => {
    getPerson(id).then(setPerson).catch((e) => setError(String(e)));
  }, [id]);

  async function runProbe() {
    setProbeMsg(null);
    const res = await createProbe(id);
    if (res.token) router.push(`/probe/${res.token}`);
    else setProbeMsg(res.error ?? "Could not issue a probe.");
  }

  if (error) return <p className="error">{error}</p>;
  if (!person) return <p className="muted">Loading profile…</p>;

  const fs = person.founder_score;
  return (
    <main className="stack">
      <div className="page-head" style={{ marginBottom: 0 }}>
        <h1>{person.canonical_name}</h1>
        <p>
          {person.ventures.length} venture{person.ventures.length === 1 ? "" : "s"} · Founder Score follows the person, never resets
        </p>
      </div>

      <div className="card">
        <div className="card-head">
          <h3>Founder Score</h3>
          <ScoreWithInterval value={fs.headline} lo={fs.interval_lo} hi={fs.interval_hi} confidence={fs.confidence} />
        </div>
        <ScoreComponents shipping={fs.shipping} depth={fs.depth} pull={fs.pull} trajectory={fs.trajectory} />
        <div style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 12 }}>
          <button className="btn btn-primary" onClick={runProbe}>
            <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3z" />
            </svg>
            Run cold-start probe
          </button>
          {probeMsg && <span className="muted" style={{ fontSize: 13 }}>{probeMsg}</span>}
        </div>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
        {person.ventures.length > 0 && (
          <div className="card">
            <h3 style={{ marginBottom: 10 }}>Ventures</h3>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {person.ventures.map((v, i) => <span key={i} className="chip chip-neutral">{v}</span>)}
            </div>
          </div>
        )}

        <div className="card">
          <h3 style={{ marginBottom: 10 }}>How we found them</h3>
          {person.channels.length === 0 ? (
            <p className="muted" style={{ fontSize: 13 }}>No sourcing channel recorded.</p>
          ) : (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {person.channels.map((c, i) => <span key={i} className="chip chip-amber">{c}</span>)}
            </div>
          )}
        </div>
      </div>

      {person.sources.length > 0 && (
        <div className="card">
          <h3 style={{ marginBottom: 10 }}>Sources</h3>
          <div style={{ display: "grid", gap: 6 }}>
            {person.sources.map((s) => (
              <a key={s} href={s} target="_blank" rel="noreferrer" className="ext-link">{s}</a>
            ))}
          </div>
        </div>
      )}
    </main>
  );
}
