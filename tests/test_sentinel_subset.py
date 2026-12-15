"""Sentinel's sweeps on the evaluation subset (TASK-39 AC #1, decisions 116, 122, 125 and 128).

A synthetic cache, built so each step's effect shows in one count:

* ``tp-late`` is caught only by a message past the cap (a log ratio of 3.0 at message 55), so the
  uncapped step catches it and the capped steps do not.
* ``tp-late-cut`` sits just below Sentinel's clip cut-off only past the cap: it clips to 0, so it
  is never flagged, but it is near uncapped and never near capped (decision-125).
* ``tp-early`` spikes at message 3, so every aggregator scores it well above any threshold here
  and it is never near.
* ``tn-gone`` (a test negative d1 could not read) and ``vn-gone`` (a validation negative d1 failed
  on) are kept by step 1 and left out by steps 2 and 3 (decision-116).
* Validation negatives all clip to 0, so every threshold sits just above 0 and any positive
  aggregate flags.

Every id is synthetic; nothing here is a real conversation.
"""

import importlib.util
import math
from dataclasses import replace

import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail

from grooming_eval.data import Split
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.eval_subset import (
    FLOOR,
    PREFIX_CAP,
    SUBSET_VERSION,
    TARGETS,
    Group,
    evaluation_order,
)
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    EARLY_ANCHOR,
    FULL_SPLIT,
    GRID,
    SUBSET_GRID,
    Configuration,
    Slice,
    SweepMeta,
    subset_sampling,
)
from grooming_eval.sentinel_run import CLIP_CUT_OFF, CachedConversation, sentinel_sweep
from grooming_eval.sentinel_subset import subset_order, subset_records, subset_sweep

CLIPPED_TOP3 = Configuration(detector="sentinel", score="clipped", aggregator="top3_mean")
CLIPPED = ("clipped",)
LONG = 12
TOLERANCE = 1e-9  # small enough that no score far from a threshold counts as near


def cached(cid, log_ratios, *, split=Split.TEST, label=False):
    return CachedConversation(
        id=cid,
        split=split,
        label=label,
        has_multiple_authors=True,
        first_suspicious=None,
        log_ratios=tuple(log_ratios),
    )


def flat(value, length=LONG):
    """``length`` log ratios alternating ``value`` and ``value - 0.5``, so unclipped scores are
    never constant. Below the cut-off they all clip to 0."""
    return [value - 0.5 * (i % 2) for i in range(length)]


def peak(at, value, length):
    """``flat(-1.0, length)`` (below the cut-off, so clipped to 0) with ``value`` at ``at``."""
    return [value if i == at else x for i, x in enumerate(flat(-1.0, length), start=1)]


POSITIVES = [
    cached("tp-early", peak(3, 2.0, LONG), label=True),
    cached("tp-late", peak(55, 3.0, 60), label=True),
    cached("tp-late-cut", peak(55, math.nextafter(CLIP_CUT_OFF, 0.0), 60), label=True),
    cached("tp-none", flat(-1.0), label=True),
]
NEGATIVES = [
    cached("tn-hot", flat(1.0)),
    *(cached(f"tn-{k}", flat(-1.0)) for k in range(4)),
    cached("tn-gone", flat(-1.0)),  # d1 could not read it
]
VALIDATION = [
    cached("vn-gone", flat(-1.0), split=Split.VALIDATION),  # d1 failed on it
    *(cached(f"vn-{k}", flat(-1.0), split=Split.VALIDATION) for k in range(7)),
]
VALIDATION_POSITIVE = cached("vp", flat(5.0), split=Split.VALIDATION, label=True)
TRAIN = cached("train", flat(-1.0), split=Split.TRAIN)  # never part of a step
CACHE = [*POSITIVES, *NEGATIVES, *VALIDATION, VALIDATION_POSITIVE, TRAIN]

REALIZED = [  # every test conversation, and the first 5 validation negatives
    *((Group.TEST_POSITIVES, r.id) for r in POSITIVES),
    *((Group.TEST_NEGATIVES, r.id) for r in NEGATIVES),
    *((Group.VALIDATION_NEGATIVES, r.id) for r in VALIDATION[:5]),
]
UNREADABLE, FAILED = {"tn-gone"}, {"vn-gone"}


