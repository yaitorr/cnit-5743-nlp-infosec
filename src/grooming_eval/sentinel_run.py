"""What a Sentinel run needs besides the detector: index texts, configurations, the score cache.

Pure functions, testable without Sentinel installed (TASK-11):

* ``index_texts`` picks the texts of each side of the index (decision-71).
* ``CachedConversation`` and ``write_cache`` / ``read_cache``: each conversation's per-message log
  ratios, the expensive step, saved once under ``results/private/`` with a provenance header
  (decision-74).
* ``SentinelConfiguration`` binds a configuration's labels to its score transform and aggregator,
  and ``scored`` turns a cached conversation into the harness's ``ScoredConversation`` for it, so
  every configuration is evaluated from one scoring pass.
"""

from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from grooming_eval.data import Conversation, Split
from grooming_eval.detectors.sentinel import Aggregator
from grooming_eval.evaluation import Configuration
from grooming_eval.harness import ScoredConversation

ScoreTransform = Callable[[Sequence[float]], list[float]]
"""Maps one conversation's per-message log ratios to the scores an aggregator sees."""

CACHE_SCHEMA = 1


@dataclass(frozen=True, slots=True, kw_only=True)
class IndexTexts:
    """The texts of each side of a Sentinel index, before Sentinel downsamples the negatives."""

    positive: tuple[str, ...]
    negative: tuple[str, ...]

    def __repr__(self) -> str:  # counts only: the texts are chat
        return f"IndexTexts(positive={len(self.positive)}, negative={len(self.negative)})"


def index_texts(
    conversations: Iterable[Conversation], harmful_authors: Collection[str]
) -> IndexTexts:
    """Harmful side: messages by ``harmful_authors`` in positive conversations. Benign side: every
    message of negative conversations (decision-71).

    Other messages of positive conversations (the decoys') go to neither side. Input is wrapped in
    ``only(Split.TRAIN, ...)``, so a validation or test conversation raises. Each side holds each
    distinct text once, in first-occurrence order; a text may be on both sides.
    """
    raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class SentinelConfiguration:
    """One scoring setting: its labels, and the functions that produce what the labels say."""

    configuration: Configuration
    transform: ScoreTransform
    aggregator: Aggregator


@dataclass(frozen=True, slots=True, kw_only=True)
class CachedConversation:
    """One conversation's per-message log ratios and what the metrics need (no text, no authors).

    ``first_suspicious`` is the first annotated message index (test only; ``None`` when there is
    none), for TASK-28. Per-conversation output: written only under ``results/private/``.
    """

    id: str
    split: Split
    label: bool
    has_multiple_authors: bool
    first_suspicious: int | None
    log_ratios: tuple[float, ...]


def write_cache(
    records: Iterable[CachedConversation], path: Path, *, provenance: Mapping[str, object]
) -> int:
    """Write a header line (``CACHE_SCHEMA`` and ``provenance``: encoder revision, Sentinel commit,
    ``top_k``, index ratio and seed, carve-out salt) then one gzipped JSON line per record; return
    how many records. ``path`` must pass ``private_path``. Infinite log ratios are written as the
    strings ``"inf"`` and ``"-inf"`` (JSON has no infinity)."""
    raise NotImplementedError


@contextmanager
def read_cache(path: Path) -> Iterator[tuple[Mapping[str, object], Iterator[CachedConversation]]]:
    """``with read_cache(p) as (provenance, records):``. The file closes when the block ends, even
    if the records were not all read. Raises on an unknown schema."""
    raise NotImplementedError


def scored(record: CachedConversation, setting: SentinelConfiguration) -> ScoredConversation:
    """The harness record for one configuration: ``setting.aggregator`` over every prefix of
    ``setting.transform(record.log_ratios)``."""
    raise NotImplementedError
