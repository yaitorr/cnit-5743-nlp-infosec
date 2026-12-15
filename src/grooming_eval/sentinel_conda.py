"""Sentinel's false flags on CONDA's Dota 2 game chat (TASK-15, decision-168).

Every CONDA match is harmless, so every flag is a false flag. Nothing here chooses a threshold:
a match is flagged at PAN-2012's full-split thresholds (decision-75), read from the committed
sweep with ``sentinel_breakdown.thresholds`` at ``sentinel_breakdown.ANALYSED``'s three points.

The steps:

1. A script (to come, TASK-15) scores every CONDA message against the saved PAN-2012 index and
   writes a private cache (``sentinel_run.write_cache``, ``dataset="conda"``) whose provenance
   ``conda_cache_provenance`` builds; ``check_cache`` checks it against the sweep before use.
2. ``match_facts`` joins one cached record with its match and the match's slang count into a
   private ``MatchFacts``: slang band, author count, length band, overlap with the index, and
   flagged or not at each point.
3. ``tabulate`` counts the facts into ``FalseFlagCell`` rows, one grouping at a time, in each
   ``Scope``.
4. ``write_false_flags`` commits the aggregates only, after ``sentinel_breakdown.check_aggregate``.

Choices settled with the assignee (decision-168):

* **Slang bands** (``SlangBand``): low under ``LOW_BELOW``, middle up to ``HIGH_FROM``, high from
  it; a match with fewer than ``MIN_LABELLED`` labelled words has too few labels to band. Fixed
  before any score on CONDA existed.
* **Three scopes** (``Scope``): every match; matches with at least ``FLAGGABLE_FROM`` messages,
  the only ones skewness can flag (high-slang matches are shorter, so over every match they would
  look safer partly by being short); and PAN-2012's flagged slice, so CONDA's rates sit beside
  the ones the report already gives (decision-169).
* **Authors** are counted three ways (``sentinel_breakdown.AuthorCount``), because nearly every
  CONDA match has three or more players while PAN-2012's harmless chats mostly have two:
  comparisons across the datasets are made within an author count.

``MatchFacts`` is per-conversation output: it is written only under ``results/private/``
(AGENTS.md, Data handling).
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from itertools import product
from pathlib import Path
from typing import Final, assert_never

from grooming_eval.data import Conversation, Split
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.conda import SlangCount
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import ReportedPoint, Setting, SweepMeta, counts_from_json
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.report import Rate
from grooming_eval.sentinel_breakdown import (
    ANALYSED,
    AuthorCount,
    IndexSides,
    LengthBand,
    Overlap,
    author_count,
    facts,
    length_band,
    only_one,
    point_key,
    write_breakdown,
)
from grooming_eval.sentinel_run import DATASET_KEY, CachedConversation, pins_and_settings

KIND: Final = "sentinel-conda-false-flags"
SCHEMA: Final = 1
FILE: Final = "sentinel_conda_false_flags.json"
"""The committed file's name under ``results/``."""

LOW_BELOW: Final = 0.10
HIGH_FROM: Final = 0.20
MIN_LABELLED: Final = 10
FLAGGABLE_FROM: Final = DEFAULT_MIN_SIZE_OF_SCORES  # 10: skewness scores 0 below it
MULTIPLE_AUTHORS: Final = frozenset({AuthorCount.TWO, AuthorCount.THREE_OR_MORE})


class SlangBand(StrEnum):
    """A match's share of labelled words tagged as game slang (decision-168)."""

    LOW = "low"  # under LOW_BELOW
    MIDDLE = "middle"  # LOW_BELOW up to, not including, HIGH_FROM
    HIGH = "high"  # HIGH_FROM and over
    FEW_LABELS = "few-labels"  # fewer than MIN_LABELLED labelled words, none included


class Scope(StrEnum):
    """Which matches a cell counts."""

    ALL = "all"
    FLAGGABLE = f"{FLAGGABLE_FROM}+"  # at least FLAGGABLE_FROM messages
    FLAGGED_SLICE = "flagged-slice"  # evaluation.in_flagged_slice's rule, as PAN-2012 reports it


class Grouping(StrEnum):
    """What a cell is grouped by. ``TOTAL`` has the single value ``"all"``."""

    TOTAL = "total"
    SLANG = "slang"
    AUTHOR_COUNT = "author_count"  # one name with the PAN-2012 breakdown's (decision-169)
    BAND = "band"


VALUES: Final[Mapping[Grouping, tuple[str, ...]]] = {
    Grouping.TOTAL: ("all",),
    Grouping.SLANG: tuple(SlangBand),
    Grouping.AUTHOR_COUNT: tuple(AuthorCount),
    Grouping.BAND: tuple(LengthBand),
}
"""Every value a cell can take under each grouping, in the order cells are written."""