def counts_file(records=CACHE):
    """The counts a sampling is built from, from the cache itself: here the whole cache is the
    population, so a step that reaches every test conversation must equal the full split."""

    def flagged(r):
        return len(r.log_ratios) >= MIN_MESSAGES and r.has_multiple_authors

    def group(members):
        return {
            "population": {
                "full": {"conversations": len(members)},
                "flagged": {"conversations": sum(map(flagged, members))},
            }
        }

    by_group = {
        Group.TEST_POSITIVES: [r for r in records if r.split is Split.TEST and r.label],
        Group.TEST_NEGATIVES: [r for r in records if r.split is Split.TEST and not r.label],
        Group.VALIDATION_NEGATIVES: [
            r for r in records if r.split is Split.VALIDATION and not r.label
        ],
    }
    return {
        "subset_version": SUBSET_VERSION,
        "prefix_cap": PREFIX_CAP,
        "floor": FLOOR,
        "groups": {g.value: group(members) for g, members in by_group.items()},
    }


def check_sampling(realized=REALIZED):
    return subset_sampling(counts_file(), realized, unreadable=set(), failed=set())


def run_sampling(realized=REALIZED):
    return subset_sampling(counts_file(), realized, unreadable=UNREADABLE, failed=FAILED)


META = SweepMeta(
    dataset="pan2012",
    pins={"environment": "B"},
    settings={"top_k": 5},
    carve_out=CarveOutCounts(
        share=0.2,
        salt="test-salt",
        n_groups=(20, 10),
        n_validation_groups=(4, 2),
        n_index_side=(16, 8),
        n_validation=(4, 2),
        largest_group=(1, 1),
    ),
    leakage=None,
    reported=(),
)


@pytest.fixture(scope="module")
def sentinel():
    """The aggregators come from the pinned Sentinel (environments A and B)."""
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail(
            "sentinel is not installed (environment A or B: scripts/test_envs.py)",
            REQUIRE_SENTINEL,
        )


def step(evaluation, sampling, realized=REALIZED):
    return subset_sweep(
        CACHE,
        realized,
        evaluation=evaluation,
        sampling=sampling,
        meta=META,
        near_tolerance=TOLERANCE,
    )


def rows_at(sweep_file, configuration=CLIPPED_TOP3, slice_=Slice.FULL):
    return [
        r
        for r in sweep_file.rows
        if r.configuration == configuration and r.slice is slice_ and r.p_anchor == EARLY_ANCHOR
    ]


def n_test(row):
    return row.tp + row.fp + row.fn + row.tn


# --- The order (no Sentinel needed) -------------------------------------------------------------


def big_cache():
    """Enough negatives for decision-77's targets, with a train record and a validation positive
    that the order must skip."""
    n = TARGETS[Group.TEST_NEGATIVES]
    m = TARGETS[Group.VALIDATION_NEGATIVES]
    return [
        *(cached(f"p{k}", (0.0,), label=True) for k in range(3)),
        *(cached(f"n{k}", (0.0,)) for k in range(n + 2)),
        *(cached(f"v{k}", (0.0,), split=Split.VALIDATION) for k in range(m + 2)),
        cached("vp", (0.0,), split=Split.VALIDATION, label=True),
        cached("train", (0.0,), split=Split.TRAIN),
    ]


def test_the_subset_order_is_decision_77s_order_of_the_cached_test_and_validation_records():
    """The Sentinel sweeps must walk the order d1 walked, which evaluation_order gives from the
    same conversations; the cache's train records are no part of it."""
    records = big_cache()
    expected = evaluation_order([r for r in records if r.split is not Split.TRAIN])
    assert subset_order(records) == expected


def test_the_subset_order_does_not_depend_on_the_caches_record_order():
    records = big_cache()
    assert subset_order(records) == subset_order(list(reversed(records)))


# --- Refusals (before any sweep) ----------------------------------------------------------------


def test_the_full_split_is_not_a_subset_step():
    """Refused before any record is read, so with no Sentinel installed too."""
    with pytest.raises(ValueError, match="subset"):
        subset_sweep(
            [],
            [],
            evaluation=FULL_SPLIT,
            sampling=check_sampling(),
            meta=META,
            near_tolerance=TOLERANCE,
        )


def refused(evaluation, sampling, realized=REALIZED, match=None):
    """The ``ValueError`` a step raises; its message never names a conversation (decision-122)."""
    with pytest.raises(ValueError, match=match) as excinfo:
        step(evaluation, sampling, realized)
    message = str(excinfo.value)
    assert not any(cid in message for cid in ("tn-gone", "vn-gone", "not-cached"))
    return message


