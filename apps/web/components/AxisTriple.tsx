// Invariant (impl.md §Frontend): three columns side by side, NO prop accepts a combined
// score. When axes disagree it names the conflict — that disagreement is what the
// investor is paid to adjudicate.
type EvidenceRef = { tier: string };
type Driver = { text: string; evidence_refs: EvidenceRef[] };
type Axis = {
  axis: string;
  score: number | null;
  rating: string | null;
  verdict: string | null;
  confidence: number;
  trend: string;
  drivers?: Driver[];
  risks?: Driver[];
};

// Evidence provenance: every driver/risk cites tiers (T0 unverified → T3 gold). The
// German-VC test — the reasoning is on screen, not hidden behind a number.
function TierChips({ refs }: { refs: EvidenceRef[] }) {
  const tiers = Array.from(new Set(refs.map((r) => r.tier))).filter(Boolean);
  if (tiers.length === 0) return null;
  return (
    <>
      {tiers.map((t) => (
        <span key={t} className="tier-chip" style={{ background: `var(--${t.toLowerCase()}, var(--neutral))` }} title={`Evidence tier ${t}`}>
          {t}
        </span>
      ))}
    </>
  );
}

function EvidenceList({ label, tone, items }: { label: string; tone: string; items: Driver[] }) {
  if (items.length === 0) return null;
  return (
    <div>
      <div style={{ fontSize: 11.5, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.04em", color: tone, marginBottom: 6 }}>{label}</div>
      <ul style={{ margin: 0, paddingLeft: 0, listStyle: "none", display: "grid", gap: 8 }}>
        {items.map((d, i) => (
          <li key={i} style={{ fontSize: 13, lineHeight: 1.5, display: "flex", gap: 8, alignItems: "flex-start" }}>
            <span style={{ color: tone, flexShrink: 0, marginTop: 1 }}>{label === "Drivers" ? "▲" : "▼"}</span>
            <span>
              {d.text} <TierChips refs={d.evidence_refs} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function AxisEvidence({ label, a }: { label: string; a: Axis }) {
  const drivers = a.drivers ?? [];
  const risks = a.risks ?? [];
  if (drivers.length === 0 && risks.length === 0) return null;
  return (
    <details open style={{ border: "1px solid var(--border)", borderRadius: 8, padding: "10px 12px", background: "var(--surface)" }}>
      <summary style={{ cursor: "pointer", fontSize: 13, fontWeight: 600 }}>
        {label} — <span className="muted" style={{ fontWeight: 400 }}>{drivers.length} driver{drivers.length === 1 ? "" : "s"} · {risks.length} risk{risks.length === 1 ? "" : "s"}</span>
      </summary>
      <div style={{ marginTop: 10, display: "grid", gap: 12 }}>
        <EvidenceList label="Drivers" tone="var(--bull)" items={drivers} />
        <EvidenceList label="Risks" tone="var(--bear)" items={risks} />
      </div>
    </details>
  );
}

function value(a: Axis): string {
  if (a.score !== null) return String(Math.round(a.score));
  return a.rating ?? a.verdict ?? "—";
}

// verdict/rating → chip class
function tone(a: Axis): string {
  const r = (a.rating ?? a.verdict ?? "").toLowerCase();
  if (r === "bull" || r === "alive" || r === "strong") return "chip-bull";
  if (r === "bear" || r === "dead" || r === "weak") return "chip-bear";
  return "chip-neutral";
}

function disagrees(founder: Axis, market: Axis, idea: Axis): string | null {
  const strongFounder = (founder.score ?? 0) >= 70;
  const badMarket = market.rating === "bear";
  const deadIdea = idea.verdict === "dead";
  if (strongFounder && (badMarket || deadIdea)) {
    return `Axes disagree: founder ${Math.round(founder.score ?? 0)} vs market ${market.rating}/idea ${idea.verdict}`;
  }
  return null;
}

const trendIcon = (t: string) => {
  const s = t.toLowerCase();
  if (s.includes("up") || s.includes("rise")) return <path d="m4 14 5-5 3 3 8-8" />;
  if (s.includes("down") || s.includes("fall")) return <path d="m4 10 5 5 3-3 8 8" />;
  return <path d="M4 12h16" />;
};

export function AxisTriple({ founder, market, idea }: { founder: Axis; market: Axis; idea: Axis }) {
  const conflict = disagrees(founder, market, idea);
  const col = (label: string, a: Axis) => (
    <div className="card" style={{ flex: 1, minWidth: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <span className="kpi-label">{label}</span>
        <span className={`chip ${tone(a)}`}>{(a.rating ?? a.verdict ?? "—")}</span>
      </div>
      <div className="mono" style={{ fontSize: 30, fontWeight: 600, lineHeight: 1 }}>{value(a)}</div>
      <div className="muted" style={{ fontSize: 12, marginTop: 6, display: "flex", alignItems: "center", gap: 5 }}>
        <span className="mono">{Math.round(a.confidence * 100)}%</span> conf
        <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          {trendIcon(a.trend)}
        </svg>
        {a.trend}
      </div>
    </div>
  );
  return (
    <div className="stack" style={{ gap: 10 }}>
      {conflict && (
        <div className="banner banner-warn">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4" /><path d="M12 17h.01" />
          </svg>
          {conflict}
        </div>
      )}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        {col("Founder", founder)}
        {col("Market", market)}
        {col("Idea vs Market", idea)}
      </div>
      <div style={{ display: "grid", gap: 8 }}>
        <AxisEvidence label="Founder" a={founder} />
        <AxisEvidence label="Market" a={market} />
        <AxisEvidence label="Idea vs Market" a={idea} />
      </div>
    </div>
  );
}
