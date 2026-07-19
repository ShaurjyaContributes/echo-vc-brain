// Single place the frontend talks to the API. Real client generation (openapi-typescript)
// replaces these hand types once the OpenAPI schema is wired.
// Accept a bare host (e.g. from Render service-linking) as well as a full URL.
const RAW_API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";
const API_BASE = /^https?:\/\//.test(RAW_API_BASE) ? RAW_API_BASE : `https://${RAW_API_BASE}`;

export type Claim = {
  text: string;
  claim_type: string;
  asserted_by: string;
  locator: { slide_no: number; text_span: string };
  verification_state: string;
  trust_score: number | null;
};

export type FounderScore = {
  shipping: number;
  depth: number;
  pull: number;
  trajectory: number;
  headline: number;
  interval_lo: number;
  interval_hi: number;
  confidence: number;
};

export type EvidenceRef = { evidence_id: string; tier: string; locator: unknown };
export type Driver = { text: string; evidence_refs: EvidenceRef[] };
export type Axis = {
  axis: string;
  score: number | null;
  rating: string | null;
  verdict: string | null;
  confidence: number;
  trend: string;
  drivers?: Driver[];
  risks?: Driver[];
};

export type Screening = { founder: Axis; market: Axis; idea_vs_market: Axis };

export type Decision = { action: string; rule_id: string; label: string; side_effect: string | null };

export type MemoSection = { title: string; body: string; evidence_refs: unknown[] };
export type Memo = { sections: MemoSection[]; gaps: string[] };

export type BearCase = { conditions: { condition: string; evidence_that_would_settle: string }[] };

export type Dossier = {
  opportunity_id: string;
  company_name: string;
  claims: Claim[];
  founder_score: FounderScore;
  screening: Screening;
  decision: Decision;
  contradictions: { claim_a: number; claim_b: number; rationale: string }[];
  memo: Memo;
  adversarial: BearCase;
};

export async function apply(companyName: string, deckText: string): Promise<string> {
  const res = await fetch(`${API_BASE}/api/applications`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ company_name: companyName, deck_text: deckText }),
  });
  if (!res.ok) throw new Error(`apply failed: ${res.status}`);
  return (await res.json()).opportunity_id as string;
}

export async function getDossier(id: string): Promise<Dossier> {
  const res = await fetch(`${API_BASE}/api/opportunities/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`fetch failed: ${res.status}`);
  return (await res.json()) as Dossier;
}

export type Person = {
  person_id: string;
  canonical_name: string;
  founder_score: FounderScore;
  conviction: number;
  ventures: string[];
  channels: string[];
  sources: string[];
};

export async function getPerson(id: string): Promise<Person> {
  const res = await fetch(`${API_BASE}/api/persons/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`fetch failed: ${res.status}`);
  return (await res.json()) as Person;
}

export type Market = { live: boolean; sector: string; tam_usd_b: number; growth_pct: number; timing: string; competitors: string[]; note: string };
export type FounderMemo = {
  founder_score: FounderScore;
  conviction: number;
  screening: Screening;
  decision: Decision;
  memo: Memo;
  adversarial: BearCase;
  market: Market;
};
export async function getFounderMemo(id: string): Promise<FounderMemo> {
  const res = await fetch(`${API_BASE}/api/persons/${id}/memo`, { cache: "no-store" });
  if (!res.ok) throw new Error(`memo failed: ${res.status}`);
  return (await res.json()) as FounderMemo;
}

export type OutreachDraft = { subject: string; body: string; cited_evidence: string };
export type OutreachSent = { live: boolean; ok: boolean; note?: string; status?: string; to?: string } | null;
export type OutreachState = { draft: OutreachDraft | null; sent: OutreachSent };
export async function draftOutreach(id: string): Promise<OutreachState> {
  const res = await fetch(`${API_BASE}/api/persons/${id}/outreach`, { method: "POST" });
  if (!res.ok) throw new Error(`outreach failed: ${res.status}`);
  return (await res.json()) as OutreachState;
}
export async function sendOutreach(id: string, to: string, subject: string, body: string): Promise<NonNullable<OutreachSent>> {
  const res = await fetch(`${API_BASE}/api/persons/${id}/outreach/send`, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ to, subject, body }),
  });
  if (!res.ok) throw new Error(`send failed: ${res.status}`);
  return await res.json();
}

export type AppConfig = { llm_live: boolean; composio_live: boolean; market_live: boolean; github_token: boolean };
export async function getConfig(): Promise<AppConfig> {
  return (await fetch(`${API_BASE}/api/config`, { cache: "no-store" })).json();
}

export type ProbeSpec = {
  kind: string;
  prompt: string;
  expected_artefact: string;
  time_box_minutes: number;
  anti_llm_controls: string[];
  submitted: boolean;
};

export type ProbeGrade = { total: number; max_total: number; passed: boolean };

export async function getProbe(token: string): Promise<ProbeSpec> {
  const res = await fetch(`${API_BASE}/api/probes/${token}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`fetch failed: ${res.status}`);
  return (await res.json()) as ProbeSpec;
}

export async function submitProbe(token: string, artefact: string): Promise<{ grade: ProbeGrade; founder_score: FounderScore }> {
  const res = await fetch(`${API_BASE}/api/probes/${token}/submit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ artefact }),
  });
  if (!res.ok) throw new Error(`submit failed: ${res.status}`);
  return await res.json();
}

export type CycleDecision = { company: string; hours: number; within_sla: boolean };
export type CycleTime = { p50_hours: number | null; p90_hours: number | null; pct_within_sla: number | null; count: number; recent?: CycleDecision[] };
export async function getCycleTime(): Promise<CycleTime> {
  return (await fetch(`${API_BASE}/api/metrics/cycle_time`, { cache: "no-store" })).json();
}

export type ChannelRow = { channel: string; candidates: number; funded: number; yield: number; suggested_budget: number };
export async function getChannelYield(): Promise<{ channels: ChannelRow[] }> {
  return (await fetch(`${API_BASE}/api/channels/yield`, { cache: "no-store" })).json();
}

export type QueryMatch = {
  person_id: string;
  name: string;
  founder_score: number;
  source: string | null; // "github" | "hackernews" | "arxiv"
  profile_url: string | null;
  item_url: string | null;
  item_name: string | null;
};
export type QueryResult = { query: string; sources: string[]; live: boolean; count: number; matches: QueryMatch[] };
export async function runQuery(q: string): Promise<QueryResult> {
  const res = await fetch(`${API_BASE}/api/query`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ q }),
  });
  if (!res.ok) throw new Error(`query failed: ${res.status}`);
  return await res.json();
}

export type PersonRow = { person_id: string; canonical_name: string; founder_score: number; conviction: number };
export async function listPersons(): Promise<{ people: PersonRow[] }> {
  return (await fetch(`${API_BASE}/api/persons`, { cache: "no-store" })).json();
}

export type ProbeIssue = { token?: string; kind?: string; prompt?: string; time_box_minutes?: number; error?: string };
export async function createProbe(personId: string): Promise<ProbeIssue> {
  const res = await fetch(`${API_BASE}/api/persons/${personId}/probe`, { method: "POST" });
  if (res.status === 409) return { error: "Not cold-start — this founder already has enough evidence." };
  if (!res.ok) throw new Error(`probe failed: ${res.status}`);
  return await res.json();
}
