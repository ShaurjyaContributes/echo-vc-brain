import type { Market } from "@/lib/api";

// Market at a glance instead of one gray sentence: TAM + growth as bars, timing, rivals.
// Bars are scaled to fixed references ($100B, 50%/yr) so they read comparably deal-to-deal.
function Metric({ label, value, pct, tone = "var(--primary)" }: { label: string; value: string; pct: number; tone?: string }) {
  return (
    <div style={{ display: "grid", gap: 5 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span className="kpi-label">{label}</span>
        <span className="mono" style={{ fontSize: 15, fontWeight: 600 }}>{value}</span>
      </div>
      <div className="bar-track">
        <div className="bar-fill" style={{ width: `${Math.max(2, Math.min(100, pct))}%`, background: tone }} />
      </div>
    </div>
  );
}

export function MarketViz({ market }: { market: Market }) {
  return (
    <div className="card">
      <div className="card-head">
        <h3>Market</h3>
        <span className="chip chip-neutral">{market.sector}</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
        <Metric label="TAM (vs $100B ref)" value={`$${market.tam_usd_b}B`} pct={(market.tam_usd_b / 100) * 100} />
        <Metric label="Growth (vs 50%/yr ref)" value={`${market.growth_pct}%`} pct={(market.growth_pct / 50) * 100} tone="var(--bull)" />
      </div>
      <div style={{ marginTop: 14, display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", fontSize: 13 }}>
        <span className="kpi-label">Timing</span>
        <span className="chip chip-amber">{market.timing}</span>
        {market.competitors.length > 0 && (
          <>
            <span className="kpi-label" style={{ marginLeft: 8 }}>Competitors</span>
            {market.competitors.map((c) => <span key={c} className="chip chip-neutral">{c}</span>)}
          </>
        )}
      </div>
    </div>
  );
}