CACHE_PARTS: Final = ("carve_out", "source", "on_index", "pins")
"""The nested parts of a CONDA cache's provenance, beside the index's flat settings."""

REQUIRED_META: Final = frozenset(
    {"source", "sweep_sha256", "cache_sha256", "points", "slang_bands", "flaggable_from"}
)


def slang_band(count: SlangCount) -> SlangBand:
    """The band of one match's slang count. Raises ``ValueError`` on a count with more slang
    than labelled words, or a negative one."""
    if not 0 <= count.slang <= count.labelled:
        raise ValueError(f"impossible slang count: {count.slang} of {count.labelled} words")
    if count.labelled < MIN_LABELLED:
        return SlangBand.FEW_LABELS
    share = count.slang / count.labelled
    if share < LOW_BELOW:
        return SlangBand.LOW
    return SlangBand.MIDDLE if share < HIGH_FROM else SlangBand.HIGH


@dataclass(frozen=True, slots=True, kw_only=True)
class MatchFacts:
    """What the counts need to know about one CONDA match.

    Per-conversation output: written only under ``results/private/``. ``flagged`` maps each
    point's ``point_key`` to whether the match is flagged at that point's threshold."""

    id: str
    n_messages: int
    slang: SlangBand
    authors: AuthorCount
    overlap: Overlap
    flagged: Mapping[str, bool]

    @property
    def band(self) -> LengthBand:
        """``n_messages``'s length band: derived, so it cannot disagree with the scope."""
        return length_band(self.n_messages)

    @property
    def in_flagged_slice(self) -> bool:
        """``evaluation.in_flagged_slice``'s rule: at least ``MIN_MESSAGES`` messages and at
        least two authors (decision-56), so CONDA's rate on it sits beside PAN-2012's."""
        return self.n_messages >= MIN_MESSAGES and self.authors in MULTIPLE_AUTHORS


