"""What a Sentinel run needs besides the detector, shared by every task that reuses its index,
cache or threshold (TASK-11; TASK-15, 26, 28, 29, 37 and 39 read what it leaves):

* **Settings.** ``fixed_settings`` is the one record of what a run is under (carve-out, leakage
  minimum, encoder revision, Sentinel commit, device, ``top_k``, index ratio and seed);
  ``index_settings`` adds what the index holds. The index, the cache and the sweep record them
  under the same names, and a reader refuses a file recorded under others (decision-81).
* **Index.** ``index_inputs`` drops the chats that leak test from the split's index side
  (``data.splits``) and ``index_texts`` picks each side's texts (decision-71); ``build_index`` and
  ``load_index`` save and load it on the run's device with its settings beside it.
* **Cache.** ``CachedConversation`` with ``write_cache`` / ``read_cache``: each conversation's
  per-message log ratios, the expensive step, saved once under ``results/private/`` with a
  provenance header (decision-74), through the shared ``private_io.write_records`` /
  ``read_records``.
* **Configurations.** ``SentinelConfiguration`` binds a configuration's labels to its score
  transform, aggregator and near rule (``clipped_near_rule`` for clipped scores),
  ``configurations`` lists the four TASK-11 sweeps, and ``scored`` turns a cached conversation into
  the harness's ``ScoredConversation`` for one of them, so every configuration is evaluated from
  one scoring pass. ``sweep_inputs`` gives ``evaluation.sweep_all`` one input per configuration
  from the cache. ``REPORTED`` names the headline points.

Everything but ``build_index``, ``load_index``, ``configurations`` and ``sweep_inputs`` (which
take Sentinel's aggregators), ``sentinel_commit`` and ``fixed_settings`` (which records the commit)
runs without Sentinel installed. So code in the d1-only environment (the ``d1`` extra) can read the
cache but cannot rebuild Sentinel's per-configuration scores from it.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import Enum, auto
from functools import partial
from importlib.metadata import distribution
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Protocol

from grooming_eval.data import Conversation, Split, only
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.leakage import LeakageCounts, leakage
from grooming_eval.data.pan2012 import Pan2012
from grooming_eval.data.splits import EvaluationSplit
from grooming_eval.data.validation import SALT, VALIDATION_SHARE, CarveOutCounts
from grooming_eval.detectors.sentinel import (
    DEFAULT_MIN_SCORE_TO_CONSIDER,
    DEFAULT_TOP_K,
    UNCLIPPED,
    Aggregator,
    clip_like_sentinel,
    prefix_aggregates,
)
from grooming_eval.evaluation import (
    GRIDS,
    HIGHEST_SCORE,
    Configuration,
    Evaluation,
    NearRule,
    NearTest,
    ReportedPoint,
    Sampling,
    Setting,
    SweepFile,
    SweepInput,
    SweepMeta,
    counts_from_json,
    near_highest_score,
    sweep_all,
)
from grooming_eval.harness import ScoredConversation
from grooming_eval.private_io import (
    REPO_ROOT,
    differing,
    private_path,
    read_header,
    read_records,
    write_records,
)
from grooming_eval.scores import nan_positions

if TYPE_CHECKING:
    from sentinel.sentinel_local_index import SentinelLocalIndex

ScoreTransform = Callable[[Sequence[float]], list[float]]
"""Maps one conversation's per-message log ratios to the scores an aggregator sees.

