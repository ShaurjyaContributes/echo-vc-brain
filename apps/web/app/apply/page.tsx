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
    <main>
      <h1>Apply to ECHO</h1>
      <p style={{ color: "#667" }}>A company name and your deck. That is the whole application — ECHO finds the rest.</p>
      <form onSubmit={submit} style={{ display: "grid", gap: 12, marginTop: 20 }}>
        <input
          placeholder="Company name"
          value={company}
          onChange={(e) => setCompany(e.target.value)}
          required
          style={{ padding: 10, borderRadius: 8, border: "1px solid #ccd" }}
        />
        <textarea
          placeholder="Paste your deck text (M1)"
          value={deck}
          onChange={(e) => setDeck(e.target.value)}
          required
          rows={10}
          style={{ padding: 10, borderRadius: 8, border: "1px solid #ccd", fontFamily: "inherit" }}
        />
        <button disabled={busy} style={{ padding: "10px 16px", borderRadius: 8, background: "#1f4e79", color: "#fff", border: 0 }}>
          {busy ? "Analyzing…" : "Submit"}
        </button>
        {error && <p style={{ color: "#b33" }}>{error}</p>}
      </form>
    </main>
  );
}
