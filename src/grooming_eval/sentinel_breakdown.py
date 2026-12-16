"""Sentinel's catches and misses broken down by verbatim overlap with its index, length and
authors, and why its false-positive rates move from validation to test (TASK-38).

Nothing is rescored. A breakdown reads three things:

* TASK-11's cache (``sentinel_run.read_cache``): each conversation's per-message log ratios.
* The committed sweep (``evaluation.read_sweep``): each operating point's threshold and confusion
  counts.
* The index's texts, rebuilt from the data without encoding (``sentinel_run.index_inputs``).

The steps:

1. ``facts`` joins one cached record with its conversation into a private ``ConversationFacts``:
   overlap, length band, one author or several, shared authors, and flagged or not at each
   analysed point.
2. ``tabulate`` counts the facts into ``Cell`` rows, two dimensions at most.
3. ``reconcile`` refuses a table whose totals differ from the sweep's confusion counts.
4. ``write_breakdown`` commits the aggregates only, after ``check_aggregate``.

Choices settled with the assignee:

* **Overlap** (``Overlap``, decision-135) means a message whose exact text is on the index's
  harmful side and not on its benign side, so it can only push the score up. A message on the
  benign side, or on both sides, is counted separately as context, because decision-103 keeps
  every distinct benign text and stock lines put almost every conversation there.
* **Length bands** (``LengthBand``, decision-138) are 0, 1-5, 6-9, 10-49 and 50+, with edges
  taken from the code: ``MIN_MESSAGES``, skewness's 10-message floor and ``PREFIX_CAP``; 0 holds
  the conversations the loader's cleaning leaves empty. Skewness scores 0 below 10 messages, so
  the three short bands cannot be flagged by a skewness configuration at any positive
  threshold.
* **Analysed points** (``ANALYSED``, decision-142): the two reported points and unclipped
  skewness at 5%, which has the largest validation-to-test gap.
* **Recall holds** (``RecallWithoutOverlap.holds``, decision-139) when, in every band skewness
  can flag with positives of both kinds, each rate lies inside the other's Wilson interval.
* **The gap by mix** (``GapByMix``, decision-140) reweights test's harmless chats to
  validation's band mix and reports an unclamped share explained.
* **A known author** (``shares_index_author``, decision-141): any author of the chat also wrote
  a conversation on the index side, harmful or benign. Validation shares no author with the
  index (decision-72), so the test cells by it are reported side by side with validation's
  rate, not reweighted.
* **Author count** (``AuthorCount``, decision-169): 0, 1, 2 or 3+ distinct authors, beside
  the one-or-several ``authors`` dimension, so PAN-2012's harmless chats can be set beside
  CONDA's matches, which almost all have three or more players (TASK-15).
* **Cells** (decision-137) are cross-tabs of at most two dimensions, and every count is
  committed. A hidden small cell could be recovered by subtraction from totals that must
  reconcile, so coarse cells protect better than suppression does.

``ConversationFacts`` is per-conversation output: it is written only under ``results/private/``
(AGENTS.md, Data handling).
"""

from __future__ import annotations

import json
import math
from bisect import bisect_right
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from functools import cache
from itertools import product
from pathlib import Path
from typing import Final

from grooming_eval.data import Conversation, Split
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.eval_subset import PREFIX_CAP
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    Configuration,
    ReportedPoint,
    Slice,
    SweepFile,
    in_flagged_slice,
)
from grooming_eval.harness import first_flag
from grooming_eval.private_io import REPO_ROOT, is_private, replacing
from grooming_eval.report import Rate
from grooming_eval.sentinel_run import (
    CLIPPED_SKEWNESS,
    REPORTED,
    CachedConversation,
    IndexTexts,
    SentinelConfiguration,
    configurations,
    scored,
)

BREAKDOWN_KIND: Final = "sentinel-breakdown"
BREAKDOWN_SCHEMA: Final = 2  # 2 adds author_count (decision-169)
BREAKDOWN_FILE: Final = "sentinel_pan2012_breakdown.json"
"""The committed breakdown's file name under ``results/``."""

UNCLIPPED_SKEWNESS: Final = Configuration(
    detector="sentinel", score="unclipped", aggregator="skewness"
)
ANALYSED: Final = (*REPORTED, ReportedPoint(configuration=UNCLIPPED_SKEWNESS, max_fpr=0.05))
"""The headline points (clipped skewness at 5% and 1%), plus unclipped skewness at 5%: the
configuration whose test false-positive rate is about twice its validation rate (AC #3)."""