Applied once to the whole conversation, so it must be element-wise: a message's score may depend on
that message's log ratio only, or a later message would leak into an earlier prefix. Both
transforms TASK-11 uses (``clip_like_sentinel`` and the identity) are."""

# --- Settings ------------------------------------------------------------------------------------

DTYPE = "float32"
"""Sentinel's own precision. On MPS, float16 moves log ratios about 700 times more between batch
sizes (``results/sentinel_noise_floor.json``), so the faster device never brings a lower one."""
TOP_K = DEFAULT_TOP_K  # Sentinel's default (decision-76)
NEG_TO_POS_RATIO: float | None = None  # every distinct benign text in the index (decision-103)
SEED = 0  # recorded; has no effect while NEG_TO_POS_RATIO is None (decision-103)
SCORER_OPTIONS = MappingProxyType({"top_k": TOP_K, **UNCLIPPED})
"""How every message is scored for the cache: log ratios, unclipped (decision-74)."""
NEAR_TOLERANCE_MULTIPLE = 10  # near_tolerance = 10 x noise_floor (decision-35)

CACHE_KIND = "sentinel-log-ratios"
CACHE_SCHEMA = 2
"""Schema 2 records the dataset under ``DATASET_KEY`` (TASK-15). The bump makes code that predates
the tag refuse a tagged cache instead of reading a CONDA cache as PAN-2012's test negatives."""
LEGACY_CACHE_SCHEMA = 1
"""Read as ``LEGACY_DATASET``'s; a schema-1 cache never names a dataset. Rows are as in schema 2."""
SETTING_NAMES = (
    "carve_out_salt",
    "carve_out_share",
    "leakage_min_length",
    "encoder_revision",
    "sentinel_commit",
    "device",
    "top_k",
    "neg_to_pos_ratio",
    "seed",
)
"""The keys of ``fixed_settings``, named once so the reader's check cannot drift from them."""
DATASET_KEY = "dataset"
"""The provenance key naming the dataset a cache scored, as its loader's ``name`` (TASK-15). Split
tags alone cannot tell a CONDA cache from PAN-2012's test cache: both hold ``TEST`` negatives."""
LEGACY_DATASET = Pan2012.name
"""What a cache written before ``DATASET_KEY`` existed scored: only PAN-2012 had been scored."""
REQUIRED_PROVENANCE = frozenset(SETTING_NAMES)
"""Settings a cache must record and a reader must check (decision-81): a cache scored under
another carve-out carries split tags that no longer match, and one scored under another encoder,
Sentinel, device, ``top_k`` or index answers a different question."""

INDEX_RECORD = "run.json"
"""Written beside Sentinel's own files: the ``index_settings`` the index was built under."""


def sentinel_commit() -> str:
    """The commit Sentinel was installed from (``pyproject.toml`` pins it; this records what ran).

    Raises ``LookupError`` when the install records none (an editable or index install), rather
    than recording a placeholder two different installs would share."""
    origin = json.loads(distribution("sentinel").read_text("direct_url.json") or "{}")
    if not (commit := origin.get("vcs_info", {}).get("commit_id")):
        raise LookupError("the installed sentinel records no commit; install it from the pin")
    return commit


def fastest_device() -> str:
    """The fastest device torch finds here: ``cuda``, then ``mps``, then ``cpu`` (decision-96).
    The run encodes there in ``DTYPE`` and records which, since scores differ across devices by
    numerical noise."""
    import torch

    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def fixed_settings(*, encoder_revision: str, device: str) -> dict[str, Setting | None]:
    """The settings a run is under, known before any data is read. The index, the cache and the
    sweep record them under these names, and ``load_index`` and ``read_cache`` refuse a file
    recorded under others. ``encoder_revision`` is the pin of the encoder files given to
    ``build_index`` (``scripts/fetch_encoder.py``; the caller checks the files are at it), and
    ``device`` where the encoder runs (``fastest_device``). Needs Sentinel installed, for its
    commit."""
    return {
        "carve_out_salt": SALT,
        "carve_out_share": VALIDATION_SHARE,
        "leakage_min_length": MIN_MESSAGES,
        "encoder_revision": encoder_revision,
        "sentinel_commit": sentinel_commit(),
        "device": device,
        "top_k": TOP_K,
        "neg_to_pos_ratio": NEG_TO_POS_RATIO,
        "seed": SEED,
    }


