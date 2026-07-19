"""Cycle-time percentiles + channel yield, both pure over the event log."""

from datetime import datetime, timezone

from echo.core.events import InMemoryEventStore, emit
from echo.metrics.channel_yield import channel_yield_board, yield_from_counts
from echo.metrics.cycle_time import cycle_time_board, cycle_time_metrics

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_cycle_time_metrics_and_sla():
    m = cycle_time_metrics([2.0, 6.0, 30.0, 48.0], sla_hours=24.0)
    assert m["count"] == 4
    assert m["p50_hours"] in (6.0, 30.0)  # nearest-rank
    assert m["pct_within_sla"] == 0.5  # two of four under 24h


def test_cycle_time_empty():
    assert cycle_time_metrics([])["count"] == 0


def test_percentile_nearest_rank_not_bankers_rounding():
    """B1 regression: round() half-to-even understated p50/p90 at half-integer ranks."""
    from echo.metrics.cycle_time import percentile

    assert percentile([10, 20, 30, 40, 100], 50) == 30  # true median, not 20
    assert percentile([10, 20, 30, 40, 100], 90) == 100  # tail, not 40


def test_cycle_time_board_reads_decision_events():
    store = InMemoryEventStore()
    for ms in (3_600_000, 90_000_000):  # 1h, 25h
        emit(store, entity_type="opportunity", entity_id="o", event_type="decision.reached",
             payload={"duration_ms": ms}, source="pipeline", occurred_at=T0)
    board = cycle_time_board(store)
    assert board["count"] == 2 and board["pct_within_sla"] == 0.5


def test_channel_yield_prioritizes_outcomes_not_volume():
    store = InMemoryEventStore()
    # channel A: 3 candidates, 2 funded; channel B: 5 candidates, 0 funded
    for _ in range(3):
        emit(store, entity_type="person", entity_id="p", event_type="person.channel_added",
             payload={"channel": "A"}, source="w", occurred_at=T0)
    for _ in range(5):
        emit(store, entity_type="person", entity_id="p", event_type="person.channel_added",
             payload={"channel": "B"}, source="w", occurred_at=T0)
    for _ in range(2):
        emit(store, entity_type="person", entity_id="p", event_type="outcome.funded",
             payload={"channel": "A"}, source="decision", occurred_at=T0)

    board = channel_yield_board(store)
    a = next(r for r in board if r["channel"] == "A")
    b = next(r for r in board if r["channel"] == "B")
    assert a["yield"] > b["yield"]  # A funds, B just produces volume
    assert board[0]["channel"] == "A"  # sorted by yield
    assert b["suggested_budget"] >= 0  # cold channel keeps an exploration floor


def test_yield_from_counts_guards_zero():
    assert yield_from_counts(0, 0) == 0.0


def test_channel_budgets_sum_to_one():
    """M2 regression: budgets are normalized — no unallocated remainder when all cold."""
    store = InMemoryEventStore()
    for ch in ("A", "B"):  # two cold channels, no outcomes
        emit(store, entity_type="person", entity_id="p", event_type="person.channel_added",
             payload={"channel": ch}, source="w", occurred_at=T0)
    board = channel_yield_board(store)
    assert abs(sum(r["suggested_budget"] for r in board) - 1.0) < 1e-9
