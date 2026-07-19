// Invariant (impl.md §Frontend): a point estimate can never render alone. Given a
// value without bounds, this throws in dev — the type + this guard make a bare number
// unrepresentable anywhere in the app.
export function ScoreWithInterval({
  value,
  lo,
  hi,
  confidence,
}: {
  value: number;
  lo?: number;
  hi?: number;
  confidence: number;
}) {
  if (lo === undefined || hi === undefined) {
    if (process.env.NODE_ENV !== "production") {
      throw new Error("ScoreWithInterval requires lo and hi — a point estimate cannot render alone");
    }
    return null;
  }
  const half = Math.round((hi - lo) / 2);
  return (
    <span className="mono" style={{ display: "inline-flex", alignItems: "baseline", gap: 6 }}>
      <strong style={{ fontSize: 26, fontWeight: 600 }}>{Math.round(value)}</strong>
      <span className="muted" style={{ fontSize: 15 }}>± {half}</span>
      <span className="muted" style={{ fontSize: 12, fontFamily: "var(--font-ui)" }}>
        {Math.round(confidence * 100)}% confidence
      </span>
    </span>
  );
}
