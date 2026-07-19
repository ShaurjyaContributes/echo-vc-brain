"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { listPersons, getCycleTime, type PersonRow, type CycleTime } from "@/lib/api";

function ConvictionChip({ score }: { score: number }) {
  const cls = score >= 70 ? "chip-bull" : score >= 45 ? "chip-amber" : "chip-bear";
  return <span className={`chip ${cls}`}><span className="num">{Math.round(score)}</span></span>;
}

const CONVICTION_HELP =
  "Conviction = founder score × confidence × momentum. A priority for the queue — it never replaces the three axes.";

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

      <div className="grid kpi-row" style={{ marginBottom: "var(--gap)" }}>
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

      <div className="card-head" style={{ marginTop: "var(--gap)" }}>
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
                <th className="num" style={{ width: 130 }}>Founder Score</th>
                <th className="num" style={{ width: 140 }}>
                  <span title={CONVICTION_HELP} style={{ cursor: "help", display: "inline-flex", alignItems: "center", gap: 4 }}>
                    Conviction
                    <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <circle cx="12" cy="12" r="10" /><path d="M12 16v-4" /><path d="M12 8h.01" />
                    </svg>
                  </span>
                </th>
              </tr>
            </thead>
            <tbody>
              {people.map((p) => (
                <tr key={p.person_id} onClick={() => router.push(`/person/${p.person_id}`)} tabIndex={0}
                    onKeyDown={(e) => e.key === "Enter" && router.push(`/person/${p.person_id}`)}>
                  <td><span className="link-strong">{p.canonical_name}</span></td>
                  <td className="num">{Math.round(p.founder_score)}</td>
                  <td className="num"><ConvictionChip score={p.conviction} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