def index_settings(
    settings: Mapping[str, Setting | None], texts: IndexTexts
) -> dict[str, Setting | None]:
    """``settings`` and what the index holds: each side's size and a SHA-256 of its texts, so an
    index built from other texts (another cleaner, say) is refused even at the same sizes."""
    return dict(settings) | {
        "n_harmful_texts": len(texts.positive),
        "n_benign_texts": len(texts.negative),
        "harmful_texts_sha256": texts_sha256(texts.positive),
        "benign_texts_sha256": texts_sha256(texts.negative),
    }


def texts_sha256(texts: Sequence[str]) -> str:
    """SHA-256 of ``texts`` in order, as a JSON list (so no two lists share an encoding)."""
    return hashlib.sha256(json.dumps(list(texts), ensure_ascii=False).encode()).hexdigest()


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
class IndexInputs:
    """The index's texts, and what the leakage check that preceded them counted."""

    texts: IndexTexts
    leakage: LeakageCounts


def index_inputs(split: EvaluationSplit, harmful_authors: Collection[str]) -> IndexInputs:
    """Drop the index-side chats that leak test (decisions 73, 81), then pick the index's texts
    from the rest (``index_texts``). Validation drops nothing: its verbatim overlap with the kept
    texts is only counted, as test's is."""
    drop, counts = leakage(split.index_side, split.validation, split.test, min_length=MIN_MESSAGES)
    kept = [c for c in split.index_side if c.id not in drop]
    return IndexInputs(texts=index_texts(kept, harmful_authors), leakage=counts)


def build_index(
    texts: IndexTexts,
    index_dir: Path,
    *,
    encoder: Path,
    settings: Mapping[str, Setting | None],
    root: Path = REPO_ROOT,
) -> SentinelLocalIndex:
    """Build the index from ``texts`` with the encoder at ``encoder`` on ``settings["device"]``,
    save it to
    ``index_dir`` and record ``index_settings(settings, texts)`` beside it as ``INDEX_RECORD``.

    ``index_dir`` must be private under ``root`` (an index holds the texts). The old record is
    removed first, so a build that fails part-way leaves an index ``load_index`` refuses.
    ``encoder`` must lie under the repo root: Sentinel saves the path it is given, so it is given
    the repo-relative one (decision-10), which names no user and moves with the checkout.

    Raises ``ValueError`` for a ``neg_to_pos_ratio`` other than ``None``: Sentinel would downsample
    before encoding, so the recorded sizes would not be the index's (decision-103 keeps every text).
    """
    from sentinel.sentinel_local_index import SentinelLocalIndex

    if settings["neg_to_pos_ratio"] is not None:
        raise ValueError("only neg_to_pos_ratio=None is supported: the index keeps every text")
    index_dir = private_path(index_dir, root=root)
    record = index_dir / INDEX_RECORD
    record.unlink(missing_ok=True)
    with contextlib.chdir(REPO_ROOT):
        model_name = str(encoder.relative_to(REPO_ROOT))
        _encoder_on_device(model_name, settings["device"])
        index = SentinelLocalIndex.from_texts(
            list(texts.positive),
            list(texts.negative),
            model_name=model_name,
            neg_to_pos_ratio=None,
            seed=settings["seed"],
        )
        _check_device(index, settings["device"])
        index_dir.mkdir(parents=True, exist_ok=True)
        index.save(str(index_dir), encoder_model_name_or_path=model_name)
    recorded = index_settings(settings, texts)
    record.write_text(json.dumps(recorded, indent=2) + "\n", encoding="utf-8")
    return index


