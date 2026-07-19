"""Conviction score — a transparent 0-100 PRIORITY for ordering the Conviction Queue.

It is a *ranking aid*, not a truth that replaces the three axes: it says "look at this
founder first", nothing more. It is high when the founder score is high AND we are confident
in it (well-evidenced), nudged by momentum. Pure function of the FounderScore, so it's
explainable and reproducible.

    conviction = headline · (0.6 + 0.4·confidence) · (1 ± 0.1·momentum)
"""

from echo.core.models import FounderScore


def conviction_score(fs: FounderScore) -> int:
    trust = 0.6 + 0.4 * fs.confidence  # a confident 60 outranks a shaky 60
    momentum = 1.0 + 0.1 * ((fs.trajectory - 50.0) / 50.0)  # ±10% for rising/falling trajectory
    return round(max(0.0, min(100.0, fs.headline * trust * momentum)))