BAND_EDGES: Final = (1, MIN_MESSAGES, DEFAULT_MIN_SIZE_OF_SCORES, PREFIX_CAP)  # 1, 6, 10, 50


class Overlap(StrEnum):
    """A conversation's verbatim overlap with the index, from strongest to none. A conversation
    takes the first value any of its messages earns."""

    HARMFUL = "harmful"  # some message is on the harmful side and not on the benign side
    BENIGN = "benign"  # no such message, but some message is on the benign side (or both sides)
    NONE = "none"  # no message is in the index


class LengthBand(StrEnum):
    """Message count bands, with edges at ``BAND_EDGES``."""

    EMPTY = "0"  # no message left after the loader's cleaning (decision-138)
    UNDER_SLICE = "1-5"  # below the flagged slice's minimum
    UNDER_FLOOR = "6-9"  # in reach of the slice, but under skewness's 10-message floor
    MEDIUM = "10-49"
    LONG = "50+"  # at or beyond the comparison subset's prefix cap


class AuthorCount(StrEnum):
    """How many distinct authors wrote a conversation's messages (TASK-15). Two and three or more
    are kept apart because CONDA's matches almost all have three or more players and PAN-2012's
    harmless chats mostly two, so a comparison between them is made within one count."""

    NONE = "0"  # no message left after the loader's cleaning
    ONE = "1"
    TWO = "2"
    THREE_OR_MORE = "3+"


def author_count(conversation: Conversation) -> AuthorCount:
    """The count of ``conversation``'s distinct ``Message.author`` values."""
    return tuple(AuthorCount)[min(len({m.author for m in conversation.messages}), 3)]


CANNOT_FLAG: Final = frozenset({LengthBand.EMPTY, LengthBand.UNDER_SLICE, LengthBand.UNDER_FLOOR})
"""Bands a skewness configuration cannot flag at a positive threshold, by construction."""


class Dimension(StrEnum):
    """What a cell is grouped by."""

    OVERLAP = "overlap"
    BAND = "band"
    AUTHORS = "authors"  # "one" or "several"
    AUTHOR_COUNT = "author_count"  # AuthorCount's values, as CONDA's counts give them
    SHARES_INDEX_AUTHOR = "shares_index_author"  # "yes" or "no"


CROSS_TABS: Final[tuple[tuple[Dimension, ...], ...]] = (
    (Dimension.OVERLAP,),  # AC #1
    (Dimension.BAND,),  # AC #1; AC #3 by mix
    (Dimension.AUTHORS,),  # AC #1
    (Dimension.OVERLAP, Dimension.BAND),  # AC #2, overlap compared within bands
    (Dimension.SHARES_INDEX_AUTHOR,),  # AC #3 by shared authors (test only)
    (Dimension.AUTHOR_COUNT,),  # TASK-15: PAN-2012 beside CONDA within an author count
    (Dimension.AUTHOR_COUNT, Dimension.BAND),  # ... and within a length band (decision-169)
)


@dataclass(frozen=True, slots=True)
class IndexSides:
    """The index's texts as two lookup sets: harmful-only, and everything on the benign side."""

    harmful_only: frozenset[str]
    benign: frozenset[str]

    def __repr__(self) -> str:  # counts only: the texts are chat
        return f"IndexSides(harmful_only={len(self.harmful_only)}, benign={len(self.benign)})"


@dataclass(frozen=True, slots=True, kw_only=True)
class ConversationFacts:
    """What the breakdown needs to know about one validation or test conversation.

    Per-conversation output: written only under ``results/private/``. ``flagged`` maps each
    point's ``point_key`` to whether the conversation is flagged at that point's threshold."""

    id: str
    split: Split
    label: bool
    in_flagged_slice: bool
    band: LengthBand
    multiple_authors: bool
    authors: AuthorCount
    overlap: Overlap
    shares_index_author: bool
    flagged: Mapping[str, bool]


