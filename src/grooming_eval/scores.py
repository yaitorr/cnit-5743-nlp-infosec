"""Checks on detector scores, shared by the harness and the metrics.

A leaf module: it imports nothing from the project, so ``grooming_eval.metrics`` can use it without
loading the harness or the dataset layer, and the harness can import the metrics without a cycle.
"""

import math
from collections.abc import Iterable


def nan_positions(scores: Iterable[float]) -> list[int]:
    """The 1-based positions of NaN scores.

    A value check: NaN is not equal to itself, so ``in`` or ``==`` would miss every NaN but the one
    object they were given.
    """
    return [i for i, s in enumerate(scores, start=1) if math.isnan(s)]
