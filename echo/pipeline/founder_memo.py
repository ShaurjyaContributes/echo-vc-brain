"""Per-founder investment memo — real reasoning over a founder's real footprint.

Unlike the deck-driven opportunity memo, this builds a dossier from a Person's actual evidence
(GitHub/HN/arXiv signals, sources, score) + a market snapshot, then runs the three axis
reasoners -> ThreeAxisScorer -> DecisionPolicy -> MemoComposer -> Adversary. Live LLM when a
key is set; the market leg is simulated-with-a-hook.
"""

from datetime import datetime

from echo.agents.axis_reasoners import reason_founder, reason_idea, reason_market
from echo.agents.memo import adversary, compose_memo
from echo.core.events import EventStore
from echo.identity.resolve import PersonIndex
from echo.llm.client import LLMClient
from echo.memory.projections import channels_for, founder_evidence, project_founder_score
from echo.scoring.axes import build_screening_result
from echo.scoring.conviction import conviction_score
from echo.scoring.decision import decide
from echo.tools.market import market_snapshot


def _dossier(store: EventStore, index: PersonIndex, pid: str, as_of: datetime, fs, market: dict) -> str:
    person = index.get(pid)
    evidence = founder_evidence(store, pid, as_of)
    channels = channels_for(store, pid)
    ev_line = "; ".join(f"{e.signal_type}[{e.tier}]" for e in evidence) or "thin public footprint"
    return "\n".join([
        f"Founder: {person.canonical_name}",
        "Sources: " + ", ".join(f"{src}:{h}" for src, h in sorted(person.aliases)),
        f"Founder Score: {round(fs.headline)}±{round((fs.interval_hi - fs.interval_lo) / 2)} "
        f"(shipping {round(fs.shipping)}, depth {round(fs.depth)}, pull {round(fs.pull)}, "
        f"trajectory {round(fs.trajectory)}; confidence {round(fs.confidence * 100)}%)",
        f"Observed evidence: {ev_line}",
        ("Channels: " + ", ".join(channels)) if channels else "Channels: none recorded",
        f"Market (simulated): TAM ${market['tam_usd_b']}B, growth {market['growth_pct']}%/yr, "
        f"timing {market['timing']}, competitors {', '.join(market['competitors'])}",
    ])


def generate_founder_memo(store: EventStore, index: PersonIndex, pid: str, client: LLMClient, as_of: datetime) -> dict:
    fs = project_founder_score(store, pid, as_of)
    market = market_snapshot(sector="ai / developer tools")  # sector inference is a future hook
    dossier = _dossier(store, index, pid, as_of, fs, market)

    founder_r = reason_founder(dossier, client)
    market_r = reason_market(dossier, client)
    idea_r = reason_idea(dossier, client)
    screening = build_screening_result(fs, founder_r, market_r, idea_r)
    decision = decide(screening)

    memo = compose_memo(dossier, client, guard=False)
    memo.matched_rule_id = decision.rule_id
    bear = adversary("\n".join(s.body for s in memo.sections) or dossier, client)

    return {
        "founder_score": fs.model_dump(),
        "conviction": conviction_score(fs),
        "screening": screening.model_dump(),
        "decision": decision.model_dump(),
        "memo": memo.model_dump(),
        "adversarial": bear.model_dump(),
        "market": market,
    }
