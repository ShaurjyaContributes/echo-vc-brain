"use client";

import { use, useEffect, useState } from "react";
import { getPerson, type Person } from "@/lib/api";
import { ScoreWithInterval } from "@/components/ScoreWithInterval";
import { ScoreComponents } from "@/components/ScoreComponents";

// The screen no competitor has: a Person that outlives any single company (P5).
export default function PersonPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [person, setPerson] = useState<Person | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPerson(id).then(setPerson).catch((e) => setError(String(e)));
  }, [id]);

  if (error) return <p style={{ color: "#b33" }}>{error}</p>;
  if (!person) return <p>Loading profile…</p>;

  const fs = person.founder_score;
  return (
    <main>
      <h1>{person.canonical_name}</h1>
      <p style={{ color: "#667" }}>
        {person.ventures.length} venture{person.ventures.length === 1 ? "" : "s"} · Founder Score follows the person, never resets
      </p>

      <section style={{ marginTop: 16, padding: 16, background: "#fff", borderRadius: 12, border: "1px solid #eee" }}>
        <h3 style={{ marginTop: 0 }}>
          Founder Score:{" "}
          <ScoreWithInterval value={fs.headline} lo={fs.interval_lo} hi={fs.interval_hi} confidence={fs.confidence} />
        </h3>
        <ScoreComponents shipping={fs.shipping} depth={fs.depth} pull={fs.pull} trajectory={fs.trajectory} />
      </section>

      <section style={{ marginTop: 16 }}>
        <h3>How we found them</h3>
        {person.channels.length === 0 ? (
          <p style={{ color: "#889" }}>No sourcing channel recorded.</p>
        ) : (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {person.channels.map((c, i) => (
              <span key={i} style={{ background: "#eef3f8", borderRadius: 10, padding: "2px 10px", fontSize: 13 }}>{c}</span>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