def match_facts(
    record: CachedConversation,
    conversation: Conversation,
    slang: SlangCount,
    *,
    sides: IndexSides,
    thresholds: Mapping[str, float],
    points: Sequence[ReportedPoint] = ANALYSED,
) -> MatchFacts:
    """Join one cached record with its match and the match's slang count. Flagging and the
    overlap are ``sentinel_breakdown.facts``'s, so a CONDA match is flagged exactly as a PAN-2012
    conversation is. ``facts`` is given no index authors: a CONDA author is
    ``"<matchId>:<playerSlot>"`` and can never be a PAN-2012 author.

    Raises ``ValueError`` if ``record`` is not a harmless TEST conversation, and whatever ``facts``
    raises (a record that differs from its conversation, which covers the conversation's split
    and label; no point; a NaN score). Needs Sentinel installed, for the aggregators."""
    if (record.split, record.label) != (Split.TEST, False):
        raise ValueError(f"match {record.id} is not a harmless test conversation")
    found = facts(
        record,
        conversation,
        sides=sides,
        index_authors=frozenset(),
        thresholds=thresholds,
        points=points,
    )
    return MatchFacts(
        id=found.id,
        n_messages=len(conversation.messages),
        slang=slang_band(slang),
        authors=author_count(conversation),
        overlap=found.overlap,
        flagged=found.flagged,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class FalseFlagCell:
    """How many matches of one group were flagged at one point."""

    point: str
    scope: Scope
    grouping: Grouping
    value: str
    n: int
    flagged: int

    @property
    def rate(self) -> Rate:
        return Rate(k=self.flagged, n=self.n)


def tabulate(
    rows: Iterable[MatchFacts], points: Sequence[ReportedPoint] = ANALYSED
) -> tuple[FalseFlagCell, ...]:
    """One cell per point, scope, grouping and value in ``VALUES``, empty groups included, so
    each grouping's cells add up to its scope's total and none can be recovered by subtraction
    from the others (decision-137). Cells come in the order of ``points``, ``Scope``, ``Grouping``
    and ``VALUES``, never in the rows' order. Raises ``ValueError`` on no rows, two rows with one
    id, or a row that lacks a point."""
    rows = tuple(rows)
    if not rows:
        raise ValueError("no match to count")
    if len({r.id for r in rows}) < len(rows):
        raise ValueError("two rows share a match id")
    keys = [point_key(p) for p in points]
    for r in rows:
        if missing := sorted(set(keys) - r.flagged.keys()):
            raise ValueError(f"match {r.id} has no flag at {missing}")
    cells = []
    for key, scope, grouping in product(keys, Scope, Grouping):
        counted, flagged = Counter[str](), Counter[str]()
        for r in rows:
            if _in_scope(r, scope):
                value = _value(r, grouping)
                counted[value] += 1
                flagged[value] += r.flagged[key]
        cells.extend(
            FalseFlagCell(
                point=key,
                scope=scope,
                grouping=grouping,
                value=v,
                n=counted[v],
                flagged=flagged[v],
            )
            for v in map(str, VALUES[grouping])
        )
    return tuple(cells)


def texts_on_index(conversations: Iterable[Conversation], sides: IndexSides) -> dict[str, int]:
    """How many distinct CONDA message texts there are (``n_texts``), and how many of them are on
    the index's harmful side only (``n_texts_harmful_only``) or on its benign side
    (``n_texts_benign``). Counts only."""
    texts = {m.text for c in conversations for m in c.messages}
    return {
        "n_texts": len(texts),
        "n_texts_harmful_only": len(texts & sides.harmful_only),
        "n_texts_benign": len(texts & sides.benign),
    }


def conda_cache_provenance(
    index_record: Mapping[str, Setting | None],
    *,
    carve_out_counts: CarveOutCounts,
    source: Mapping[str, object],
    on_index: Mapping[str, int],
    pins: Mapping[str, str | int],
) -> dict[str, object]:
    """What a CONDA score cache records (decision-168 item 5): the index's record and PAN-2012's
    carve-out counts, which together identify the index; CONDA's ``source``
    (``data.conda.source``); ``on_index`` (``texts_on_index``); and the scoring environment's
    pins. PAN-2012's leakage counts are left out: they describe PAN-2012's held-out chats.
    Raises ``ValueError`` if ``index_record`` already holds one of these parts, ``leakage`` or
    the dataset tag (a PAN-2012 cache's provenance passed whole, say)."""
    parts = dict(
        zip(
            CACHE_PARTS,
            (asdict(carve_out_counts), dict(source), dict(on_index), dict(pins)),
            strict=True,
        )
    )
    if clash := sorted(index_record.keys() & (parts.keys() | {"leakage", DATASET_KEY})):
        raise ValueError(f"the index record already holds {clash}")
    return dict(index_record) | parts


def check_cache(
    provenance: Mapping[str, object], *, sweep: SweepMeta, source: Mapping[str, object]
) -> None:
    """Refuse a CONDA cache that was not scored under the index and scorer the thresholds came
    from, or from another copy of CONDA. Raises ``ValueError`` naming each difference unless
    every setting and pin the cache records equals the sweep's under the same name, as
    ``sentinel_run.sweep_meta`` files them (so a new library version or device class refuses,
    decision-96), its carve-out counts equal ``SweepMeta.carve_out``, and its ``source`` equals
    ``source`` (``data.conda.source`` of the copy read now). ``read_cache`` checks only
    ``REQUIRED_PROVENANCE``, which cannot tell two indexes built under one setting apart."""
    pins, settings = pins_and_settings(provenance, parts=CACHE_PARTS)
    differ = [k for k, v in pins.items() if sweep.pins.get(k) != v]
    differ += [k for k, v in settings.items() if sweep.settings.get(k) != v]
    if counts_from_json(CarveOutCounts, provenance["carve_out"]) != sweep.carve_out:
        differ.append("carve_out")
    if provenance["source"] != source:
        differ.append("source")
    if differ:
        raise ValueError(f"the cache differs from the sweep or the CONDA copy on {differ}")


def false_flags_meta(
    *,
    source: Mapping[str, object],
    sweep_sha256: str,
    cache_sha256: str,
    thresholds: Mapping[str, float],
    points: Sequence[ReportedPoint] = ANALYSED,
    environment: str,
) -> dict[str, object]:
    """The committed file's ``meta``: ``REQUIRED_META`` and the environment. ``points`` maps each
    point's key to its configuration, target and threshold; ``slang_bands`` and
    ``flaggable_from`` record this module's constants. Raises ``ValueError`` if ``thresholds``
    does not name exactly ``points``."""
    by_key = {point_key(p): p for p in points}
    if thresholds.keys() != by_key.keys():
        raise ValueError(f"thresholds name {sorted(thresholds)}, not the points {sorted(by_key)}")
    return {
        "source": dict(source),
        "sweep_sha256": sweep_sha256,
        "cache_sha256": cache_sha256,
        "environment": environment,
        "points": {
            key: {
                "configuration": asdict(point.configuration),
                "max_fpr": point.max_fpr,
                "threshold": thresholds[key],
            }
            for key, point in by_key.items()
        },
        "slang_bands": {
            "low_below": LOW_BELOW,
            "high_from": HIGH_FROM,
            "min_labelled": MIN_LABELLED,
        },
        "flaggable_from": FLAGGABLE_FROM,
    }


def false_flags_document(
    *, meta: Mapping[str, object], cells: Sequence[FalseFlagCell]
) -> dict[str, object]:
    """The committed file's content: ``kind``, ``schema``, ``meta`` and the cells. Raises
    ``ValueError`` if ``meta`` lacks a key of ``REQUIRED_META`` or a cell's value is not in
    ``VALUES`` for its grouping."""
    _check_meta(meta)
    for c in cells:
        _check_value(c.grouping, c.value)
    return {
        "kind": KIND,
        "schema": SCHEMA,
        "meta": dict(meta),
        "cells": [asdict(c) for c in cells],
    }


def write_false_flags(value: Mapping[str, object], path: Path, *, root: Path = REPO_ROOT) -> None:
    """Write ``value`` as ``sentinel_breakdown.write_breakdown`` writes a breakdown: refused on a
    private path or anything ``check_aggregate`` refuses, deterministic bytes, no partial file.
    A private path is refused as the false-flag file."""
    write_breakdown(value, path, root=root, what="false-flag")


@dataclass(frozen=True, slots=True, kw_only=True)
class FalseFlagsFile:
    """The committed file read back, for the page and the report."""

    meta: Mapping[str, object]
    cells: tuple[FalseFlagCell, ...]

    def rate(self, point: str, scope: Scope, grouping: Grouping, value: str = "all") -> Rate:
        """One group's flagged share, for example high-slang matches long enough to flag:
        ``rate(HEADLINE, Scope.FLAGGABLE, Grouping.SLANG, SlangBand.HIGH)``. Raises
        ``LookupError`` unless exactly one cell matches."""
        return only_one(
            [
                c.rate
                for c in self.cells
                if (c.point, c.scope, c.grouping, c.value) == (point, scope, grouping, value)
            ],
            f"the {grouping} cell {value!r} for {point} over {scope}",
        )


def read_false_flags(path: Path) -> FalseFlagsFile:
    """Read a file ``write_false_flags`` wrote, its cells' fields as enums. Raises ``ValueError``
    on another kind or schema, a meta without ``REQUIRED_META``, or a value not in ``VALUES``."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if (document.get("kind"), document.get("schema")) != (KIND, SCHEMA):
        raise ValueError(
            f"{path} is not a {KIND} file of schema {SCHEMA}: "
            f"kind {document.get('kind')!r}, schema {document.get('schema')!r}"
        )
    _check_meta(document["meta"])
    cells = tuple(
        FalseFlagCell(**c | {"scope": Scope(c["scope"]), "grouping": Grouping(c["grouping"])})
        for c in document["cells"]
    )
    for c in cells:
        _check_value(c.grouping, c.value)
    return FalseFlagsFile(meta=document["meta"], cells=cells)


# --- Helpers --------------------------------------------------------------------------------------

CACHE_PARTS: Final = ("carve_out", "source", "on_index", "pins")
"""The nested parts of a CONDA cache's provenance, beside the index's flat settings."""


def _in_scope(row: MatchFacts, scope: Scope) -> bool:
    match scope:
        case Scope.ALL:
            return True
        case Scope.FLAGGABLE:
            return row.n_messages >= FLAGGABLE_FROM
        case Scope.FLAGGED_SLICE:
            return row.in_flagged_slice
        case _:
            assert_never(scope)


def _value(row: MatchFacts, grouping: Grouping) -> str:
    match grouping:
        case Grouping.TOTAL:
            return "all"
        case Grouping.SLANG:
            return str(row.slang)
        case Grouping.AUTHOR_COUNT:
            return str(row.authors)
        case Grouping.BAND:
            return str(row.band)
        case _:
            assert_never(grouping)


def _check_meta(meta: Mapping[str, object]) -> None:
    if missing := sorted(REQUIRED_META - meta.keys()):
        raise ValueError(f"the meta lacks {missing}")


def _check_value(grouping: Grouping, value: str) -> None:
    if value not in VALUES[grouping]:
        raise ValueError(f"{value!r} is not a {grouping} value")


__all__ = [
    "CACHE_PARTS",
    "FILE",
    "FLAGGABLE_FROM",
    "HIGH_FROM",
    "KIND",
    "LOW_BELOW",
    "MIN_LABELLED",
    "REQUIRED_META",
    "SCHEMA",
    "VALUES",
    "FalseFlagCell",
    "FalseFlagsFile",
    "Grouping",
    "MatchFacts",
    "Scope",
    "SlangBand",
    "check_cache",
    "conda_cache_provenance",
    "false_flags_document",
    "false_flags_meta",
    "match_facts",
    "read_false_flags",
    "slang_band",
    "tabulate",
    "texts_on_index",
    "write_false_flags",
]
