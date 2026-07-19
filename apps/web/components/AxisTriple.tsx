// Invariant (impl.md §Frontend): three columns side by side, NO prop accepts a combined
// score. When axes disagree it names the conflict — that disagreement is what the
// investor is paid to adjudicate.
type Axis = {
  axis: string;
  score: number | null;
  rating: string | null;
  verdict: string | null;
  confidence: number;
  trend: string;
};

function value(a: Axis): string {
  if (a.score !== null) return String(Math.round(a.score));
  return a.rating ?? a.verdict ?? "—";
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

export function AxisTriple({ founder, market, idea }: { founder: Axis; market: Axis; idea: Axis }) {
  const conflict = disagrees(founder, market, idea);
  const col = (label: string, a: Axis) => (
    <div style={{ flex: 1, padding: 12, background: "#fff", borderRadius: 10, border: "1px solid #eee" }}>
      <div style={{ fontSize: 12, color: "#889", textTransform: "uppercase" }}>{label}</div>
      <div style={{ fontSize: 24, fontVariantNumeric: "tabular-nums" }}>{value(a)}</div>
      <div style={{ fontSize: 12, color: "#667" }}>
        {Math.round(a.confidence * 100)}% conf · {a.trend}
      </div>
    </div>
  );
  return (
    <div>
      {conflict && (
        <div style={{ background: "#fdf0d8", color: "#7a5", padding: "6px 10px", borderRadius: 8, fontSize: 13, marginBottom: 8 }}>
          ⚠ {conflict}
        </div>
      )}
      <div style={{ display: "flex", gap: 10 }}>
        {col("Founder", founder)}
        {col("Market", market)}
        {col("Idea vs Market", idea)}
      </div>
    </div>
  );
}