@dataclass(frozen=True, slots=True, kw_only=True)
class Cell:
    """How many conversations of one group were flagged at one point. ``group`` maps each of
    the cross-tab's dimensions to its value, for example
    ``{"overlap": "none", "band": "10-49"}``."""

    point: str
    split: Split
    slice: Slice
    label: bool
    group: Mapping[Dimension, str]
    n: int
    flagged: int

    @property
    def rate(self) -> Rate:
        return Rate(k=self.flagged, n=self.n)


def point_key(point: ReportedPoint) -> str:
    """A stable name for a point, for example ``"clipped-skewness@0.05"``."""
    configuration = point.configuration
    return f"{configuration.score}-{configuration.aggregator}@{point.max_fpr}"


HEADLINE: Final = point_key(REPORTED[0])
"""The headline point, ``"clipped-skewness@0.05"``: the page's charts show it (decision-76)."""


def length_band(n_messages: int) -> LengthBand:
    """The band of a conversation with ``n_messages`` messages. Raises ``ValueError`` below 0."""
    if n_messages < 0:
        raise ValueError(f"a message count cannot be negative, got {n_messages}")
    return tuple(LengthBand)[bisect_right(BAND_EDGES, n_messages)]


def index_sides(texts: IndexTexts) -> IndexSides:
    """Harmful-only texts (on the positive side and not the negative side), and the benign side."""
    benign = frozenset(texts.negative)
    return IndexSides(harmful_only=frozenset(texts.positive) - benign, benign=benign)


def overlap_of(message_texts: Iterable[str], sides: IndexSides) -> Overlap:
    """The strongest overlap any of ``message_texts`` earns (``Overlap``), by exact match."""
    overlap = Overlap.NONE
    for text in message_texts:
        if text in sides.harmful_only:
            return Overlap.HARMFUL
        if text in sides.benign:
            overlap = Overlap.BENIGN
    return overlap


def thresholds(sweep: SweepFile, points: Sequence[ReportedPoint] = ANALYSED) -> dict[str, float]:
    """Each point's threshold from the sweep's rows. A point's threshold is the same on both
    slices and at every anchor (decision-75); raises ``ValueError`` if the rows disagree."""
    found = {}
    for point in points:
        key = point_key(point)
        values = {
            row.threshold
            for row in sweep.rows
            if row.configuration == point.configuration and row.max_fpr == point.max_fpr
        }
        if not values:
            raise LookupError(f"the sweep holds no row for {key}")
        if len(values) > 1:
            raise ValueError(f"{key}: the sweep's rows disagree on its threshold ({values})")
        (found[key],) = values
    return found


def facts(
    record: CachedConversation,
    conversation: Conversation,
    *,
    sides: IndexSides,
    index_authors: frozenset[str],
    thresholds: Mapping[str, float],
    points: Sequence[ReportedPoint] = ANALYSED,
) -> ConversationFacts:
    """Join one cached record with its conversation. A conversation is flagged at a point when
    ``harness.first_flag`` finds a prefix at or above its threshold, over every prefix (never
    capped at the sweep's 150-message curve limit), as the sweep's rows count it.

    Raises ``ValueError`` if ``record`` and ``conversation`` differ in id, split, label, message
    count or ``has_multiple_authors``, and (through ``first_flag``) if a score is NaN, which an
    infinite log ratio makes of skewness; TASK-11's cache holds no infinite log ratio. The flagged
    slice is ``evaluation.in_flagged_slice``'s rule. Needs Sentinel installed, for the
    aggregators."""
    if (record.id, record.split, record.label) != (
        conversation.id,
        conversation.split,
        conversation.label,
    ):
        raise ValueError(f"record {record.id} does not match conversation {conversation.id}")
    if len(record.log_ratios) != len(conversation.messages):
        raise ValueError(f"record {record.id} does not match its conversation's message count")
    if record.has_multiple_authors != conversation.has_multiple_authors:
        raise ValueError(f"record {record.id} does not match its conversation's authors")
    if not points:
        raise ValueError("facts needs at least one point to flag at")
    by_configuration = _settings()
    scored_at = {p: scored(record, by_configuration[p.configuration]) for p in points}
    flagged = {
        point_key(p): first_flag(s.scores, thresholds[point_key(p)]) is not None
        for p, s in scored_at.items()
    }
    # The slice depends on length and authors only, the same under every configuration.
    in_slice = in_flagged_slice(next(iter(scored_at.values())))
    return ConversationFacts(
        id=record.id,
        split=record.split,
        label=record.label,
        in_flagged_slice=in_slice,
        band=length_band(len(record.log_ratios)),
        multiple_authors=record.has_multiple_authors,
        authors=author_count(conversation),
        overlap=overlap_of((m.text for m in conversation.messages), sides),
        shares_index_author=any(m.author in index_authors for m in conversation.messages),
        flagged=flagged,
    )


