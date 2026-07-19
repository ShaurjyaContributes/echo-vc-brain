// Invariant (impl.md §Frontend): `unverifiable` renders as a distinct grey "not
// verifiable" pill, never as a red zero. A null trust is honest, not a failure.
export function TrustChip({ state, trust }: { state: string; trust: number | null }) {
  const unverifiable = state === "unverifiable" || trust === null;
  const cls = unverifiable
    ? "trust-none"
    : trust! >= 0.66
      ? "trust-high"
      : trust! >= 0.33
        ? "trust-mid"
        : "trust-low";
  const label = unverifiable ? "not verifiable" : "trust";
  return (
    <span className={`chip ${cls}`}>
      {label}
      {!unverifiable && <span className="num">{Math.round(trust! * 100)}</span>}
    </span>
  );
}