def test_step_1_refuses_a_sampling_that_leaves_conversations_out():
    """decision-116: the sample check keeps what d1 could not read or failed on."""
    refused(CHECK_SAMPLE, run_sampling(), match="left")


def test_a_sampling_read_from_a_file_is_refused():
    """A sampling from a file has no left-out ids (decision-122), so the records cannot be chosen
    from it."""
    refused(CHECK_CAP, replace(run_sampling(), left_out=None), match="left")


def test_a_realized_conversation_missing_from_the_cache_is_refused():
    realized = [*REALIZED, (Group.TEST_NEGATIVES, "not-cached")]
    counts = counts_file([*CACHE, cached("not-cached", flat(-1.0))])
    sampling = subset_sampling(counts, realized, unreadable=set(), failed=set())
    refused(CHECK_SAMPLE, sampling, realized, match="cache")


# --- The records each step sweeps (no Sentinel needed) -------------------------------------------


def ids(records):
    return [r.id for r in records]


def realized_ids(group, less=frozenset()):
    return [cid for g, cid in REALIZED if g is group and cid not in less]


def test_the_comparison_keeps_the_realized_conversations_less_the_left_out_validation_first():
    """Step 3's records, in the order ``sentinel_sweep`` and TASK-37's bootstrap take them: the
    realized validation negatives less the failed one, then the realized test conversations less
    the unreadable one, in realized order whatever the cache's order."""
    chosen = subset_records(CACHE[::-1], REALIZED, evaluation=COMPARISON, sampling=run_sampling())
    assert ids(chosen) == [
        *realized_ids(Group.VALIDATION_NEGATIVES, FAILED),
        *realized_ids(Group.TEST_POSITIVES, UNREADABLE),
        *realized_ids(Group.TEST_NEGATIVES, UNREADABLE),
    ]


@pytest.mark.parametrize(
    ("evaluation", "sampling", "less"),
    [(CHECK_SAMPLE, check_sampling(), frozenset()), (CHECK_CAP, run_sampling(), UNREADABLE)],
)
def test_steps_1_and_2_take_every_cached_validation_negative_and_the_realized_test(
    evaluation, sampling, less
):
    """Step 1 keeps every realized test conversation; step 2 leaves out the unreadable one.
    Both take the whole carve-out's validation negatives, and no validation positive or train
    record."""
    chosen = subset_records(CACHE, REALIZED, evaluation=evaluation, sampling=sampling)
    validation = [r for r in chosen if r.split is Split.VALIDATION]
    test = [r for r in chosen if r.split is Split.TEST]
    assert ids(validation) == ids(VALIDATION)
    assert ids(test) == [
        *realized_ids(Group.TEST_POSITIVES, less),
        *realized_ids(Group.TEST_NEGATIVES, less),
    ]
    assert len(chosen) == len(validation) + len(test)  # nothing else: no positive, no train


def test_a_repeated_cached_id_is_refused():
    with pytest.raises(ValueError, match="repeated"):
        subset_records([*CACHE, CACHE[0]], REALIZED, evaluation=COMPARISON, sampling=run_sampling())


# --- The three steps (Sentinel's aggregators) ---------------------------------------------------


@pytest.mark.usefixtures("sentinel")
def test_step_1_on_every_conversation_equals_the_full_split():
    """When the run reached every conversation, step 1 differs from the full split in nothing:
    the same thresholds, chosen on the same carve-out, and the same counts in every cell. This is
    what decision-124's exact criterion relies on."""
    realized = [
        *((Group.TEST_POSITIVES, r.id) for r in POSITIVES),
        *((Group.TEST_NEGATIVES, r.id) for r in NEGATIVES),
        *((Group.VALIDATION_NEGATIVES, r.id) for r in VALIDATION),
    ]
    full = sentinel_sweep(
        CACHE, evaluation=FULL_SPLIT, sampling=None, meta=META, near_tolerance=TOLERANCE
    )
    sample = step(CHECK_SAMPLE, check_sampling(realized), realized)

    def key(r):
        return (r.configuration, r.max_fpr, r.p_anchor, r.slice)

    def cell(r):
        return (
            r.threshold,
            r.selection_n_flagged,
            r.selection_n_negatives,
            r.tp,
            r.fp,
            r.fn,
            r.tn,
            r.population,
            r.precision,
            r.recall,
            r.f1,
            r.f_latency,
            r.n_near_positives,
            r.n_near_negatives,
        )

    def curves(sweep_file):
        return {
            (c.configuration, c.max_fpr, c.slice): (c.positives_flagged, c.negatives_flagged)
            for c in sweep_file.curves
        }

    assert {key(r): cell(r) for r in sample.rows} == {key(r): cell(r) for r in full.rows}
    assert curves(sample) == curves(full)


