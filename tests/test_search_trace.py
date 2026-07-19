"""Multi-attribute search (QueryPlanner + hybrid retrieval) and the reasoning trace."""

from datetime import datetime, timezone

from echo.agents.query import plan_query
from echo.core.events import InMemoryEventStore, emit
from echo.core.models import ConstraintSet
from echo.identity.resolve import Actor, PersonIndex
from echo.llm.client import FakeClient
from echo.llm import trace
from echo.llm.task import run_task
from echo.retrieval.hybrid import search_persons

AS_OF = datetime(2026, 6, 1, tzinfo=timezone.utc)


def _person(index, store, handle, name, geo, channel=None):
    pid = index.create_person(Actor(handle=handle, source="w", name=name, geo=geo))
    emit(store, entity_type="person", entity_id=pid, event_type="evidence.observed",
         payload={"signal_type": "deployed_product", "tier": "T1", "independence_group": handle},
         source="w", occurred_at=datetime(2026, 5, 1, tzinfo=timezone.utc))
    if channel:
        emit(store, entity_type="person", entity_id=pid, event_type="person.channel_added",
             payload={"channel": channel}, source="w", occurred_at=AS_OF)
    return pid


def test_query_planner_decomposes_to_constraints():
    c = plan_query("technical founder in DACH from MIT delta v",
                   FakeClient([{"geo": "DACH", "channels": ["MIT delta v"], "sectors": []}]))
    assert c.geo == "DACH" and "MIT delta v" in c.channels


def test_search_filters_and_returns_match_evidence():
    store, index = InMemoryEventStore(), PersonIndex()
    _person(index, store, "a", "Ann", "DACH", channel="MIT delta v")
    _person(index, store, "b", "Bob", "US_east")

    res = search_persons(ConstraintSet(geo="DACH", channels=["MIT delta v"]), store, index, AS_OF)
    assert [m["name"] for m in res["matches"]] == ["Ann"]
    assert res["matches"][0]["matched"] == {"geo": True, "channels": True}


def test_search_reports_relaxation_when_empty():
    store, index = InMemoryEventStore(), PersonIndex()
    _person(index, store, "a", "Ann", "DACH", channel="MIT delta v")
    # nobody is in US_east AND that channel -> geo gets relaxed to return anyone
    res = search_persons(ConstraintSet(geo="US_east", channels=["MIT delta v"]), store, index, AS_OF)
    assert "geo" in res["relaxed_constraints"]


def test_search_minimal_relaxation_excludes_non_matchers():
    """B2 regression: when two constraints each exclude everyone, relax the minimal subset —
    never return people who satisfy none."""
    store, index = InMemoryEventStore(), PersonIndex()
    _person(index, store, "a", "Ann", "DACH")               # geo yes, channel no
    _person(index, store, "b", "Bob", "US_east", channel="X")  # geo no, channel yes
    _person(index, store, "c", "Cara", "JP")                # neither

    res = search_persons(ConstraintSet(geo="DACH", channels=["X"]), store, index, AS_OF)
    names = {m["name"] for m in res["matches"]}
    assert "Cara" not in names  # matches neither surviving constraint -> excluded
    assert len(res["relaxed_constraints"]) == 1
    surviving = [k for k in ("geo", "channels") if k not in res["relaxed_constraints"]]
    for m in res["matches"]:
        assert all(m["matched"].get(k) for k in surviving)


def test_trace_records_a_step_per_llm_call():
    with trace.traced_run("run-1"):
        plan_query("founder in DACH", FakeClient([{"geo": "DACH"}]))
    steps = trace.get_trace("run-1")
    assert len(steps) == 1 and steps[0].task_id == "query.plan"


def test_trace_noop_outside_a_run():
    # a call with no active run must not raise
    plan_query("x", FakeClient([{"geo": "DACH"}]))
