"""What a Sentinel run needs besides the detector: index texts, configurations, the score cache.

Pure functions, testable without Sentinel installed (TASK-11):

* ``index_texts`` picks the texts of each side of the index (decision-71).
* ``CachedConversation`` and ``write_cache`` / ``read_cache``: each conversation's per-message log
  ratios, the expensive step, saved once under ``results/private/`` with a provenance header
  (decision-74), through the shared ``private_io.write_records`` / ``read_records``.
* ``SentinelConfiguration`` binds a configuration's labels to its score transform and aggregator,
  and ``scored`` turns a cached conversation into the harness's ``ScoredConversation`` for it, so
  every configuration is evaluated from one scoring pass.
"""

import math
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from grooming_eval.data import Conversation, Split, only
from grooming_eval.detectors.sentinel import Aggregator, prefix_aggregates
from grooming_eval.evaluation import Configuration
from grooming_eval.harness import ScoredConversation
from grooming_eval.private_io import REPO_ROOT, read_records, write_records
from grooming_eval.scores import nan_positions

ScoreTransform = Callable[[Sequence[float]], list[float]]
"""Maps one conversation's per-message log ratios to the scores an aggregator sees.

Applied once to the whole conversation, so it must be element-wise: a message's score may depend on
that message's log ratio only, or a later message would leak into an earlier prefix. Both
transforms TASK-11 uses (``clip_like_sentinel`` and the identity) are."""

CACHE_KIND = "sentinel-log-ratios"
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
    harmful = frozenset(harmful_authors)
    positive: dict[str, None] = {}  # dicts as ordered sets: update keeps first occurrences first
    negative: dict[str, None] = {}
    for conversation in only(Split.TRAIN, conversations):
        if conversation.label:
            positive.update(
                dict.fromkeys(m.text for m in conversation.messages if m.author in harmful)
            )
        else:
            negative.update(dict.fromkeys(m.text for m in conversation.messages))
    return IndexTexts(positive=tuple(positive), negative=tuple(negative))


@dataclass(frozen=True, slots=True, kw_only=True)
class SentinelConfiguration:
    """One scoring setting: its labels, and the functions that produce what the labels say."""

    configuration: Configuration
    transform: ScoreTransform
    aggregator: Aggregator


@dataclass(frozen=True, slots=True, kw_only=True)
class CachedConversation:
    """One conversation's per-message log ratios and what the metrics need (no text, no authors).

    ``first_suspicious`` is the lowest annotated ``Message.index`` (1-based), for TASK-28. ``None``
    means no annotated message, which in PAN-2012 covers both an unannotated split (train) and an
    annotated chat with none flagged; ``split`` tells them apart there.
    Per-conversation output: written only under ``results/private/``.
    """

    id: str
    split: Split
    label: bool
    has_multiple_authors: bool
    first_suspicious: int | None
    log_ratios: tuple[float, ...]


def write_cache(
    records: Iterable[CachedConversation],
    path: Path,
    *,
    provenance: Mapping[str, object],
    root: Path = REPO_ROOT,
) -> int:
    """Write the cache with ``private_io.write_records`` (kind ``CACHE_KIND``, ``CACHE_SCHEMA``);
    return how many records. ``provenance`` records the encoder revision, Sentinel commit,
    ``top_k``, index ratio and seed, and the carve-out salt. A NaN raises, naming the conversation.
    Infinite log ratios are written as the strings ``"inf"`` and ``"-inf"`` (JSON has none)."""
    return write_records(
        map(_to_json, records),
        path,
        kind=CACHE_KIND,
        schema=CACHE_SCHEMA,
        provenance=provenance,
        root=root,
    )


@contextmanager
def read_cache(path: Path) -> Iterator[tuple[Mapping[str, object], Iterator[CachedConversation]]]:
    """``with read_cache(p) as (provenance, records):``. The file closes when the block ends, even
    if the records were not all read. Raises on another kind of file or an unknown schema."""
    with read_records(path, kind=CACHE_KIND, schema=CACHE_SCHEMA) as (provenance, rows):
        yield provenance, map(_from_json, rows)


def scored(record: CachedConversation, setting: SentinelConfiguration) -> ScoredConversation:
    """The harness record for one configuration: ``setting.aggregator`` over every prefix of
    ``setting.transform(record.log_ratios)``."""
    scores = prefix_aggregates(setting.transform(record.log_ratios), setting.aggregator)
    return ScoredConversation(
        id=record.id,
        split=record.split,
        label=record.label,
        has_multiple_authors=record.has_multiple_authors,
        scores=tuple(scores),
    )


def _to_json(record: CachedConversation) -> dict[str, object]:
    if nan_at := nan_positions(record.log_ratios):
        raise ValueError(f"conversation {record.id}: NaN log ratio after message(s) {nan_at}")
    # str(inf) is "inf" and str(-inf) is "-inf", which float() reads back.
    ratios = [x if math.isfinite(x) else str(x) for x in record.log_ratios]
    return asdict(record) | {"log_ratios": ratios}


def _from_json(value: dict) -> CachedConversation:
    return CachedConversation(
        id=value["id"],
        split=Split(value["split"]),
        label=value["label"],
        has_multiple_authors=value["has_multiple_authors"],
        first_suspicious=value["first_suspicious"],
        log_ratios=tuple(map(float, value["log_ratios"])),
    )
