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
    <span style={{ fontVariantNumeric: "tabular-nums" }}>
      <strong>{Math.round(value)}</strong> ± {half}{" "}
      <small style={{ color: "#667" }}>({Math.round(confidence * 100)}% confidence)</small>
    </span>
  );
}
