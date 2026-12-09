"""Sentinel behind the ``Detector`` interface: index matching, aggregated over every prefix.

Sentinel scores each message on its own (how much closer it is to the index's positive examples
than to its negative ones), then aggregates a batch of scores into one number. A message's score
does not depend on the other messages, so every prefix is scored by encoding each distinct message
once and aggregating ``scores[:n]`` for each ``n``: one encoding per distinct message, not one per
prefix. The aggregation itself runs once per prefix (quadratic, but cheap next to encoding).

Two departures from calling ``calculate_rare_class_affinity`` on each prefix (decision-34):

* **Every position counts.** Sentinel keys its per-message scores by text, so repeated messages
  ("ok", "lol") collapse to one score in its own aggregate. Here each distinct text is scored once
  and its score is put back at every position it occurs, so ``n`` means "messages seen", and the
  skewness floor (no score below 10 messages) falls at the tenth message.
* **The aggregator is called here**, on that per-position list, with Sentinel's own aggregator
  functions (``skewness_detector``, ``top_k_mean_detector``).

This module does not import ``sentinel`` at import time: the factories do, so the wrapper's own
logic can be tested where Sentinel is not installed.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import partial
from typing import TYPE_CHECKING, Final, TypedDict

import numpy as np

from grooming_eval.data import Message
from grooming_eval.scores import nan_positions
from grooming_eval.show_chat import show_chat

if TYPE_CHECKING:
    from sentinel.sentinel_local_index import SentinelLocalIndex

Aggregator = Callable[[np.ndarray], float]

# Sentinel logs every text it scores at DEBUG ("Query: ..."), so a run with DEBUG logging on would
# write chat into its logs. The wrapper raises that logger to INFO (AGENTS.md: no raw chat in logs),
# unless the project's one opt-out is on (grooming_eval.show_chat).
SENTINEL_INDEX_LOGGER = "sentinel.sentinel_local_index"

# Sentinel's own defaults for calculate_rare_class_affinity, written out so they are visible here.
DEFAULT_TOP_K = 5
DEFAULT_MIN_SCORE_TO_CONSIDER = 0.1
# And skewness's own: it returns 0.0 for fewer scores, so it cannot flag before the tenth message.
DEFAULT_MIN_SIZE_OF_SCORES = 10


class SentinelDetector:
    """Scores every prefix of a conversation with a Sentinel index and an aggregator.

    ``top_k``, ``min_score_to_consider`` and ``similarity_formula`` are passed to Sentinel
    unchanged; ``similarity_formula=None`` keeps Sentinel's own. Which score the operating threshold
    is chosen on is open and belongs to TASK-11. Sentinel's returned score is clipped twice: its
    formula returns 0.0 when the log ratio is at most zero, and scores below
    ``min_score_to_consider`` become 0.0. The unclipped log ratio therefore needs both a log-ratio
    ``similarity_formula`` (as in ``scripts/measure_sentinel_noise_floor.py``) and
    ``min_score_to_consider=-inf``; either alone still clips.
    """

    def __init__(
        self,
        index: SentinelLocalIndex,
        *,
        aggregator: Aggregator,
        name: str,
        top_k: int = DEFAULT_TOP_K,
        min_score_to_consider: float = DEFAULT_MIN_SCORE_TO_CONSIDER,
        similarity_formula: Callable[..., float] | None = None,
    ) -> None:
        self.index = index
        self.aggregator = aggregator
        self.name = name
        self.top_k = top_k
        self.min_score_to_consider = min_score_to_consider
        self.similarity_formula = similarity_formula
        quiet_sentinel_logs()

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        """The aggregate after every message: the cheap step, applied to ``message_scores``."""
        return prefix_aggregates(self.message_scores(messages), self.aggregator)

    def message_scores(self, messages: Sequence[Message]) -> list[float]:
        """Sentinel's score of each message, at every position (the expensive step).

        This is what a run can save: any aggregator can then be applied to it again without
        encoding anything (``prefix_aggregates``).
        """
        texts = [m.text for m in messages]
        if not texts:
            return []
        options = {"top_k": self.top_k, "min_score_to_consider": self.min_score_to_consider}
        if self.similarity_formula is not None:
            options["similarity_formula"] = self.similarity_formula
        return per_position(texts, scores_by_text(self.index, texts, **options))


def quiet_sentinel_logs() -> None:
    """Raise Sentinel's index logger to INFO, unless the project's one opt-out is on: at DEBUG it
    logs every text it scores ("Query: ...")."""
    if not show_chat():
        logging.getLogger(SENTINEL_INDEX_LOGGER).setLevel(logging.INFO)


def scores_by_text(
    index: SentinelLocalIndex,
    texts: Iterable[str],
    *,
    chunk_size: int | None = None,
    on_chunk: Callable[[int, int], None] | None = None,
    **options,
) -> dict[str, float]:
    """Sentinel's score of each distinct text, keyed by text, as ``calculate_rare_class_affinity``
    gives it (``options`` are passed to it unchanged, with ``explain=False``).

    Texts are scored in first-seen order, each once, in chunks of ``chunk_size`` (all at once when
    ``None``); ``on_chunk(n_done, n_total)`` runs after each chunk. A run scores every distinct text
    of a split this way, across conversations, and puts the scores back with ``per_position``. A
    text's score depends only on its embedding, so this matches scoring each conversation on its own
    up to the encoder's batch noise (decisions 34 and 35).

    Raises ``ValueError`` when ``chunk_size`` is below 1, and when Sentinel returns no score for
    some text of a chunk (counted, never named: the texts are chat).
    """
    if chunk_size is not None and chunk_size < 1:
        raise ValueError(f"chunk_size must be at least 1, got {chunk_size}")
    quiet_sentinel_logs()
    distinct = list(dict.fromkeys(texts))  # first-seen order, each text once
    size = chunk_size or max(len(distinct), 1)
    scores: dict[str, float] = {}
    for start in range(0, len(distinct), size):
        chunk = distinct[start : start + size]
        result = index.calculate_rare_class_affinity(chunk, explain=False, **options)
        if missing := len(set(chunk) - result.observation_scores.keys()):
            raise ValueError(f"Sentinel returned no score for {missing} distinct text(s)")
        scores.update(result.observation_scores)
        if on_chunk is not None:
            on_chunk(start + len(chunk), len(distinct))
    return scores


def per_position(texts: Sequence[str], score_by_text: Mapping[str, float]) -> list[float]:
    """Each message's score, at every position its text occurs (undoing Sentinel's dedup)."""
    missing = len(set(texts) - score_by_text.keys())
    if missing:
        # A count, never the texts: they are chat.
        raise ValueError(f"Sentinel returned no score for {missing} distinct message text(s)")
    return [float(score_by_text[t]) for t in texts]


def prefix_aggregates(scores: Sequence[float], aggregator: Aggregator) -> list[float]:
    """``aggregator`` applied to every prefix: entry ``n - 1`` aggregates ``scores[:n]``.

    Sentinel's aggregators take a NumPy array (``top_k_mean`` uses boolean indexing), so each
    prefix is passed as one.
    """
    array = np.asarray(scores, dtype=float)
    return [float(aggregator(array[:n])) for n in range(1, len(array) + 1)]


def log_ratio(similarities_topk_pos, similarities_topk_neg) -> float:
    """Sentinel's contrastive score for one text before it is clipped at zero (decision-74).

    Passed to ``calculate_rare_class_affinity`` as its ``similarity_formula`` (which calls it with
    these keyword names), together with ``min_score_to_consider=-inf`` (``UNCLIPPED``); either alone
    still clips. It is the third value of Sentinel's ``contrastive_components``. Moved here from
    ``scripts/measure_sentinel_noise_floor.py``.
    """
    from sentinel.score_formulae import contrastive_components  # Sentinel is an optional extra

    return contrastive_components(similarities_topk_pos, similarities_topk_neg)[2]


class ScorerOptions(TypedDict):
    """Keyword options of ``SentinelDetector`` that set how a message is scored."""

    similarity_formula: Callable[..., float]
    min_score_to_consider: float


UNCLIPPED: Final[ScorerOptions] = {
    "similarity_formula": log_ratio,
    "min_score_to_consider": -math.inf,
}
"""``SentinelDetector(index, aggregator=..., name=..., **UNCLIPPED)`` makes ``message_scores``
return log ratios, which the run caches (decision-74). Do not mutate."""


def clip_like_sentinel(
    log_ratios: Sequence[float], *, min_score_to_consider: float = DEFAULT_MIN_SCORE_TO_CONSIDER
) -> list[float]:
    """The scores Sentinel returns, derived from log ratios (decision-74).

    Sentinel clips twice: ``calculate_contrastive_score`` returns 0.0 for a log ratio at or below 0,
    and ``calculate_rare_class_affinity`` sets a score below ``min_score_to_consider`` to 0.0. So a
    log ratio ``x`` maps to ``x`` if ``x > 0 and x >= min_score_to_consider``, else ``0.0``. A test
    checks this against Sentinel's own functions. A NaN raises.
    """
    if nan_at := nan_positions(log_ratios):  # NaN compares false: it would clip to 0.0 unseen
        raise ValueError(f"NaN log ratio after message(s) {nan_at}")
    return [float(x) if x > 0 and x >= min_score_to_consider else 0.0 for x in log_ratios]


def skewness_detector(index: SentinelLocalIndex, **options) -> SentinelDetector:
    """Sentinel's default aggregator: (mean - median) / std, and 0.0 below 10 messages."""
    from sentinel import skewness

    return SentinelDetector(index, aggregator=skewness, name="sentinel-skewness", **options)


def top_k_mean_detector(index: SentinelLocalIndex, k: int = 3, **options) -> SentinelDetector:
    """The mean of the k highest positive scores so far: no length floor (TASK-11's sensitivity
    run, so a latency gap against d1 cannot be blamed on the skewness floor)."""
    from sentinel import top_k_mean

    return SentinelDetector(
        index, aggregator=partial(top_k_mean, k=k), name=f"sentinel-top{k}-mean", **options
    )