def tabulate(
    rows: Iterable[ConversationFacts], points: Sequence[ReportedPoint] = ANALYSED
) -> list[Cell]:
    """Count ``rows`` into one ``Cell`` per point, split (validation, test), slice, label and
    value of each cross-tab in ``CROSS_TABS``; the shared-author cross-tab is counted on test
    only, as validation shares no author with the index (decision-72). Empty groups are kept with
    ``n == 0``, so every table has the same rows on every run. Cells come in one fixed order
    (points as given, then split, slice, label, cross-tab and values in declaration order), never
    in data order. Raises ``ValueError`` on a train row or a repeated id."""
    rows = list(rows)
    if bad := {r.split for r in rows} - set(SPLITS):
        raise ValueError(f"only validation and test rows are tabulated, got {sorted(bad)}")
    if len({r.id for r in rows}) != len(rows):
        raise ValueError("a conversation appears more than once")
    keys = [point_key(p) for p in points]
    n: Counter[tuple] = Counter()
    flagged: Counter[tuple] = Counter()
    for row in rows:
        slices = [Slice.FULL, Slice.FLAGGED] if row.in_flagged_slice else [Slice.FULL]
        for slice_, tab in product(slices, _tabs(row.split)):
            group = tuple(_value(row, d) for d in tab)
            n[row.split, slice_, row.label, tab, group] += 1
            for key in keys:
                flagged[key, row.split, slice_, row.label, tab, group] += row.flagged[key]
    return [
        Cell(
            point=key,
            split=split,
            slice=slice_,
            label=label,
            group=dict(zip(tab, group, strict=True)),
            n=n[split, slice_, label, tab, group],
            flagged=flagged[key, split, slice_, label, tab, group],
        )
        for key in keys
        for split in SPLITS
        for slice_ in Slice
        for label in (False, True)
        for tab in _tabs(split)
        for group in product(*(VALUES[d] for d in tab))
    ]


def reconcile(cells: Sequence[Cell], sweep: SweepFile) -> None:
    """Raise ``ValueError``, naming the point and slice, unless for every point and slice the
    test cells of each single-dimension cross-tab give the sweep row's ``tp``, ``fp``, ``fn`` and
    ``tn``, and the validation negatives its ``validation_n_flagged`` of
    ``validation_n_negatives``. Every anchor's row is checked."""
    present = {c.point for c in cells}
    covered = set()
    for row in sweep.rows:
        key = point_key(ReportedPoint(configuration=row.configuration, max_fpr=row.max_fpr))
        if key not in present:
            continue
        covered.add(key)
        want = {
            "tp": row.tp,
            "fn": row.fn,
            "fp": row.fp,
            "tn": row.tn,
            "validation_n_flagged": row.validation_n_flagged,
            "validation_n_negatives": row.validation_n_negatives,
        }
        for tab in (t for t in CROSS_TABS if len(t) == 1):
            got = _confusion(cells, key, row.slice, tab)
            if tab[0] is Dimension.SHARES_INDEX_AUTHOR:  # not counted on validation
                got = {k: v for k, v in got.items() if not k.startswith("validation")}
            if differ := {k: (v, want[k]) for k, v in got.items() if v != want[k]}:
                raise ValueError(
                    f"{key} on the {row.slice} slice, by {tab[0]}: cells give {differ} "
                    "(cells, sweep)"
                )
    if missing := present - covered:
        raise ValueError(f"the sweep holds no row for {sorted(missing)}")


@dataclass(frozen=True, slots=True, kw_only=True)
class RecallWithoutOverlap:
    """AC #2 at one point and slice. ``caught_without`` counts the caught positives with no
    harmful-only overlap among all caught positives. ``by_band`` maps each band Sentinel can flag
    to recall on positives without overlap and with it (benign or both-sides overlap counts as
    without, decision-135). ``holds`` is True when, in every such band with positives of both
    kinds, each rate lies inside the other's Wilson 95% interval, and ``None`` when no band has
    both. The rule is stated before the run, and TASK-37 owns the interval method."""

    point: str
    slice: Slice
    caught_without: Rate
    by_band: Mapping[LengthBand, tuple[Rate, Rate]]
    holds: bool | None


