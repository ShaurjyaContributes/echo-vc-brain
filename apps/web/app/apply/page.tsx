"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { apply } from "@/lib/api";

// The restraint is the feature (FAQ-4): two fields, nothing else.
export default function ApplyPage() {
  const router = useRouter();
  const [company, setCompany] = useState("");
  const [deck, setDeck] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const id = await apply(company, deck);
      router.push(`/opportunity/${id}`);
    } catch (err) {
      setError(String(err));
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 640 }}>
      <div className="page-head">
        <h1>Apply to ECHO</h1>
        <p>A company name and your deck. That is the whole application — ECHO finds the rest.</p>
      </div>

      <form onSubmit={submit} className="card" style={{ display: "grid", gap: 14 }}>
        <div>
          <label className="kpi-label" style={{ display: "block", marginBottom: 6 }}>Company name</label>
          <input className="input" placeholder="Acme Inc." value={company} onChange={(e) => setCompany(e.target.value)} required />
        </div>
        <div>
          <label className="kpi-label" style={{ display: "block", marginBottom: 6 }}>Deck text</label>
          <textarea className="textarea" placeholder="Paste your deck text (M1)…" value={deck} onChange={(e) => setDeck(e.target.value)} required rows={10} />
        </div>
        <div>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Analyzing…" : "Submit application"}</button>
        </div>
        {error && <p className="error">{error}</p>}
      </form>
    </main>
  );
}
