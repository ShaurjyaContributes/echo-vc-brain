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
    <div style={{ display: "grid", gap: 4, maxWidth: 320 }}>
      {rows.map(([label, v]) => (
        <div key={label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 78, fontSize: 13 }}>{label}</span>
          <div style={{ flex: 1, background: "#eee", height: 8, borderRadius: 4 }}>
            <div style={{ width: `${v}%`, background: "#1f4e79", height: 8, borderRadius: 4 }} />
          </div>
          <span style={{ width: 28, textAlign: "right", fontSize: 13, fontVariantNumeric: "tabular-nums" }}>
            {Math.round(v)}
          </span>
        </div>
      ))}
    </div>
  );
}
