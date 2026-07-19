// Invariant (impl.md §Frontend): `unverifiable` renders as a distinct grey "not
// verifiable" pill, never as a red zero. A null trust is honest, not a failure.
export function TrustChip({ state, trust }: { state: string; trust: number | null }) {
  const unverifiable = state === "unverifiable" || trust === null;
  const bg = unverifiable ? "#e6e6ea" : trust! >= 0.66 ? "#d8f0e0" : trust! >= 0.33 ? "#fdf0d8" : "#f6dede";
  const label = unverifiable ? "not verifiable" : `trust ${Math.round(trust! * 100)}`;
  return (
    <span
      style={{
        background: bg,
        color: "#334",
        borderRadius: 10,
        padding: "1px 8px",
        fontSize: 12,
        fontVariantNumeric: "tabular-nums",
      }}
    >
      {label}
    </span>
  );
}