@dataclass(frozen=True, slots=True, kw_only=True)
class GapByMix:
    """AC #3 at one point and slice: the validation and test false-positive rates, and test's
    rate reweighted to validation's band mix (direct standardisation). ``explained`` is the
    share of the validation-to-test gap the band mix accounts for,
    ``(test_at_validation_mix - test) / (validation - test)``, or ``None`` with no gap; it is not
    clamped, so a mix that widens the gap shows as negative.
    ``share_flaggable`` gives each split's share of negatives in bands skewness can flag (10+),
    which explains part of the gap by construction."""

    point: str
    slice: Slice
    validation: Rate
    test: Rate
    test_at_validation_mix: float
    explained: float | None
    share_flaggable: Mapping[Split, Rate]


def recall_without_overlap(
    cells: Sequence[Cell], point: str, slice_: Slice
) -> RecallWithoutOverlap:
    """AC #2 from the test positives' overlap-by-band cells."""
    tab = (Dimension.OVERLAP, Dimension.BAND)
    chosen = _select(cells, point, Split.TEST, slice_, True, tab)
    without: dict[LengthBand, Rate] = {}
    with_: dict[LengthBand, Rate] = {}
    for band in LengthBand:
        hits = [c for c in chosen if c.group[Dimension.BAND] == band]
        without[band] = _sum(c for c in hits if c.group[Dimension.OVERLAP] != Overlap.HARMFUL)
        with_[band] = _sum(c for c in hits if c.group[Dimension.OVERLAP] == Overlap.HARMFUL)
    caught_without = sum(r.k for r in without.values())
    caught = caught_without + sum(r.k for r in with_.values())
    by_band = {b: (without[b], with_[b]) for b in LengthBand if b not in CANNOT_FLAG}
    compared = [(a, b) for a, b in by_band.values() if a.n and b.n]
    holds = all(_inside(a, b) and _inside(b, a) for a, b in compared) if compared else None
    return RecallWithoutOverlap(
        point=point,
        slice=slice_,
        caught_without=Rate(k=caught_without, n=caught),
        by_band=by_band,
        holds=holds,
    )


def gap_by_mix(cells: Sequence[Cell], point: str, slice_: Slice) -> GapByMix:
    """AC #3's mix explanation from the negatives' band cells on validation and test. Raises
    ``ValueError`` when validation has no negatives, or a band holding validation negatives holds
    no test negatives (its test rate is unknown)."""
    tab = (Dimension.BAND,)
    bands = {
        split: {
            LengthBand(c.group[Dimension.BAND]): c.rate
            for c in _select(cells, point, split, slice_, False, tab)
        }
        for split in SPLITS
    }
    validation = _sum_rates(bands[Split.VALIDATION].values())
    test = _sum_rates(bands[Split.TEST].values())
    if not validation.n:
        raise ValueError(f"{point} on the {slice_} slice: validation has no negatives")
    test_at_validation_mix = 0.0
    for band, rate in bands[Split.VALIDATION].items():
        if not rate.n:
            continue
        test_rate = bands[Split.TEST][band]
        if not test_rate.n:
            raise ValueError(
                f"{point} on the {slice_} slice: band {band} holds validation negatives "
                "but no test negatives"
            )
        test_at_validation_mix += rate.n / validation.n * test_rate.k / test_rate.n
    no_gap = validation.k * test.n == test.k * validation.n
    explained = (
        None
        if no_gap
        else (test_at_validation_mix - test.k / test.n)
        / (validation.k / validation.n - test.k / test.n)
    )
    share_flaggable = {
        split: Rate(
            k=sum(r.n for b, r in bands[split].items() if b not in CANNOT_FLAG),
            n=sum(r.n for r in bands[split].values()),
        )
        for split in SPLITS
    }
    return GapByMix(
        point=point,
        slice=slice_,
        validation=validation,
        test=test,
        test_at_validation_mix=test_at_validation_mix,
        explained=explained,
        share_flaggable=share_flaggable,
    )


DENIED_KEY_PARTS: Final = frozenset(
    {"id", "ids", "author", "authors", "text", "texts", "conversation", "conversations"}
)
NUMBER_LIST_KEYS: Final = frozenset({"band_edges"})


