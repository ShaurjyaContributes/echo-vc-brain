// Four bars, rendered adjacent to any headline founder number (impl.md §Frontend).
export function ScoreComponents({
  shipping,
  depth,
  pull,
  trajectory,
}: {
  shipping: number;
  depth: number;
  pull: number;
  trajectory: number;
}) {
  const rows: [string, number][] = [
    ["Shipping", shipping],
    ["Depth", depth],
    ["Pull", pull],
    ["Trajectory", trajectory],
  ];
  return (
    <div style={{ display: "grid", gap: 8, maxWidth: 360 }}>
      {rows.map(([label, v]) => (
        <div key={label} style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ width: 78, fontSize: 12.5, color: "var(--text-muted)", fontWeight: 500 }}>{label}</span>
          <div className="bar-track">
            <div className="bar-fill" style={{ width: `${Math.max(0, Math.min(100, v))}%` }} />
          </div>
          <span className="mono" style={{ width: 26, textAlign: "right", fontSize: 13 }}>{Math.round(v)}</span>
        </div>
      ))}
    </div>
  );
}