@pytest.mark.usefixtures("sentinel")
def test_step_1_keeps_what_d1_could_not_read_and_steps_2_and_3_leave_it_out():
    sample = step(CHECK_SAMPLE, check_sampling())
    capped = step(CHECK_CAP, run_sampling())
    comparison = step(COMPARISON, run_sampling())
    n_realized_test = len(POSITIVES) + len(NEGATIVES)
    assert {n_test(r) for r in rows_at(sample)} == {n_realized_test}
    assert {n_test(r) for r in rows_at(capped)} == {n_realized_test - len(UNREADABLE)}
    assert {n_test(r) for r in rows_at(comparison)} == {n_realized_test - len(UNREADABLE)}


@pytest.mark.usefixtures("sentinel")
def test_steps_1_and_2_take_the_threshold_from_the_whole_carve_out():
    """The full split's thresholds: every cached validation negative, realized or not."""
    for evaluation, sampling in ((CHECK_SAMPLE, check_sampling()), (CHECK_CAP, run_sampling())):
        rows = rows_at(step(evaluation, sampling))
        assert {r.selection_n_negatives for r in rows} == {len(VALIDATION)}


@pytest.mark.usefixtures("sentinel")
def test_step_3_takes_the_threshold_from_the_realized_validation_negatives_less_the_left_out():
    rows = rows_at(step(COMPARISON, run_sampling()))
    assert {r.selection_n_negatives for r in rows} == {5 - len(FAILED)}


@pytest.mark.usefixtures("sentinel")
def test_the_cap_loses_a_positive_caught_only_after_message_50():
    """tp-late's only high log ratio is at message 55: caught uncapped, not capped."""
    sample = {r.max_fpr: r.tp for r in rows_at(step(CHECK_SAMPLE, check_sampling()))}
    capped = {r.max_fpr: r.tp for r in rows_at(step(CHECK_CAP, run_sampling()))}
    assert sample.keys() == capped.keys() == set(GRID.max_fprs)
    assert all(sample[rate] == capped[rate] + 1 for rate in sample)


@pytest.mark.usefixtures("sentinel")
def test_the_capped_steps_judge_nearness_on_the_messages_they_score():
    """tp-late-cut is at the clip cut-off only at message 55: near uncapped, and under the cap a
    conversation of zeros, which is never near (decision-125)."""
    sample = step(CHECK_SAMPLE, check_sampling())
    capped = step(CHECK_CAP, run_sampling())

    def near_positives(sweep_file):
        return {
            r.n_near_positives
            for r in sweep_file.rows
            if r.configuration.score in CLIPPED and r.slice is Slice.FULL
        }

    assert min(near_positives(sample)) >= 1
    assert near_positives(capped) == {0}


@pytest.mark.usefixtures("sentinel")
def test_each_step_records_its_evaluation_its_sampling_and_its_grid():
    for evaluation, sampling, grid in (
        (CHECK_SAMPLE, check_sampling(), GRID),
        (CHECK_CAP, run_sampling(), SUBSET_GRID),
        (COMPARISON, run_sampling(), SUBSET_GRID),
    ):
        sweep_file = step(evaluation, sampling)
        assert sweep_file.grid == grid
        assert sweep_file.sampling == sampling
        assert {r.evaluation for r in sweep_file.rows} == {evaluation}


@pytest.mark.usefixtures("sentinel")
def test_every_sentinel_configuration_is_swept():
    sweep_file = step(COMPARISON, run_sampling())
    scores = {(r.configuration.score, r.configuration.aggregator) for r in sweep_file.rows}
    assert scores == {
        ("clipped", "skewness"),
        ("clipped", "top3_mean"),
        ("unclipped", "skewness"),
        ("unclipped", "top3_mean"),
    }