def breakdown_document(
    *,
    meta: Mapping[str, object],
    cells: Sequence[Cell],
    recall: Sequence[RecallWithoutOverlap],
    gaps: Sequence[GapByMix],
    points: Sequence[ReportedPoint] = ANALYSED,
) -> dict[str, object]:
    """The committed file's content as JSON-ready values: ``kind``, ``schema``, ``meta``, the
    points analysed, and the cells, AC #2 and AC #3 results, each a list of mappings. A ``Rate``
    is written as ``{"k", "n"}``; enum values as their strings."""
    keys = {c.point for c in cells}
    return {
        "kind": BREAKDOWN_KIND,
        "schema": BREAKDOWN_SCHEMA,
        "meta": dict(meta),
        "points": [
            {
                "point": point_key(p),
                "configuration": asdict(p.configuration),
                "max_fpr": p.max_fpr,
            }
            for p in points
            if point_key(p) in keys
        ],
        "cells": [
            {
                "point": c.point,
                "split": str(c.split),
                "slice": str(c.slice),
                "label": c.label,
                "group": {str(d): v for d, v in c.group.items()},
                "n": c.n,
                "flagged": c.flagged,
            }
            for c in cells
        ],
        "recall_without_overlap": [
            {
                "point": r.point,
                "slice": str(r.slice),
                "caught_without": _rate_json(r.caught_without),
                "by_band": [
                    {"band": str(b), "without": _rate_json(a), "with": _rate_json(w)}
                    for b, (a, w) in r.by_band.items()
                ],
                "holds": r.holds,
            }
            for r in recall
        ],
        "gap_by_mix": [
            {
                "point": g.point,
                "slice": str(g.slice),
                "validation": _rate_json(g.validation),
                "test": _rate_json(g.test),
                "test_at_validation_mix": g.test_at_validation_mix,
                "explained": g.explained,
                "share_flaggable": {str(k): _rate_json(v) for k, v in g.share_flaggable.items()},
            }
            for g in gaps
        ],
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class BreakdownFile:
    """A committed breakdown read back (``read_breakdown``): the counterpart of the sweep's
    ``SweepFile``, so the page and the figures look results up here instead of in the JSON."""

    meta: Mapping[str, object]
    points: Mapping[str, ReportedPoint]
    cells: tuple[Cell, ...]
    recall: tuple[RecallWithoutOverlap, ...]
    gaps: tuple[GapByMix, ...]

    def rate(self, point: str, split: Split, slice_: Slice, label: bool, **group: str) -> Rate:
        """The flagged share of one group, for example harmless test chats by new authors:
        ``rate(HEADLINE, Split.TEST, Slice.FLAGGED, False, shares_index_author="no")``."""
        return only_one(
            [
                c.rate
                for c in self.cells
                if (c.point, c.split, c.slice, c.label) == (point, split, slice_, label)
                and c.group == group
            ],
            f"{split} cell {group} for {point} on the {slice_} slice, label {label}",
        )

    def recall_at(self, point: str, slice_: Slice) -> RecallWithoutOverlap:
        return only_one(
            [r for r in self.recall if (r.point, r.slice) == (point, slice_)],
            f"recall without overlap for {point} on the {slice_} slice",
        )

    def gap_at(self, point: str, slice_: Slice) -> GapByMix:
        return only_one(
            [g for g in self.gaps if (g.point, g.slice) == (point, slice_)],
            f"false-positive gap for {point} on the {slice_} slice",
        )


def read_breakdown(path: Path) -> BreakdownFile:
    """Read a file ``write_breakdown`` wrote. Raises ``ValueError`` if it is not a breakdown of
    this schema."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if (document.get("kind"), document.get("schema")) != (BREAKDOWN_KIND, BREAKDOWN_SCHEMA):
        raise ValueError(
            f"{path} is not a {BREAKDOWN_KIND} file of schema {BREAKDOWN_SCHEMA}: "
            f"kind {document.get('kind')!r}, schema {document.get('schema')!r}"
        )
    return BreakdownFile(
        meta=document["meta"],
        points={
            p["point"]: ReportedPoint(
                configuration=Configuration(**p["configuration"]), max_fpr=p["max_fpr"]
            )
            for p in document["points"]
        },
        cells=tuple(
            Cell(
                point=c["point"],
                split=Split(c["split"]),
                slice=Slice(c["slice"]),
                label=c["label"],
                group={Dimension(d): v for d, v in c["group"].items()},
                n=c["n"],
                flagged=c["flagged"],
            )
            for c in document["cells"]
        ),
        recall=tuple(
            RecallWithoutOverlap(
                point=r["point"],
                slice=Slice(r["slice"]),
                caught_without=_rate_from(r["caught_without"]),
                by_band={
                    LengthBand(b["band"]): (_rate_from(b["without"]), _rate_from(b["with"]))
                    for b in r["by_band"]
                },
                holds=r["holds"],
            )
            for r in document["recall_without_overlap"]
        ),
        gaps=tuple(
            GapByMix(
                point=g["point"],
                slice=Slice(g["slice"]),
                validation=_rate_from(g["validation"]),
                test=_rate_from(g["test"]),
                test_at_validation_mix=g["test_at_validation_mix"],
                explained=g["explained"],
                share_flaggable={Split(k): _rate_from(v) for k, v in g["share_flaggable"].items()},
            )
            for g in document["gap_by_mix"]
        ),
    )


def check_aggregate(value: object) -> None:
    """Raise ``ValueError`` if a value meant for a committed file could carry per-conversation
    data. Walking every mapping and list:

    * a key is refused if any ``_``-separated part of it is in ``DENIED_KEY_PARTS``, unless it is
      a count (starts with ``n_`` and holds an int), or a key of a cell's ``group``, which must be
      a ``Dimension`` value;
    * a list may hold mappings, or numbers only under a key in ``NUMBER_LIST_KEYS``; a list of
      strings, booleans or lists, and any other number list, is refused (it could be ids, lines
      or scores in dataset order);
    * only JSON types are allowed: mappings with string keys, lists, strings, finite numbers,
      booleans and ``None``."""
    _check(value, key=None, in_group=False)


def write_breakdown(
    value: Mapping[str, object], path: Path, *, root: Path = REPO_ROOT, what: str = "breakdown"
) -> None:
    """Write ``value`` as indented JSON with sorted keys and a trailing newline, so the same
    value gives the same bytes. Refuses a path ``private_io.is_private`` marks
    (``results/private/`` or ``artifacts/`` under ``root``, symlinks followed), naming the file
    as ``what``, and anything ``check_aggregate`` refuses, before writing anything; written
    through ``private_io.replacing``, so a failure leaves no file. ``sentinel_conda`` writes its
    committed file through here too."""
    if is_private(path, root=root):
        raise ValueError(f"{path} is private; the {what} file is committed")
    check_aggregate(value)
    text = json.dumps(value, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with replacing(path) as partial:
        partial.write_text(text + "\n", encoding="utf-8")


# --- Helpers --------------------------------------------------------------------------------------

SPLITS: Final = (Split.VALIDATION, Split.TEST)
VALUES: Final[Mapping[Dimension, tuple[str, ...]]] = {
    Dimension.OVERLAP: tuple(Overlap),
    Dimension.BAND: tuple(LengthBand),
    Dimension.AUTHORS: ("one", "several"),
    Dimension.AUTHOR_COUNT: tuple(AuthorCount),
    Dimension.SHARES_INDEX_AUTHOR: ("yes", "no"),
}


@cache
def _settings() -> dict[Configuration, SentinelConfiguration]:
    return {s.configuration: s for s in configurations()}


def _tabs(split: Split) -> tuple[tuple[Dimension, ...], ...]:
    if split is Split.TEST:
        return CROSS_TABS
    return tuple(t for t in CROSS_TABS if Dimension.SHARES_INDEX_AUTHOR not in t)


def _value(row: ConversationFacts, dimension: Dimension) -> str:
    match dimension:
        case Dimension.OVERLAP:
            return row.overlap
        case Dimension.BAND:
            return row.band
        case Dimension.AUTHORS:
            return "several" if row.multiple_authors else "one"
        case Dimension.AUTHOR_COUNT:
            return row.authors
        case Dimension.SHARES_INDEX_AUTHOR:
            return "yes" if row.shares_index_author else "no"


def _select(
    cells: Sequence[Cell],
    point: str,
    split: Split,
    slice_: Slice,
    label: bool,
    tab: tuple[Dimension, ...],
) -> list[Cell]:
    chosen = [
        c
        for c in cells
        if (c.point, c.split, c.slice, c.label) == (point, split, slice_, label)
        and tuple(c.group) == tab
    ]
    if not chosen:
        raise ValueError(f"no {split} cells for {point} on the {slice_} slice by {tab}")
    return chosen


def _sum(cells: Iterable[Cell]) -> Rate:
    return _sum_rates(c.rate for c in cells)


def _sum_rates(rates: Iterable[Rate]) -> Rate:
    rates = list(rates)
    return Rate(k=sum(r.k for r in rates), n=sum(r.n for r in rates))


def _confusion(
    cells: Sequence[Cell], point: str, slice_: Slice, tab: tuple[Dimension, ...]
) -> dict[str, int]:
    positives = _sum(_select(cells, point, Split.TEST, slice_, True, tab))
    negatives = _sum(_select(cells, point, Split.TEST, slice_, False, tab))
    counts = {
        "tp": positives.k,
        "fn": positives.n - positives.k,
        "fp": negatives.k,
        "tn": negatives.n - negatives.k,
    }
    if Dimension.SHARES_INDEX_AUTHOR not in tab:
        validation = _sum(_select(cells, point, Split.VALIDATION, slice_, False, tab))
        counts |= {
            "validation_n_flagged": validation.k,
            "validation_n_negatives": validation.n,
        }
    return counts


def _inside(rate: Rate, other: Rate) -> bool:
    """Whether ``rate``'s value lies inside ``other``'s Wilson 95% interval (bounds included)."""
    low, high = other.wilson()
    return low <= rate.k / rate.n <= high


def _rate_json(rate: Rate) -> dict[str, int]:
    return {"k": rate.k, "n": rate.n}


def _rate_from(value: Mapping[str, int]) -> Rate:
    return Rate(k=value["k"], n=value["n"])


def only_one[T](found: list[T], what: str) -> T:
    """``found``'s one item; raises ``LookupError`` if it holds none or several."""
    if len(found) != 1:
        raise LookupError(f"expected one {what}, found {len(found)}")
    return found[0]


def _check(value: object, *, key: str | None, in_group: bool) -> None:
    if isinstance(value, Mapping):
        for k, item in value.items():
            if not isinstance(k, str):
                raise ValueError(f"a key must be a string, got {k!r}")
            if in_group:
                if k not in Dimension or not isinstance(item, str):
                    raise ValueError(f"group key {k!r} is not a dimension with a string value")
                continue
            count = k.startswith("n_") and type(item) is int
            if DENIED_KEY_PARTS.intersection(k.split("_")) and not count:
                raise ValueError(f"key {k!r} could name a conversation, author or text")
            _check(item, key=k, in_group=k == "group")
    elif isinstance(value, list):
        if all(isinstance(item, Mapping) for item in value):
            for item in value:
                _check(item, key=key, in_group=False)
        elif key in NUMBER_LIST_KEYS and all(_is_number(item) for item in value):
            pass
        else:
            raise ValueError(f"list under {key!r} may hold only mappings")
    elif value is None or isinstance(value, str | bool):
        pass
    elif _is_number(value):
        pass
    else:
        raise ValueError(f"{type(value).__name__} under {key!r} is not a finite JSON value")


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


__all__ = [
    "ANALYSED",
    "BAND_EDGES",
    "BREAKDOWN_FILE",
    "BREAKDOWN_KIND",
    "BREAKDOWN_SCHEMA",
    "CANNOT_FLAG",
    "CLIPPED_SKEWNESS",
    "CROSS_TABS",
    "DENIED_KEY_PARTS",
    "HEADLINE",
    "NUMBER_LIST_KEYS",
    "UNCLIPPED_SKEWNESS",
    "AuthorCount",
    "BreakdownFile",
    "Cell",
    "ConversationFacts",
    "Dimension",
    "GapByMix",
    "IndexSides",
    "LengthBand",
    "Overlap",
    "RecallWithoutOverlap",
    "author_count",
    "breakdown_document",
    "check_aggregate",
    "facts",
    "gap_by_mix",
    "index_sides",
    "length_band",
    "only_one",
    "overlap_of",
    "point_key",
    "read_breakdown",
    "recall_without_overlap",
    "reconcile",
    "tabulate",
    "thresholds",
    "write_breakdown",
]
