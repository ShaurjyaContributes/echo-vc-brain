import type { Screening, Market, BearCase } from "@/lib/api";

// SWOT as a 2x2, synthesised from structured signals — NOT parsed from prose:
//   Strengths     = founder + idea drivers
//   Weaknesses    = founder + idea risks
//   Opportunities = market drivers + the market-size line
//   Threats       = market risks + competitors + the adversarial bear conditions
// ponytail: caps each cell at CAP items so the grid never overflows; raise CAP if a VC asks.
const CAP = 4;

const firstSentence = (s: string) => {
  const m = s.match(/^.*?[.!?](\s|$)/);
  return (m ? m[0] : s).trim();
};

function Quad({
  label,
  tone,
  items,
}: {
  label: string;
  tone: "bull" | "bear" | "primary" | "amber";
  items: string[];
}) {
  const tint = {
    bull: { bg: "#ECFDF5", bd: "#A7F3D0", fg: "var(--bull)" },
    bear: { bg: "#FEF2F2", bd: "#FECACA", fg: "var(--bear)" },
    primary: { bg: "#EFF6FF", bd: "#BFDBFE", fg: "var(--primary)" },
    amber: { bg: "#FFFBEB", bd: "#FDE68A", fg: "#92400E" },
  }[tone];
  return (
    <div style={{ background: tint.bg, border: `1px solid ${tint.bd}`, borderRadius: 8, padding: 12 }}>
      <div style={{ fontSize: 12, fontWeight: 700, letterSpacing: "0.04em", textTransform: "uppercase", color: tint.fg, marginBottom: 8 }}>
        {label}
      </div>
      {items.length === 0 ? (
        <p className="muted" style={{ fontSize: 12.5 }}>none surfaced</p>
      ) : (
        <ul style={{ margin: 0, paddingLeft: 16, display: "grid", gap: 6 }}>
          {items.slice(0, CAP).map((t, i) => (
            <li key={i} style={{ fontSize: 12.5, lineHeight: 1.45, color: "var(--text)" }}>{t}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function Swot({ screening, market, adversarial }: { screening: Screening; market: Market; adversarial: BearCase }) {
  const txt = (d?: { text: string }[]) => (d ?? []).map((x) => x.text);

  const strengths = [...txt(screening.founder.drivers), ...txt(screening.idea_vs_market.drivers)];
  const weaknesses = [...txt(screening.founder.risks), ...txt(screening.idea_vs_market.risks)];
  const opportunities = [
    `${market.sector} — TAM $${market.tam_usd_b}B, growing ${market.growth_pct}%/yr (${market.timing})`,
    ...txt(screening.market.drivers),
  ];
  const threats = [
    ...(market.competitors.length ? [`Competition: ${market.competitors.join(", ")}`] : []),
    ...txt(screening.market.risks),
    ...adversarial.conditions.map((c) => firstSentence(c.condition)),
  ];

  return (
    <div className="card">
      <div className="card-head">
        <h3>SWOT</h3>
        <span className="muted" style={{ fontSize: 12 }}>synthesised from scored evidence</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }}>
        <Quad label="Strengths" tone="bull" items={strengths} />
        <Quad label="Weaknesses" tone="bear" items={weaknesses} />
        <Quad label="Opportunities" tone="primary" items={opportunities} />
        <Quad label="Threats" tone="amber" items={threats} />
      </div>
    </div>
  );
}