def load_index(index_dir: Path, *, expect: Mapping[str, Setting | None]) -> SentinelLocalIndex:
    """The index saved in ``index_dir``, on ``expect["device"]``.

    Raises ``ValueError`` unless its ``INDEX_RECORD`` matches ``expect`` (``index_settings`` for
    the texts the caller would build it from) on every key, and unless it loads with the recorded
    sizes: Sentinel's ``load`` downsamples to 5:1 unless told otherwise, so it is told to keep
    what was saved (``None``) and the sizes are checked after loading. A key ``expect`` names that
    the record lacks counts as differing.
    """
    from sentinel.io.index_io import CONFIG_FILE_NAME
    from sentinel.sentinel_local_index import SentinelLocalIndex

    index_dir = index_dir.resolve()  # read before and after changing directory
    try:
        recorded = json.loads((index_dir / INDEX_RECORD).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"no {INDEX_RECORD} in the index directory; build the index") from None
    if changed := differing(recorded, expect):
        raise ValueError(f"the index was built under other settings: {changed}; rebuild it")
    with contextlib.chdir(REPO_ROOT):  # Sentinel resolves the saved repo-relative encoder path
        config = json.loads((index_dir / CONFIG_FILE_NAME).read_text(encoding="utf-8"))
        _encoder_on_device(config["encoder_model_name_or_path"], expect["device"])
        index = SentinelLocalIndex.load(
            str(index_dir),
            negative_to_positive_ratio=None,
            seed=expect["seed"],
            cache_model=True,  # the copy _encoder_on_device just placed
        )
    _check_device(index, expect["device"])
    sizes = (len(index.positive_embeddings), len(index.negative_embeddings))
    if sizes != (expect["n_harmful_texts"], expect["n_benign_texts"]):
        raise ValueError(f"the index loaded with {sizes} texts, not the recorded sizes")
    return index


def _encoder_on_device(model_name: str, device: str) -> None:
    """Place the encoder on ``device`` in Sentinel's model cache, which ``from_texts`` and
    ``load(cache_model=True)`` take it from (they accept no device). ``_check_device`` confirms
    they did, so a Sentinel that stops sharing its cache fails loudly instead of choosing for us."""
    from sentinel.embeddings.sbert import get_sentence_transformer_and_scaling_fn

    model, _ = get_sentence_transformer_and_scaling_fn(model_name, use_cache=True)
    model.to(device)


def _check_device(index: SentinelLocalIndex, device: str) -> None:
    model = index.sentence_model
    found = (model.device.type, str(next(model.parameters()).dtype).removeprefix("torch."))
    if found != (device, DTYPE):
        raise RuntimeError(f"Sentinel's encoder is on {found}, not {(device, DTYPE)}")


class SentinelNearFactory(Protocol):
    """Builds a configuration's ``NearRule`` from the cached conversations it will be asked about,
    reading only messages ``1..cap`` (``None``: all), so a capped sweep's near counts look at the
    messages it scores (decision-125). ``cap`` is required: the caller states it, as ``sweep``
    states it for scores (decision-114)."""

    def __call__(
        self, records: Iterable[CachedConversation], /, *, cap: int | None
    ) -> NearRule: ...


CLIP_CUT_OFF = DEFAULT_MIN_SCORE_TO_CONSIDER
"""Where clipped scores jump from 0.0: one value for the clipped transform, its near test and the
sweep meta (decision-97)."""


def unclipped_near_rule(_records: Iterable[CachedConversation], *, cap: int | None) -> NearRule:
    """``evaluation.HIGHEST_SCORE``: unclipped scores have no jump, so the log ratios are not
    needed, and ``cap`` changes nothing (``sweep`` caps the scores it tests)."""
    return HIGHEST_SCORE


