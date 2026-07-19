"use client";

import { use, useEffect, useState } from "react";
import {
  createProbe, getPerson, getFounderMemo, draftOutreach, sendOutreach, getConfig,
  type Person, type ProbeIssue, type FounderMemo, type OutreachDraft, type OutreachSent, type AppConfig,
} from "@/lib/api";
import { ScoreWithInterval } from "@/components/ScoreWithInterval";
import { ScoreComponents } from "@/components/ScoreComponents";
import { AxisTriple } from "@/components/AxisTriple";

function SimChip({ label = "simulated" }: { label?: string }) {
  return <span className="chip chip-sim">{label}</span>;
}

function decisionTone(action: string): string {
  const a = action.toLowerCase();
  if (a.includes("pass") || a.includes("reject") || a.includes("no")) return "banner-warn";
  return "banner-primary";
}

// The screen no competitor has: a Person that outlives any single company (P5).
export default function PersonPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [person, setPerson] = useState<Person | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);

  // probe
  const [probe, setProbe] = useState<ProbeIssue | null>(null);
  const [probeBusy, setProbeBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  // memo
  const [memo, setMemo] = useState<FounderMemo | null>(null);
  const [memoBusy, setMemoBusy] = useState(false);
  const [memoErr, setMemoErr] = useState<string | null>(null);
  const [bear, setBear] = useState(false);

  // outreach
  const [draft, setDraft] = useState<OutreachDraft | null>(null);
  const [outreachBusy, setOutreachBusy] = useState(false);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [to, setTo] = useState("");
  const [sent, setSent] = useState<OutreachSent>(null);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    getPerson(id).then(setPerson).catch((e) => setError(String(e)));
    getConfig().then(setConfig).catch(() => {});
  }, [id]);

  async function runProbe() {
    setProbeBusy(true);
    setProbe(null);
    setCopied(false);
    try {
      setProbe(await createProbe(id));
    } catch (e) {
      setProbe({ error: String(e) });
    } finally {
      setProbeBusy(false);
    }
  }

  async function copyLink(link: string) {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch { /* clipboard unavailable */ }
  }

  async function genMemo() {
    setMemoBusy(true);
    setMemoErr(null);
    try {
      setMemo(await getFounderMemo(id));
    } catch (e) {
      setMemoErr(String(e));
    } finally {
      setMemoBusy(false);
    }
  }

  async function genOutreach() {
    setOutreachBusy(true);
    try {
      const res = await draftOutreach(id);
      if (res.draft) {
        setDraft(res.draft);
        setSubject(res.draft.subject);
        setBody(res.draft.body);
      }
      setSent(res.sent);
    } finally {
      setOutreachBusy(false);
    }
  }

  async function send() {
    setSending(true);
    try {
      setSent(await sendOutreach(id, to, subject, body));
    } catch (e) {
      setSent({ live: false, ok: false, note: String(e) });
    } finally {
      setSending(false);
    }
  }

  if (error) return <p className="error">{error}</p>;
  if (!person) return <p className="muted">Loading profile…</p>;

  const fs = person.founder_score;
  const marketLive = config?.market_live ?? true;
  const composioLive = config?.composio_live ?? true;

  return (
    <main className="stack">
      <div className="page-head" style={{ marginBottom: 0 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <h1>{person.canonical_name}</h1>
          <span
            className="chip chip-neutral"
            title="Conviction = founder score × confidence × momentum. A priority for the queue — it never replaces the three axes."
            style={{ cursor: "help" }}
          >
            Conviction <span className="num">{Math.round(person.conviction)}</span>
          </span>
        </div>
        <p>
          {person.ventures.length} venture{person.ventures.length === 1 ? "" : "s"} · Founder Score follows the person, never resets
        </p>
      </div>

      <div className="card">
        <div className="card-head">
          <h3>Founder Score</h3>
          <ScoreWithInterval value={fs.headline} lo={fs.interval_lo} hi={fs.interval_hi} confidence={fs.confidence} />
        </div>
        <ScoreComponents shipping={fs.shipping} depth={fs.depth} pull={fs.pull} trajectory={fs.trajectory} />

        <div style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <button className="btn btn-primary" onClick={runProbe} disabled={probeBusy}>
            <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3z" />
            </svg>
            {probeBusy ? "Issuing…" : "Run cold-start probe"}
          </button>
        </div>

        {probe && probe.error && (
          <div className="banner banner-warn" style={{ marginTop: 12 }}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4" /><path d="M12 17h.01" />
            </svg>
            {probe.error}
          </div>
        )}

        {probe && probe.token && (
          <div className="card" style={{ marginTop: 12, background: "var(--bg)" }}>
            <div className="card-head">
              <h3>Cold-start probe issued</h3>
              {probe.time_box_minutes != null && (
                <span className="chip chip-amber"><span className="num">{probe.time_box_minutes}</span> min</span>
              )}
            </div>
            {probe.prompt && <p style={{ fontSize: 13.5 }}>{probe.prompt}</p>}
            <div style={{ marginTop: 12, display: "grid", gap: 6 }}>
              <span className="kpi-label">Shareable founder link</span>
              <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                <code className="mono" style={{ fontSize: 12.5, wordBreak: "break-all", flex: 1, minWidth: 200 }}>
                  {typeof window !== "undefined" ? `${window.location.origin}/probe/${probe.token}` : `/probe/${probe.token}`}
                </code>
                <button className="btn" onClick={() => copyLink(`${window.location.origin}/probe/${probe.token}`)}>
                  {copied ? "Copied" : "Copy link"}
                </button>
              </div>
              <span className="muted" style={{ fontSize: 12.5 }}>
                Send this link to the founder — they complete it, and it becomes T1 evidence.
              </span>
            </div>
          </div>
        )}
      </div>

      {/* ---------- Investment Memo ---------- */}
      <div className="card">
        <div className="card-head">
          <h3>Investment Memo</h3>
          {memo ? (
            <div className="toggle" role="group" aria-label="Memo perspective">
              <button className={bear ? "" : "on-bull"} onClick={() => setBear(false)} aria-pressed={!bear}>Bull</button>
              <button className={bear ? "on-bear" : ""} onClick={() => setBear(true)} aria-pressed={bear}>Bear</button>
            </div>
          ) : (
            <button className="btn btn-primary" onClick={genMemo} disabled={memoBusy}>
              {memoBusy ? "Generating… (live analysis)" : "Generate memo"}
            </button>
          )}
        </div>

        {memoErr && <p className="error">{memoErr}</p>}
        {memoBusy && !memo && <p className="muted">Generating… (live analysis) — this runs the model, ~5–10s.</p>}

        {memo && (
          <div className="stack">
            <div className={`banner ${decisionTone(memo.decision.action)}`}>
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
              </svg>
              <span><strong>Decision: {memo.decision.action}</strong> — {memo.decision.label}</span>
              <span className="muted" style={{ marginLeft: "auto", fontSize: 12 }}>{memo.decision.rule_id}</span>
            </div>

            <AxisTriple founder={memo.screening.founder} market={memo.screening.market} idea={memo.screening.idea_vs_market} />

            {memo.memo.gaps.length > 0 && (
              <div className="banner banner-warn" style={{ alignItems: "flex-start" }}>
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ marginTop: 2 }}>
                  <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4" /><path d="M12 17h.01" />
                </svg>
                <div>
                  <strong style={{ fontSize: 13 }}>Gaps ({memo.memo.gaps.length})</strong>
                  <ul style={{ margin: "4px 0 0", paddingLeft: 16, fontWeight: 400 }}>
                    {memo.memo.gaps.map((g, i) => <li key={i} style={{ fontSize: 13 }}>{g}</li>)}
                  </ul>
                </div>
              </div>
            )}

            {bear ? (
              <ul style={{ display: "grid", gap: 10 }}>
                {memo.adversarial.conditions.map((c, i) => (
                  <li key={i} style={{ paddingLeft: 12, borderLeft: "3px solid var(--bear)" }}>
                    <strong>{c.condition}</strong>
                    <div className="muted" style={{ fontSize: 13, marginTop: 2 }}>Settle with: {c.evidence_that_would_settle}</div>
                  </li>
                ))}
              </ul>
            ) : (
              <div style={{ display: "grid", gap: 14 }}>
                {memo.memo.sections.map((s, i) => (
                  <div key={i} style={{ paddingLeft: 12, borderLeft: "3px solid var(--secondary)" }}>
                    <strong>{s.title}</strong>
                    <p style={{ marginTop: 3, color: "var(--text)" }}>{s.body}</p>
                  </div>
                ))}
              </div>
            )}

            <div style={{ borderTop: "1px solid var(--border)", paddingTop: 12, display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", fontSize: 13.5 }}>
              <strong>Market</strong>
              {!marketLive && <SimChip />}
              <span className="muted">
                {memo.market.sector} · TAM <span className="num">${memo.market.tam_usd_b}B</span> · growth{" "}
                <span className="num">{memo.market.growth_pct}%</span> · {memo.market.timing}
                {memo.market.competitors.length > 0 && <> · competitors: {memo.market.competitors.join(", ")}</>}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* ---------- Outreach ---------- */}
      <div className="card">
        <div className="card-head">
          <h3>Outreach</h3>
          {!draft && (
            <button className="btn btn-primary" onClick={genOutreach} disabled={outreachBusy}>
              {outreachBusy ? "Drafting…" : "Draft outreach"}
            </button>
          )}
        </div>

        {draft && (
          <div className="stack">
            <label style={{ display: "grid", gap: 6 }}>
              <span className="kpi-label">To</span>
              <input className="input" type="email" value={to} onChange={(e) => setTo(e.target.value)} placeholder="founder@example.com" />
            </label>
            <label style={{ display: "grid", gap: 6 }}>
              <span className="kpi-label">Subject</span>
              <input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} />
            </label>
            <label style={{ display: "grid", gap: 6 }}>
              <span className="kpi-label">Body</span>
              <textarea className="textarea" rows={8} value={body} onChange={(e) => setBody(e.target.value)} />
            </label>
            <div className="muted" style={{ fontSize: 12.5 }}>
              Cited artefact: {draft.cited_evidence}
            </div>

            {!composioLive && (
              <div className="banner banner-warn" style={{ fontSize: 13 }}>
                <SimChip />
                simulated send — set COMPOSIO_API_KEY for real Gmail/LinkedIn
              </div>
            )}

            <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
              <button className="btn btn-primary" onClick={send} disabled={sending || !to}>
                {sending ? "Sending…" : "Send"}
              </button>
              {sent && (
                <span className={sent.ok ? "chip chip-bull" : "chip chip-bear"}>
                  {sent.status ?? sent.note ?? (sent.ok ? "sent" : "failed")}
                </span>
              )}
              {sent && !sent.live && <SimChip />}
            </div>
          </div>
        )}
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
        {person.ventures.length > 0 && (
          <div className="card">
            <h3 style={{ marginBottom: 10 }}>Ventures</h3>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {person.ventures.map((v, i) => <span key={i} className="chip chip-neutral">{v}</span>)}
            </div>
          </div>
        )}

        <div className="card">
          <h3 style={{ marginBottom: 10 }}>How we found them</h3>
          {person.channels.length === 0 ? (
            <p className="muted" style={{ fontSize: 13 }}>No sourcing channel recorded.</p>
          ) : (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {person.channels.map((c, i) => <span key={i} className="chip chip-amber">{c}</span>)}
            </div>
          )}
        </div>
      </div>

      {person.sources.length > 0 && (
        <div className="card">
          <h3 style={{ marginBottom: 10 }}>Sources</h3>
          <div style={{ display: "grid", gap: 6 }}>
            {person.sources.map((s) => (
              <a key={s} href={s} target="_blank" rel="noreferrer" className="ext-link">{s}</a>
            ))}
          </div>
        </div>
      )}
    </main>
  );
}
