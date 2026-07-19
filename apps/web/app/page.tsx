"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { listPersons, getCycleTime, type PersonRow, type CycleTime } from "@/lib/api";

function ScoreChip({ score }: { score: number }) {
  const cls = score >= 70 ? "chip-bull" : score >= 45 ? "chip-amber" : "chip-bear";
  return <span className={`chip ${cls}`}><span className="num">{Math.round(score)}</span></span>;
}

export default function Home() {
  const router = useRouter();
  const [people, setPeople] = useState<PersonRow[]>([]);
  const [ct, setCt] = useState<CycleTime | null>(null);

  useEffect(() => {
    listPersons().then((r) => setPeople(r.people ?? [])).catch(() => {});
    getCycleTime().then(setCt).catch(() => {});
  }, []);

  const within = ct?.pct_within_sla == null ? "—" : `${Math.round(ct.pct_within_sla * 100)}%`;
  const decided = ct?.count ?? 0;
  const p50 = ct?.p50_hours == null ? "—" : ct.p50_hours.toFixed(1);

  return (
    <main>
      <div className="page-head">
        <h1>Conviction Queue</h1>
        <p>Founder credit-scoring across ventures. The score follows the person, never resets.</p>
      </div>

      <div className="grid kpi-row" style={{ marginBottom: 24 }}>
        <div className="kpi rise" style={{ animationDelay: "0ms" }}>
          <div className="kpi-label">Founders Tracked</div>
          <div className="kpi-value">{people.length}</div>
          <div className="kpi-sub">persistent profiles</div>
        </div>
        <div className="kpi rise" style={{ animationDelay: "60ms" }}>
          <div className="kpi-label">Decisions Made</div>
          <div className="kpi-value">{decided}</div>
          <div className="kpi-sub">contradiction-checked</div>
        </div>
        <div className="kpi rise" style={{ animationDelay: "120ms" }}>
          <div className="kpi-label">Within 24h</div>
          <div className="kpi-value" style={{ color: "var(--bull)" }}>{within}</div>
          <div className="kpi-sub">first signal → decision</div>
        </div>
        <div className="kpi rise" style={{ animationDelay: "180ms" }}>
          <div className="kpi-label">Median Cycle</div>
          <div className="kpi-value">{p50}<span style={{ fontSize: 16 }} className="muted"> h</span></div>
          <div className="kpi-sub">p50 latency</div>
        </div>
      </div>

      <div className="card-head">
        <h2>Founders</h2>
        <span className="muted" style={{ fontSize: 13 }}>persistent profiles, across ventures</span>
      </div>

      {people.length === 0 ? (
        <div className="empty">
          No founders seeded — start the API with <code>ECHO_SEED=1</code>, or ingest via <code>/docs</code>.
        </div>
      ) : (
        <div className="table-wrap rise">
          <table className="table">
            <thead>
              <tr>
                <th>Founder</th>
                <th style={{ width: 120 }}>Founder Score</th>
                <th style={{ width: 130 }} className="num">Conviction</th>
              </tr>
            </thead>
            <tbody>
              {people.map((p) => (
                <tr key={p.person_id} onClick={() => router.push(`/person/${p.person_id}`)} tabIndex={0}
                    onKeyDown={(e) => e.key === "Enter" && router.push(`/person/${p.person_id}`)}>
                  <td><span className="link-strong">{p.canonical_name}</span></td>
                  <td className="num">{Math.round(p.founder_score)}</td>
                  <td className="num" style={{ textAlign: "right" }}><ScoreChip score={p.founder_score} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