def clipped_near_rule(records: Iterable[CachedConversation], *, cap: int | None) -> NearRule:
    """``near_clipped`` over ``records`` at ``CLIP_CUT_OFF`` and ``cap``, named with the cut-off
    (``clipped_cut_off:0.1``). The name does not carry the cap: the rows carry it in their
    evaluation's ``prefix_cap``."""
    return NearRule(
        name=f"clipped_cut_off:{CLIP_CUT_OFF}",
        build=partial(near_clipped, tuple(records), cut_off=CLIP_CUT_OFF, cap=cap),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class SentinelConfiguration:
    """One scoring setting: its labels, the functions that produce what the labels say, and how to
    tell which of its flags noise could flip. ``near`` has no default: it depends on the transform,
    so a new transform must choose it."""

    configuration: Configuration
    transform: ScoreTransform
    aggregator: Aggregator
    near: SentinelNearFactory


def configurations() -> tuple[SentinelConfiguration, ...]:
    """TASK-11's four: clipped (Sentinel as shipped, the headline) and unclipped log ratios
    (decision-74), each under skewness (Sentinel's default) and the mean of the top 3 (no length
    floor)."""
    from sentinel import skewness, top_k_mean

    return tuple(
        SentinelConfiguration(
            configuration=Configuration(detector="sentinel", score=score, aggregator=label),
            transform=transform,
            aggregator=aggregator,
            near=near,
        )
        for score, transform, near in (
            (
                "clipped",
                partial(clip_like_sentinel, min_score_to_consider=CLIP_CUT_OFF),
                clipped_near_rule,
            ),
            ("unclipped", list, unclipped_near_rule),
        )
        for label, aggregator in (("skewness", skewness), ("top3_mean", partial(top_k_mean, k=3)))
    )


CLIPPED_SKEWNESS = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
CLIPPED_TOP3_MEAN = Configuration(detector="sentinel", score="clipped", aggregator="top3_mean")
"""The sensitivity run beside the headline: Sentinel's clipped scores without skewness's
10-message floor (decision-76)."""
SWEEP_FILE: Final = "sentinel_pan2012_sweep.json"
"""The committed sweep's file name under ``results/``; the run script, the page and the report's
figures all read it by this name."""
SUBSET_SWEEP_FILE: Final = "sentinel_pan2012_subset_sweep.json"
"""The comparison sweep's file name under ``results/``: Sentinel on d1's sample (TASK-39), read
by the same three by this name."""
CHECK_SAMPLE_SWEEP_FILE: Final = "sentinel_pan2012_check_sample_sweep.json"
"""Step 1 of the full-versus-subset check: Sentinel on d1's sample, uncut, with the full split's
thresholds (TASK-39). The page reads it for that step's row."""
CHECK_CAP_SWEEP_FILE: Final = "sentinel_pan2012_check_cap_sweep.json"
"""Step 2 of the check: as step 1, cut at message 50 with d1's unreadable conversations left out."""

REPORTED = (  # the headline, named before the run (decision-76)
    ReportedPoint(configuration=CLIPPED_SKEWNESS, max_fpr=0.05),
    ReportedPoint(configuration=CLIPPED_SKEWNESS, max_fpr=0.01),
)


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

    @classmethod
    def from_conversation(
        cls, conversation: Conversation, log_ratios: Sequence[float]
    ) -> CachedConversation:
        """The record of ``conversation``: its labels and one log ratio per message, no text.

        Raises ``ValueError`` unless there is exactly one log ratio per message.
        """
        if len(log_ratios) != len(conversation.messages):
            raise ValueError(
                f"conversation {conversation.id}: {len(log_ratios)} log ratios for "
                f"{len(conversation.messages)} messages"
            )
        return cls(
            id=conversation.id,
            split=conversation.split,
            label=conversation.label,
            has_multiple_authors=conversation.has_multiple_authors,
            first_suspicious=min(conversation.suspicious or (), default=None),
            log_ratios=tuple(map(float, log_ratios)),
        )


class _ClippedNear(Enum):
    AT_CUT_OFF = auto()  # a log ratio within tolerance of the cut-off: near at any threshold
    ABOVE = auto()  # a log ratio above it: near when the highest score is near the threshold
    ALL_ZERO = auto()  # every log ratio below it: every score is 0.0, and stays so under noise


def near_clipped(
    records: Iterable[CachedConversation],
    tolerance: float,
    *,
    cut_off: float,
    cap: int | None,
) -> NearTest:
    """The near test for Sentinel's clipped scores, from ``records``' log ratios (decision-97).

    Clipping (``clip_like_sentinel``) has a jump: a log ratio below ``cut_off`` scores 0.0, one at
    or above it scores itself. A conversation is near when one of its log ratios is within
    ``tolerance`` of the cut-off, since noise could carry it across the jump whatever the threshold;
    or when one is above the cut-off and its highest score is within ``tolerance`` of the threshold
    (``near_highest_score``). Otherwise all its scores are 0.0 and stay 0.0 under noise, so its flag
    cannot flip, however close the threshold is to 0: the tie at 0 that a threshold just above 0
    meets, which the highest-score test alone would count as near.

    Conservative for skewness, which stays 0.0 under 10 messages even above the cut-off: such a
    conversation still counts as near. Only log ratios ``1..cap`` are read (``None``: all), so a
    ratio past a capped sweep's last scored message neither makes a conversation near nor marks it
    above the cut-off (decision-125). A ``cap`` below 1 raises ``ValueError``.

    Raises ``KeyError`` for a record not in ``records``, and
    ``ValueError`` for an id twice in ``records``, a ``tolerance`` that is not finite and at least
    0, or a ``cut_off`` that is not positive (clipping at 0 has no jump).
    """
    if cap is not None and cap < 1:
        raise ValueError(f"cap must be at least 1, got {cap}")
    if not cut_off > 0:  # also refuses NaN
        raise ValueError(f"cut_off must be positive, got {cut_off}")
    if not (math.isfinite(tolerance) and tolerance >= 0):
        raise ValueError(f"tolerance must be finite and at least 0, got {tolerance}")
    by_highest = near_highest_score(tolerance)

    def kind(log_ratios: Sequence[float]) -> _ClippedNear:
        if any(abs(x - cut_off) <= tolerance for x in log_ratios):
            return _ClippedNear.AT_CUT_OFF
        if any(x > cut_off for x in log_ratios):
            return _ClippedNear.ABOVE
        return _ClippedNear.ALL_ZERO

    kinds: dict[str, _ClippedNear] = {}
    for r in records:
        if r.id in kinds:
            raise ValueError(f"conversation {r.id} is given twice")
        kinds[r.id] = kind(r.log_ratios[:cap])  # [:None] is every message

    def near(record: ScoredConversation, threshold: float) -> bool:
        match kinds[record.id]:
            case _ClippedNear.AT_CUT_OFF:
                return True
            case _ClippedNear.ABOVE:
                return by_highest(record, threshold)
            case _ClippedNear.ALL_ZERO:
                return False

    return near


def write_cache(
    records: Iterable[CachedConversation],
    path: Path,
    *,
    provenance: Mapping[str, object],
    dataset: str,
    root: Path = REPO_ROOT,
) -> int:
    """Write the cache with ``private_io.write_records`` (kind ``CACHE_KIND``, ``CACHE_SCHEMA``);
    return how many records. ``provenance`` records the encoder revision, Sentinel commit,
    ``top_k``, index ratio and seed, and the carve-out salt. A NaN raises, naming the conversation.
    Infinite log ratios are written as the strings ``"inf"`` and ``"-inf"`` (JSON has none).
    ``dataset`` is recorded under ``DATASET_KEY``. Raises ``ValueError`` if ``provenance`` lacks
    any of ``REQUIRED_PROVENANCE`` or already names a dataset."""
    _require(provenance, "provenance")
    if DATASET_KEY in provenance:
        raise ValueError(f"pass the dataset as dataset=, not in provenance[{DATASET_KEY!r}]")
    return write_records(
        map(_to_json, records),
        path,
        kind=CACHE_KIND,
        schema=CACHE_SCHEMA,
        provenance={**provenance, DATASET_KEY: dataset},
        root=root,
    )


@contextlib.contextmanager
def read_cache(
    path: Path, *, expect: Mapping[str, object], dataset: str
) -> Iterator[tuple[Mapping[str, object], Iterator[CachedConversation]]]:
    """``with read_cache(p, expect=...) as (provenance, records):``, streaming.

    Reads ``CACHE_SCHEMA`` and ``LEGACY_CACHE_SCHEMA``, which is ``LEGACY_DATASET``'s. Raises
    ``ValueError`` on another kind of file, any other schema, a schema-2 cache that names no
    dataset or a schema-1 cache that names one, a cache of another ``dataset``, or a provenance
    that differs from ``expect`` on any of its keys (decision-81). The provenance yielded always
    names its dataset. ``expect`` must name every key in
    ``REQUIRED_PROVENANCE``; it is compared as JSON reads it back, so a tuple matches the list the
    file holds. The file closes when the block ends, even if the records were not all read.
    """
    _require(expect, "expect")
    legacy = read_header(path).get("schema") == LEGACY_CACHE_SCHEMA
    schema = LEGACY_CACHE_SCHEMA if legacy else CACHE_SCHEMA
    with read_records(path, kind=CACHE_KIND, schema=schema) as (provenance, rows):
        provenance = dict(provenance)
        if legacy == (DATASET_KEY in provenance):
            raise ValueError(
                f"{path.name}: schema {schema} must {'not ' if legacy else ''}name a dataset"
            )
        provenance.setdefault(DATASET_KEY, LEGACY_DATASET)
        if (found := provenance[DATASET_KEY]) != dataset:
            raise ValueError(f"{path.name} scored {found}, not {dataset}")
        if changed := differing(provenance, expect):
            raise ValueError(f"{path.name}: (found, expected) provenance differs: {changed}")
        yield provenance, map(_from_json, rows)


def _require(provenance: Mapping[str, object], name: str) -> None:
    if missing := sorted(REQUIRED_PROVENANCE - provenance.keys()):
        raise ValueError(f"{name} lacks {missing}, which every cache records (decision-81)")


def sentinel_sweep(
    records: Sequence[CachedConversation],
    *,
    evaluation: Evaluation,
    sampling: Sampling | None,
    meta: SweepMeta,
    near_tolerance: float,
    on_swept: Callable[[Configuration, int], None] | None = None,
) -> SweepFile:
    """Every Sentinel configuration swept over ``records`` under ``evaluation``: the one entry
    point for Sentinel's sweeps, full split and subset alike, so the evaluation is stated once and
    sets the grid (``GRIDS[evaluation]``), the cap on the scores (``sweep``) and the cap on the
    near rules (``sweep_inputs``, decision-125) together. ``records`` are the validation and test
    records to sweep, already chosen (all of them for the full split; see
    ``sentinel_subset.subset_sweep`` for a subset). Raises where ``sweep_all`` does."""
    return sweep_all(
        sweep_inputs(records, near_tolerance, evaluation=evaluation),
        meta=meta,
        grid=GRIDS[evaluation],
        evaluation=evaluation,
        sampling=sampling,
        on_swept=on_swept,
    )


def sweep_inputs(
    records: Sequence[CachedConversation], near_tolerance: float, *, evaluation: Evaluation
) -> Iterator[SweepInput]:
    """One ``SweepInput`` per configuration (``configurations``), from the cached validation and
    test records, lazily: only one configuration's scored records are held at a time. Every
    configuration takes the same tolerance, 10 x the log ratio's noise floor (decision-35). The
    near rules read messages up to ``evaluation.prefix_cap`` (decision-125); pass the same
    ``evaluation`` to ``sweep_all``, which ``sentinel_sweep`` does."""
    cap = evaluation.prefix_cap
    validation = [r for r in records if r.split is Split.VALIDATION]
    test = [r for r in records if r.split is Split.TEST]
    for setting in configurations():
        yield SweepInput(
            configuration=setting.configuration,
            validation=[scored(r, setting) for r in validation],
            test=[scored(r, setting) for r in test],
            near_tolerance=near_tolerance,
            near=setting.near(test, cap=cap),
        )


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


# --- The sweep's tolerance and meta -------------------------------------------------------------


def noise_floor(measured: Mapping, settings: Mapping[str, object]) -> float:
    """The batch-size noise floor of a log ratio on the run's device, from the parsed
    ``results/sentinel_noise_floor.json``; the tolerance is ``NEAR_TOLERANCE_MULTIPLE`` times it
    (decision-35), exact for a top-k mean and, for skewness, which divides by a spread, an
    approximation.

    The file's headline ``noise_floor`` is CPU's, the Spike B reference (decision-22); a run on
    another device takes that device's own measurement (decision-96). Raises ``ValueError`` when
    the file was measured under another encoder revision or has no ``DTYPE`` measurement for the
    device (``cuda``, for one): a floor from elsewhere says nothing about this run's batch noise.
    The floor was measured in environment A, where the run is; a cache scored in B uses it as an
    approximation, until TASK-26 settles B.
    """
    if measured["encoder_revision"] != settings["encoder_revision"]:
        raise ValueError("the noise floor was measured under another encoder revision")
    for row in measured["measurements"]:
        if (row["device"], row["dtype"]) == (settings["device"], DTYPE):
            return row["max_log_ratio_difference"]
    raise ValueError(f"the noise floor file has no {DTYPE} measurement on {settings['device']}")


PINNED = ("encoder_revision", "sentinel_commit")
"""Provenance settings the sweep lists with the environment's pins rather than its settings."""


PROVENANCE_PARTS = ("carve_out", "leakage", "pins")
"""The nested parts of a cache's provenance, beside the index's flat settings."""


def cache_provenance(
    index_record: Mapping[str, Setting | None],
    *,
    carve_out_counts: CarveOutCounts,
    leakage_counts: LeakageCounts,
    pins: Mapping[str, str | int],
) -> dict[str, object]:
    """What a score cache records: the index's record (``index_settings``) and, under
    ``PROVENANCE_PARTS``, the carve-out and leakage counts and the scoring environment's pins.
    ``sweep_meta`` reads these keys back."""
    return dict(index_record) | {
        "carve_out": asdict(carve_out_counts),
        "leakage": asdict(leakage_counts),
        "pins": dict(pins),
    }


def pins_and_settings(
    provenance: Mapping[str, object], parts: Collection[str] = PROVENANCE_PARTS
) -> tuple[dict[str, Setting], dict[str, Setting]]:
    """A cache's scalars as a sweep's meta files them: ``(pins, settings)``. The pins are the
    scoring environment's (``provenance["pins"]``) and ``PINNED``; the settings are every other
    scalar, the nested ``parts`` and the dataset tag left out. ``neg_to_pos_ratio`` ``None``
    (every benign text) is filed as ``"all"``, since a meta value is never ``None``."""
    settings = {k: v for k, v in provenance.items() if k not in parts and k != DATASET_KEY}
    pins = dict(provenance["pins"]) | {k: settings.pop(k) for k in PINNED}
    if settings["neg_to_pos_ratio"] is None:
        settings["neg_to_pos_ratio"] = "all"
    return pins, settings


def sweep_meta(
    provenance: Mapping[str, object], *, dataset: str, extra: Mapping[str, Setting]
) -> SweepMeta:
    """The sweep's meta from a cache's provenance and ``extra`` settings of the sweep itself.

    Every scalar the cache recorded keeps its name: the versions go to ``pins`` with the
    environment's, the rest to ``settings``. ``neg_to_pos_ratio`` ``None`` (every benign text)
    is written ``"all"``, since a meta value is never ``None``. The cache's dataset
    (``DATASET_KEY``) must be ``dataset`` and goes to the meta's ``dataset``, not to ``settings``.
    """
    if (scored := provenance.get(DATASET_KEY)) != dataset:  # read_cache always names it
        raise ValueError(f"the cache scored {scored}, not {dataset}")
    pins, settings = pins_and_settings(provenance)
    return SweepMeta(
        dataset=dataset,
        pins=pins,
        settings=settings | dict(extra),
        carve_out=counts_from_json(CarveOutCounts, provenance["carve_out"]),
        leakage=counts_from_json(LeakageCounts, provenance["leakage"]),
        reported=REPORTED,
    )
