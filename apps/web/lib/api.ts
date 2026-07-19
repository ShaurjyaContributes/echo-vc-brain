// Single place the frontend talks to the API. Real client generation (openapi-typescript)
// replaces these hand types once the OpenAPI schema is wired.
const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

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

export type Axis = {
  axis: string;
  score: number | null;
  rating: string | null;
  verdict: string | null;
  confidence: number;
  trend: string;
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
  ventures: string[];
  channels: string[];
  sources: string[];
};

export async function getPerson(id: string): Promise<Person> {
  const res = await fetch(`${API_BASE}/api/persons/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`fetch failed: ${res.status}`);
  return (await res.json()) as Person;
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

export type CycleTime = { p50_hours: number | null; p90_hours: number | null; pct_within_sla: number | null; count: number };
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

export type PersonRow = { person_id: string; canonical_name: string; founder_score: number };
export async function listPersons(): Promise<{ people: PersonRow[] }> {
  return (await fetch(`${API_BASE}/api/persons`, { cache: "no-store" })).json();
}

export async function createProbe(personId: string): Promise<{ token?: string; error?: string }> {
  const res = await fetch(`${API_BASE}/api/persons/${personId}/probe`, { method: "POST" });
  if (res.status === 409) return { error: "Not cold-start — this founder already has enough evidence." };
  if (!res.ok) throw new Error(`probe failed: ${res.status}`);
  return await res.json();
}
