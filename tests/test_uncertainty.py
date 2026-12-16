"""Tests for TASK-37's uncertainty module and the count-level metrics it shares with the sweep
(decisions 152 and 153). Every record is synthetic; nothing here is a real conversation.

The synthetic world is ``paired_world.world``. Known answers come from three places: hand counts,
the existing sweep (the bootstrap's observed round must reproduce it exactly), and the design
effect ``1 + (m - 1)rho``.
"""

import itertools
import json
import math
import random
from collections import Counter
from dataclasses import replace
from statistics import median

import numpy as np
import pytest
from paired_world import (
    D1,
    LENGTH,
    SENTINEL,
    SOURCES,
    committed,
    community_number,
    community_world,
    held_rate_point,
    held_world,
    join_shared_positives,
    paired,
    world,
)
from scipy.stats import binomtest

from grooming_eval.data import Conversation, Message, Split
from grooming_eval.data.eval_subset import PREFIX_CAP, Group
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    COMPARISON,
    GRIDS,
    HIGHEST_SCORE,
    SLICES,
    Configuration,
    Slice,
    first_reviews_per_thousand,
    second_reviews_per_thousand,
    sweep,
)
from grooming_eval.harness import first_flag
from grooming_eval.metrics import (
    latency_f1,
    latency_penalty,
    p_from_anchor,
    population_estimate,
    population_estimate_from_counts,
    reviews_per_thousand,
    speed,
    speed_from_counts,
    threshold_at_fpr,
    threshold_from_maxima,
)
from grooming_eval.report import Rate
from grooming_eval.uncertainty import (
    ALPHA,
    FAMILY,
    MIN_EFFECTIVE_GROUPS,
    MIN_SHARED_GROUPS,
    P_ANCHORS,
    REPORTED_FPRS,
    SENTINEL_FLOOR,
    TEST_LEVEL,
    TESTED_FPR,
    TESTS,
    Estimand,
    Interval,
    McNemar,
    Outcome,
    PairedSample,
    PairedTest,
    PointInterval,
    PointKey,
    TestKey,
    Verdict,
    Z,
    _Data,
    _observed,
    _percentile,
    _without_held,
    author_group_of,
    bootstrap,
    diagnose_groups,
    effective_groups,
    expected_design_effect,
    first_flag_runs,
    held_fixed_groups,
    mcnemar_exact,
    preflight,
    read_uncertainty,
    sweep_mismatches,
    write_uncertainty,
)

# --- The count-level kernels match the functions the sweep has always used ---


@pytest.mark.parametrize("seed", range(20))
def test_threshold_from_weighted_maxima_equals_threshold_at_fpr_on_the_expanded_list(seed):
    rng = random.Random(seed)
    # Few distinct values, so ties are common; some negatives have no score at all.
    maxima = [rng.choice([0.1, 0.2, 0.2, 0.5, 0.9, 1.0]) for _ in range(rng.randint(5, 60))]
    weights = [rng.randint(0, 3) for _ in maxima]
    empty = rng.randint(0, 3)
    expanded = [(m,) for m, w in zip(maxima, weights, strict=True) for _ in range(w)]
    expanded += [()] * empty
    if not any(expanded):
        pytest.skip("drew no scored negative")
    by_value = Counter()
    for m, w in zip(maxima, weights, strict=True):
        by_value[m] += w
    for max_fpr in (0.0, 0.01, 0.05, 0.3, 1.0):
        expected = threshold_at_fpr(expanded, max_fpr)
        got = threshold_from_maxima(sorted(by_value.items(), reverse=True), len(expanded), max_fpr)
        assert got == expected


def test_threshold_from_maxima_skips_values_never_drawn():
    # 0.9 is drawn 0 times: the threshold must sit above 0.5, the highest maximum actually held.
    point = threshold_from_maxima([(0.9, 0), (0.5, 1), (0.1, 9)], 10, 0.05)
    assert point.threshold == math.nextafter(0.5, math.inf)
    assert point.n_flagged == 0


def test_threshold_from_maxima_with_nothing_drawn_raises():
    with pytest.raises(ValueError, match="no negative"):
        threshold_from_maxima([(0.9, 0)], 3, 0.05)


@pytest.mark.parametrize("seed", range(20))
def test_speed_from_counts_equals_speed_on_the_expanded_latencies(seed):
    rng = random.Random(seed)
    counts = {rng.randint(1, 50): rng.randint(0, 4) for _ in range(rng.randint(1, 8))}
    latencies = [lat for lat, n in counts.items() for _ in range(n)]
    for anchor in (15, 90):
        p = p_from_anchor(anchor)
        expected = None if not latencies else 1 - median(latency_penalty(x, p=p) for x in latencies)
        assert speed_from_counts(counts, p=p) == expected  # the median the kernel replaced
        assert speed(latencies, p=p) == expected


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ({1: 2, 90: 2}, 0.75),  # middle pair 1 and 90: 1 - (0 + 0.5) / 2
        ({1: 1, 90: 2}, 0.5),  # middle value 90, repeated
        ({90: 3, 1: 0}, 0.5),  # a zero count is ignored
    ],
)
def test_speed_from_counts_by_hand(counts, expected):
    assert speed_from_counts(counts, p=p_from_anchor(90)) == pytest.approx(expected)


def test_speed_from_counts_refuses_a_negative_count():
    with pytest.raises(ValueError, match="below 0"):
        speed_from_counts({3: -1})


def test_population_estimate_from_counts_equals_population_estimate():
    metrics = latency_f1([True] * 5 + [False] * 20, [2, None, 7, 1, None] + [None] * 18 + [3, 4])
    expected = population_estimate(metrics, negatives=400, positives=10)
    got = population_estimate_from_counts(
        tp=metrics.tp,
        fp=metrics.fp,
        fn=metrics.fn,
        tn=metrics.tn,
        speed=metrics.speed,
        negatives=400,
        positives=10,
    )
    assert got == expected


def test_reviews_per_thousand_by_hand():
    # Half of 10 positives scored, a tenth of 1,000 negatives: 2 caught stand for 4, 5 false
    # alarms for 50, in a population of 1,010.
    first, second = reviews_per_thousand(tp=2, fp=5, fn=3, tn=95, negatives=1000, positives=10)
    assert first == pytest.approx(1000 * 54 / 1010)
    assert second == pytest.approx(1000 * 4 / 1010)


def test_reviews_per_thousand_refuses_a_label_with_nothing_scored():
    with pytest.raises(ValueError, match="positives"):
        reviews_per_thousand(tp=0, fp=0, fn=0, tn=5, negatives=10, positives=3)


def test_resampled_counts_above_the_population_are_weighted_back_to_it():
    """decision-163: a round that weights 15 positives against a population of 10 still counts
    each as 10/15 of a population conversation; observed counts may not do that."""
    counts = {"tp": 6, "fp": 5, "fn": 9, "tn": 95, "negatives": 1000, "positives": 10}
    first, second = reviews_per_thousand(**counts, resampled=True)
    assert second == pytest.approx(1000 * (6 * 10 / 15) / 1010)
    assert first == pytest.approx(1000 * (6 * 10 / 15 + 5 * 10) / 1010)
    estimate = population_estimate_from_counts(**counts, speed=None, resampled=True)
    assert estimate.precision == pytest.approx(4 / (4 + 50))
    with pytest.raises(ValueError, match="positives"):
        reviews_per_thousand(**counts)
    with pytest.raises(ValueError, match="positives"):
        population_estimate_from_counts(**counts, speed=None)


def test_a_round_drawing_more_positives_than_the_population_holds_runs():
    """Every positive is sampled (population = sample), in author groups of unequal size (10 of
    4, 60 of 2: 64 effective, none held), so some round draws more positives than the population
    holds (decision-163)."""
    sample, *_ = paired(groups=80, size=2, seed=3)
    positives = sorted({sample.groups[r.id] for r in sample.sentinel.test if r.label})
    pairs = {odd: even for even, odd in itertools.batched(positives[:20], 2)}
    uneven = replace(sample, groups={c: pairs.get(g, g) for c, g in sample.groups.items()})
    data = _Data.of(uneven)
    assert not data.diagnostic.any_held_fixed
    rng = np.random.default_rng(0)
    population = data.populations[Slice.FULL].positives
    assert any(
        data.draw(rng)[data.n_validation :][data._masks(Slice.FULL)[0]].sum() > population
        for _ in range(50)
    )
    result = bootstrap(uneven, sources=SOURCES, seed=0, rounds=200)
    found = point_interval(result, SENTINEL, TESTED_FPR, Slice.FULL, Estimand.PRECISION)
    assert found.interval.low <= found.interval.estimate <= found.interval.high


# --- McNemar ---


@pytest.mark.parametrize(("b", "c"), [(0, 5), (1, 9), (7, 3), (12, 12), (40, 22), (3, 0)])
def test_mcnemar_exact_is_the_two_sided_binomial_test_on_discordant_pairs(b, c):
    assert mcnemar_exact(b, c) == pytest.approx(binomtest(b, b + c, 0.5).pvalue, rel=1e-12)


def test_mcnemar_by_hand():
    assert mcnemar_exact(0, 5) == 2 / 32
    assert mcnemar_exact(1, 9) == 2 * 11 / 1024
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(4, 5) == 1.0  # capped at 1


def test_mcnemar_refuses_negative_counts():
    with pytest.raises(ValueError):
        mcnemar_exact(-1, 2)


# --- Author groups ---


def chat(cid, *authors, split=Split.TEST, label=False):
    messages = tuple(
        Message(index=i, line=i, author=author, text="synthetic")
        for i, author in enumerate(authors, start=1)
    )
    return Conversation(id=cid, split=split, messages=messages, label=label)


def test_author_groups_join_through_shared_authors_transitively():
    groups = author_group_of(
        [
            chat("a", "x", "y"),
            chat("b", "y", "z"),  # joins a through y
            chat("c", "z", "w"),  # joins b through z, so a too
            chat("d", "u", "v"),
            chat("e", " ", "t"),  # a blank author joins nothing
            chat("f", " ", "s"),
        ]
    )
    assert groups["a"] == groups["b"] == groups["c"]
    assert len({groups["a"], groups["d"], groups["e"], groups["f"]}) == 4


def test_author_groups_refuse_a_repeated_id():
    with pytest.raises(ValueError, match="twice"):
        author_group_of([chat("a", "x"), chat("a", "y")])


def test_the_diagnostic_by_hand():
    # Test positives: groups 0 (3 conversations), 1, 2. Test negatives: group 0 again and 3.
    groups = {"p1": 0, "p2": 0, "p3": 0, "p4": 1, "p5": 2, "n1": 0, "n2": 3, "v1": 4}
    members = {
        Group.TEST_POSITIVES: ["p1", "p2", "p3", "p4", "p5"],
        Group.TEST_NEGATIVES: ["n1", "n2"],
        Group.VALIDATION_NEGATIVES: ["v1"],
    }
    diagnostic = diagnose_groups(groups, members)
    positives = diagnostic.by_group[0]
    assert positives.group is Group.TEST_POSITIVES
    assert (positives.conversations, positives.groups, positives.largest) == (5, 3, 3)
    assert positives.effective_groups == pytest.approx(25 / 11)  # 5^2 / (9 + 1 + 1)
    assert positives.histogram == (2, 0, 1, 0, 0, 0)
    assert diagnostic.spanning == 1  # group 0 reaches positives and negatives
    # Strata: {pos, neg} (group 0), {pos} (1, 2), {neg} (3), {val} (4).
    assert diagnostic.strata == 4
    assert not diagnostic.enough


def test_the_diagnostic_refuses_a_conversation_with_no_group():
    with pytest.raises(ValueError, match="no author group"):
        diagnose_groups({}, {g: ["x"] if g is Group.TEST_POSITIVES else [] for g in Group})


# --- A synthetic world ---


@pytest.fixture(scope="module")
def clustered():
    """A clustered world with a planted gap, single-author conversations (so the flagged slice
    is smaller than the full one), spanning author groups and odd validation negatives."""
    sample, inputs, sampling = paired(
        groups=150,  # enough shared catches for the first-flag test on both slices (decision-158)
        size=3,
        d1_recall=0.3,
        d1_earlier=2,
        one_author_every=3,
        spanning=10,
        odd_validation=True,
        seed=1,
    )
    return sample, inputs, sampling, bootstrap(sample, sources=SOURCES, seed=7, rounds=400)


# --- The pairing ---


def test_a_pair_whose_detectors_are_swapped_is_refused():
    inputs, sampling, groups = world()
    with pytest.raises(ValueError, match="sentinel input"):
        PairedSample(inputs["d1"], inputs["sentinel"], sampling, groups)


def test_a_pair_with_different_records_is_refused():
    inputs, sampling, groups = world()
    d1 = inputs["d1"]
    flipped = [replace(d1.test[0], has_multiple_authors=False), *d1.test[1:]]
    with pytest.raises(ValueError, match="not the same"):
        PairedSample(inputs["sentinel"], replace(d1, test=flipped), sampling, groups)


def test_records_that_are_not_the_sampled_ones_are_refused():
    inputs, sampling, groups = world()
    sentinel = inputs["sentinel"]
    with pytest.raises(ValueError, match="realized sample"):
        PairedSample(replace(sentinel, test=sentinel.test[1:]), inputs["d1"], sampling, groups)


def test_a_conversation_with_no_author_group_is_refused():
    inputs, sampling, groups = world()
    groups.pop(next(iter(groups)))
    with pytest.raises(ValueError, match="no author group"):
        PairedSample(inputs["sentinel"], inputs["d1"], sampling, groups)


def test_a_nan_score_is_refused():
    inputs, sampling, groups = world()
    d1 = inputs["d1"]
    broken = [replace(d1.test[0], scores=(math.nan,) * LENGTH), *d1.test[1:]]
    with pytest.raises(ValueError, match="NaN"):
        PairedSample(inputs["sentinel"], replace(d1, test=broken), sampling, groups)


# --- Before a run ---


def test_preflight_counts_shared_catches_and_their_groups_at_the_tested_target_by_hand():
    """Half the positive groups score, for both detectors, between the 1% and the 5% threshold:
    caught at the tested 5% target and not at 1%, so counting at the wrong target fails."""
    inputs, sampling, groups = world(size=2, d1_recall=0.4, one_author_every=4, seed=3)
    maxima = [r.scores for r in inputs["sentinel"].validation]
    at = {rate: threshold_at_fpr(maxima, rate).threshold for rate in REPORTED_FPRS}
    between = (at[0.05] + at[0.01]) / 2
    assert at[0.05] <= between < at[0.01]

    def moved(entry):
        test = [
            replace(r, scores=(between,) * LENGTH) if r.label and groups[r.id] % 2 else r
            for r in entry.test
        ]
        return replace(entry, test=test)

    sentinel, d1 = moved(inputs["sentinel"]), moved(inputs["d1"])
    observed = preflight(PairedSample(sentinel, d1, sampling, groups))
    d1_by_id = {r.id: r for r in d1.test}

    def shared(threshold):
        return [
            r
            for r in sentinel.test
            if r.label and max(r.scores) >= threshold and max(d1_by_id[r.id].scores) >= threshold
        ]

    both = shared(at[TESTED_FPR])
    flagged = [r for r in both if r.has_multiple_authors]
    assert len(shared(at[0.01])) < len(both)  # the target matters in this world
    assert observed.both_caught == {Slice.FULL: len(both), Slice.FLAGGED: len(flagged)}
    assert observed.both_caught_groups == {
        Slice.FULL: len({groups[r.id] for r in both}),
        Slice.FLAGGED: len({groups[r.id] for r in flagged}),
    }
    assert observed.both_caught_groups[Slice.FULL] < observed.both_caught[Slice.FULL]


def test_preflight_holds_what_the_bootstrap_reports(clustered):
    sample, *_, result = clustered
    observed = preflight(sample)
    assert observed.groups == result.groups
    compared = 0
    for point in result.points:
        key = PointKey(
            point.configuration.detector, point.max_fpr, point.slice, point.estimand, point.p_anchor
        )
        assert observed.estimates[key] == point.interval.estimate
        if point.count is not None:
            assert observed.counts[key] == point.count
            compared += 1
    first_flags = [t for t in result.tests if t.outcome is Outcome.FIRST_FLAG]
    for test in first_flags:
        assert observed.both_caught[test.slice] == test.both_caught
        assert observed.both_caught_groups[test.slice] == test.both_caught_groups
        assert (test.slice in observed.testable) == test.testable
    assert compared == 2 * len(REPORTED_FPRS) * len(Slice) * 2 and len(first_flags) == 2


def test_the_sweep_of_the_same_inputs_has_no_mismatch(clustered):
    sample, inputs, sampling, _ = clustered
    observed = preflight(sample)
    for name in ("sentinel", "d1"):
        assert sweep_mismatches(observed, committed(inputs, sampling, name)) == []


def quantities(mismatches):
    return [m.split(": ", 1)[1].split(" is ")[0] for m in mismatches]


@pytest.mark.parametrize("anchor", [P_ANCHORS[0], P_ANCHORS[-1]])
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"tp": -1, "fn": +1}, ["tp"]),
        ({"tp": +1}, ["tp", "positives"]),
        ({"fp": +1, "tn": -1}, ["fp"]),
        ({"tn": +1}, ["negatives"]),
        ({"threshold": +1.0}, ["threshold"]),
        ({"recall": +0.01}, ["recall"]),
        ({"precision": +0.01}, ["precision"]),
        ({"f_latency": +0.01}, ["f_latency"]),
    ],
)
def test_a_changed_row_is_named_once_by_point_anchor_and_quantity(
    clustered, change, expected, anchor
):
    """One field of one row changed: exactly that quantity is reported, at that row's point and
    anchor, and nothing else in the file is."""
    sample, inputs, sampling, _ = clustered
    original = committed(inputs, sampling, "d1")
    cell = (0.05, Slice.FLAGGED, anchor)
    rows = tuple(
        replace(r, **{field: getattr(r, field) + by for field, by in change.items()})
        if (r.max_fpr, r.slice, r.p_anchor) == cell
        else r
        for r in original.rows
    )
    mismatches = sweep_mismatches(preflight(sample), replace(original, rows=rows))
    assert quantities(mismatches) == expected
    assert all(m.startswith(f"d1 at 5% on flagged, anchor {anchor}:") for m in mismatches)


def test_a_sweep_reporting_two_configurations_is_one_mismatch(clustered):
    """Sentinel's configuration at one target and d1's at the other must not pass, each point
    agreeing with its own detector."""
    sample, inputs, sampling, _ = clustered
    original = committed(inputs, sampling, "d1")
    first, second = original.meta.reported
    mixed_up = (replace(first, configuration=SENTINEL), second)
    swapped = replace(original, meta=replace(original.meta, reported=mixed_up))
    assert sweep_mismatches(preflight(sample), swapped) == [
        "the sweep reports more than one configuration"
    ]


def test_a_sweep_reporting_another_configuration_is_one_mismatch(clustered):
    sample, inputs, sampling, _ = clustered
    original = committed(inputs, sampling, "d1")
    other = Configuration(detector="d1", score="ablation", aggregator="max")
    reported = tuple(replace(p, configuration=other) for p in original.meta.reported)
    swapped = replace(original, meta=replace(original.meta, reported=reported))
    mismatches = sweep_mismatches(preflight(sample), swapped)
    assert len(mismatches) == len(REPORTED_FPRS)
    assert all("not the sample's d1" in m for m in mismatches)


@pytest.mark.parametrize("targets", [(), (0.05,)])
def test_a_sweep_not_reporting_both_targets_is_refused_as_a_mismatch(clustered, targets):
    """An empty or partial ``reported`` must not pass for agreement."""
    sample, inputs, sampling, _ = clustered
    original = committed(inputs, sampling, "d1")
    reported = tuple(p for p in original.meta.reported if p.max_fpr in targets)
    partial = replace(original, meta=replace(original.meta, reported=reported))
    (mismatch,) = sweep_mismatches(preflight(sample), partial)
    assert "reports targets" in mismatch


# --- The observed round is the comparison sweep ---


def test_every_estimate_equals_the_comparison_sweep(clustered):
    _, inputs, sampling, result = clustered
    for name, configuration in (("sentinel", SENTINEL), ("d1", D1)):
        entry = inputs[name]
        rows, _ = sweep(
            configuration,
            entry.validation,
            entry.test,
            GRIDS[COMPARISON],
            near_tolerance=0.0,
            near=HIGHEST_SCORE,
            evaluation=COMPARISON,
            sampling=sampling,
        )
        for point in (p for p in result.points if p.configuration == configuration):
            anchor = point.p_anchor or P_ANCHORS[0]
            (row,) = [
                r
                for r in rows
                if (r.max_fpr, r.slice, r.p_anchor) == (point.max_fpr, point.slice, anchor)
            ]
            expected = {
                Estimand.RECALL: row.recall,
                Estimand.FALSE_POSITIVE_RATE: row.fp / (row.fp + row.tn),
                Estimand.PRECISION: row.precision,
                Estimand.F_LATENCY: row.f_latency,
                Estimand.FIRST_REVIEWS_PER_THOUSAND: first_reviews_per_thousand(row),
                Estimand.SECOND_REVIEWS_PER_THOUSAND: second_reviews_per_thousand(row),
            }[point.estimand]
            assert point.interval.estimate == expected, (name, point.estimand, point.max_fpr)
            if point.estimand is Estimand.RECALL:
                assert point.count == (row.tp, row.tp + row.fn)
            if point.estimand is Estimand.FALSE_POSITIVE_RATE:
                assert point.count == (row.fp, row.fp + row.tn)


def test_the_flagged_slice_holds_fewer_conversations_than_the_full_one(clustered):
    *_, result = clustered
    counts = {
        p.slice: p.count[1]
        for p in result.points
        if (p.configuration, p.max_fpr, p.estimand) == (SENTINEL, TESTED_FPR, Estimand.RECALL)
    }
    assert counts[Slice.FLAGGED] < counts[Slice.FULL]


def test_every_reported_point_and_test_is_present(clustered):
    *_, result = clustered
    assert len(result.points) == 2 * len(REPORTED_FPRS) * len(Slice) * (5 + len(P_ANCHORS))
    assert all(p.interval.level == 1 - ALPHA for p in result.points)
    assert tuple((t.slice, t.outcome) for t in result.tests) == TESTS
    assert all(t.testable and t.difference.level == TEST_LEVEL for t in result.tests)
    assert FAMILY == 6 and TEST_LEVEL == pytest.approx(1 - 0.05 / 6)


# --- Intervals and their Monte Carlo error ---


def test_percentile_bounds_by_hand():
    interval = _percentile(500.0, np.arange(1000.0), 0.9)
    # numpy's linear quantile: position q (B - 1), so 0.05 x 999 and 0.95 x 999.
    assert (interval.low, interval.high) == pytest.approx((49.95, 949.05))
    tail = (1 - TEST_LEVEL) / 2
    corrected = _percentile(500.0, np.arange(1000.0), TEST_LEVEL)
    assert corrected.low == pytest.approx(tail * 999)


def test_monte_carlo_error_is_one_binomial_standard_error_of_the_bound():
    rounds = 10_000
    # Evenly spread replicates on [0, 1]: a bound's error in value units is its error in
    # probability units, sqrt(q (1 - q) / B).
    interval = _percentile(0.5, np.linspace(0, 1, rounds), 0.95)
    expected = math.sqrt(0.025 * 0.975 / rounds)
    assert interval.mc_error == pytest.approx(expected, rel=0.1)


# --- The draw ---


def test_spanning_groups_are_drawn_whole_and_each_stratum_keeps_its_size(clustered):
    sample, *_ = clustered
    data = _Data.of(sample)
    assert data.diagnostic.spanning == 10
    assert len(data.strata) == data.diagnostic.strata == 4  # pos, neg, val, and pos with val
    rng = np.random.default_rng(0)
    test = slice(data.n_validation, None)
    positives = []
    for _ in range(50):
        weights = data.draw(rng)
        for group in np.unique(data.group_of):
            assert len(set(weights[data.group_of == group])) == 1
        positives.append(int(weights[test][data.positive].sum()))
    # Only drawing within strata keeps the number of positive conversations fixed.
    assert len(set(positives)) == 1


def test_one_weighted_round_equals_the_sample_with_each_conversation_repeated(clustered):
    sample, inputs, *_ = clustered
    data = _Data.of(sample)
    weights = data.draw(np.random.default_rng(3))
    values = data.replicate(
        weights, data.thresholds(weights), fixed=None, first_flag_on=frozenset(Slice)
    )
    order = [*sorted(r.id for r in inputs["sentinel"].validation)]
    order += sorted(r.id for r in inputs["sentinel"].test)
    weight = dict(zip(order, weights.tolist(), strict=True))
    flags = {}
    for name in ("sentinel", "d1"):
        entry = inputs[name]
        negatives = [r.scores[:PREFIX_CAP] for r in entry.validation for _ in range(weight[r.id])]
        threshold = threshold_at_fpr(negatives, TESTED_FPR).threshold
        test = [r for r in entry.test for _ in range(weight[r.id])]
        labels = [r.label for r in test]
        flagged_at = [first_flag(r.scores[:PREFIX_CAP], threshold) for r in test]
        flags[name] = (test, flagged_at)
        metrics = latency_f1(labels, flagged_at, p=p_from_anchor(P_ANCHORS[0]))
        key = PointKey(name, TESTED_FPR, Slice.FULL, Estimand.RECALL, None)
        assert values[key] == metrics.recall
        assert values[key._replace(estimand=Estimand.FALSE_POSITIVE_RATE)] == metrics.fp / (
            metrics.fp + metrics.tn
        )
        population = sample.sampling.populations[Slice.FULL]
        estimate = population_estimate(
            metrics, negatives=population.negatives, positives=population.positives
        )
        f_latency = key._replace(estimand=Estimand.F_LATENCY, anchor=P_ANCHORS[0])
        assert values[f_latency] == estimate.f_latency
    (test, sentinel), (_, d1) = flags["sentinel"], flags["d1"]
    both = [s - d for r, s, d in zip(test, sentinel, d1, strict=True) if r.label and s and d]
    assert values[TestKey(Slice.FULL, Outcome.FIRST_FLAG)] == pytest.approx(sum(both) / len(both))


# --- Known answers from the design ---


def design_effects(result):
    return [
        p.design_effect
        for p in result.points
        if p.configuration == SENTINEL
        and (p.max_fpr, p.slice) == (TESTED_FPR, Slice.FULL)
        and p.estimand in (Estimand.RECALL, Estimand.FALSE_POSITIVE_RATE)
    ]


# The bounds below hold for these seeds with numpy's PCG64 stream; a numpy release that changed
# the stream could move them slightly (decision-153 item 4).


def test_independent_conversations_have_a_design_effect_near_1():
    sample, *_ = paired(groups=200, size=1, seed=3)
    result = bootstrap(sample, sources=SOURCES, seed=1, rounds=2000)
    assert all(0.75 < effect < 1.3 for effect in design_effects(result))


def test_groups_with_one_shared_flag_have_a_design_effect_near_their_size():
    # rho = 1, so 1 + (m - 1) rho = m = 4.
    sample, *_ = paired(groups=150, size=4, seed=4)
    result = bootstrap(sample, sources=SOURCES, seed=1, rounds=2000)
    assert all(3.0 < effect < 5.3 for effect in design_effects(result))


def test_identical_detectors_never_differ_beyond_chance():
    sample, *_ = paired(seed=5)  # d1 is Sentinel's copy
    result = bootstrap(sample, sources=SOURCES, seed=2, rounds=300)
    for test in result.tests:
        assert (test.difference.low, test.difference.high) == (0.0, 0.0)
        assert test.verdict is Verdict.WITHIN_CHANCE
        if test.mcnemar is not None:
            assert (test.mcnemar.b, test.mcnemar.c, test.mcnemar.p) == (0, 0, 1.0)


def test_a_planted_gap_is_beyond_chance_with_sentinel_minus_d1_signs(clustered):
    *_, result = clustered
    by = {(t.slice, t.outcome): t for t in result.tests}
    caught = by[Slice.FULL, Outcome.CAUGHT]
    assert caught.difference.estimate > 0  # Sentinel catches more
    assert caught.verdict is Verdict.BEYOND_CHANCE
    first = by[Slice.FULL, Outcome.FIRST_FLAG]
    # Where both catch, d1 flags exactly 2 messages sooner in every conversation.
    assert first.difference.estimate == first.difference.low == first.difference.high == 2.0
    assert first.both_caught > 0
    assert caught.mcnemar.b > caught.mcnemar.c


def test_more_false_flags_by_d1_give_a_negative_difference():
    sample, *_ = paired(d1_fpr=0.4, seed=8)
    result = bootstrap(sample, sources=SOURCES, seed=4, rounds=300)
    (test,) = [t for t in result.tests if (t.slice, t.outcome) == (Slice.FULL, Outcome.FALSE_FLAG)]
    assert test.difference.estimate < 0 and test.verdict is Verdict.BEYOND_CHANCE
    assert test.mcnemar.c > test.mcnemar.b


def test_re_choosing_thresholds_adds_width_where_scores_sit_near_it():
    sample, *_ = paired(groups=120, size=1, graded=True, seed=6)
    result = bootstrap(sample, sources=SOURCES, seed=3, rounds=1000)
    noise = [
        p.threshold_noise
        for p in result.points
        if p.estimand is Estimand.FALSE_POSITIVE_RATE and p.max_fpr == TESTED_FPR
    ]
    assert all(width > 0 for width in noise)


def test_the_same_seed_gives_the_same_result(clustered):
    sample, *_, result = clustered
    assert bootstrap(sample, sources=SOURCES, seed=7, rounds=400) == result


# --- Refusals ---


def test_too_few_effective_groups_stops_before_drawing():
    sample, *_ = paired(groups=20, size=2)
    with pytest.raises(ValueError, match="too few effective author groups"):
        bootstrap(sample, sources=SOURCES, seed=0, rounds=10)


def test_with_no_shared_catch_the_first_flag_test_is_not_testable_and_the_rest_run():
    """decision-158: below the cutoff the outcome has no interval and no verdict, the run is not
    stopped, and the other four tests keep the level of a family of six."""
    sample, *_ = paired(d1_recall=0.0)
    result = bootstrap(sample, sources=SOURCES, seed=0, rounds=50)
    for test in result.tests:
        if test.outcome is Outcome.FIRST_FLAG:
            assert not test.testable and test.verdict is Verdict.NOT_TESTABLE
            assert (test.both_caught, test.both_caught_groups) == (0, 0)
        else:
            assert test.testable and test.difference.level == TEST_LEVEL


def test_above_the_cutoff_a_round_that_draws_no_shared_catch_still_stops_the_run(
    clustered, monkeypatch
):
    """decision-155 still governs a first-flag test that runs: ``bootstrap`` raises on a round in
    which no positive caught by both is drawn; it never drops the round and goes on."""
    sample, *_ = clustered
    data = _Data.of(sample)
    thresholds = data.thresholds(data.ones)
    weights = data.ones.copy()
    test = weights[data.n_validation :]  # a view: zeroing it zeroes the round's test weights
    shared = data.positive & np.logical_and.reduce(
        [data.detectors[n].first_flags(thresholds[n, TESTED_FPR]) > 0 for n in ("sentinel", "d1")]
    )
    test[shared] = 0
    monkeypatch.setattr(_Data, "draw", lambda self, rng: weights)
    with pytest.raises(ValueError, match="caught by both"):
        bootstrap(sample, sources=SOURCES, seed=0, rounds=3)


def test_a_point_with_fields_that_do_not_go_with_its_estimand_is_refused():
    interval = Interval(estimate=0.5, low=0.4, high=0.6, level=0.95, mc_error=0.0)
    with pytest.raises(ValueError, match="p_anchor"):
        PointInterval(
            configuration=SENTINEL,
            max_fpr=0.05,
            slice=Slice.FULL,
            estimand=Estimand.RECALL,
            p_anchor=15,
            interval=interval,
            fixed=interval,
            count=(5, 10),
            without_held=None,
            without_held_count=None,
            resampled_count=None,
            resampled_undefined_rounds=None,
            resampled_fixed=None,
            design_effect=None,
        )
    with pytest.raises(ValueError, match="rates only"):
        PointInterval(
            configuration=SENTINEL,
            max_fpr=0.05,
            slice=Slice.FULL,
            estimand=Estimand.PRECISION,
            p_anchor=None,
            interval=interval,
            fixed=interval,
            count=None,
            without_held=None,
            without_held_count=None,
            resampled_count=None,
            resampled_undefined_rounds=None,
            resampled_fixed=None,
            design_effect=None,
        )


def test_a_paired_test_at_another_level_is_refused():
    with pytest.raises(ValueError, match="level"):
        PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.CAUGHT,
            difference=Interval(estimate=0.0, low=-0.1, high=0.1, level=0.95, mc_error=0.0),
            mcnemar=McNemar(b=1, c=1, p=1.0),
            both_caught=None,
            both_caught_groups=None,
            without_held=None,
            without_held_both_caught=None,
            without_held_both_caught_groups=None,
            floor_adjusted=None,
        )


FIFTY_FIFTY = Interval(estimate=0.0, low=-1.0, high=1.0, level=TEST_LEVEL, mc_error=0.0)


def floor_at(difference):
    """A floor-adjusted interval below ``difference``, at its own level (decision-166)."""
    return replace(difference, estimate=difference.low, level=1 - ALPHA)


def test_decision_158s_cutoff_is_15_author_groups():
    """The rule itself, at its boundary, in literals: changing the cutoff must be a decision."""
    assert MIN_SHARED_GROUPS == 15
    assert not first_flag_runs(14) and first_flag_runs(15)


@pytest.mark.parametrize(
    ("groups", "difference"),
    [(14, FIFTY_FIFTY), (15, None)],
)
def test_a_first_flag_test_below_the_cutoff_with_an_interval_or_above_without_is_refused(
    groups, difference
):
    with pytest.raises(ValueError, match="decision-158"):
        PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.FIRST_FLAG,
            difference=difference,
            mcnemar=None,
            both_caught=groups * 2,
            both_caught_groups=groups,
            without_held=None,
            without_held_both_caught=None,
            without_held_both_caught_groups=None,
            floor_adjusted=None,
        )


def test_only_a_first_flag_test_can_be_not_testable():
    with pytest.raises(ValueError, match="decision-158"):
        PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.CAUGHT,
            difference=None,
            mcnemar=McNemar(b=1, c=1, p=1.0),
            both_caught=None,
            both_caught_groups=None,
            without_held=None,
            without_held_both_caught=None,
            without_held_both_caught_groups=None,
            floor_adjusted=None,
        )


# --- The committed file ---


@pytest.fixture(scope="module")
def mixed():
    """The full slice's shared catches come from 19 author groups, the flagged slice's from 12:
    decision-158's cutoff falls between them, so one first-flag test runs and one does not."""
    sample, *_ = paired(groups=36, size=1, one_author_every=3, seed=2)
    return sample, bootstrap(sample, sources=SOURCES, seed=5, rounds=300)


def test_the_cutoff_is_applied_to_each_slice_separately(mixed):
    sample, result = mixed
    observed = preflight(sample)
    groups = observed.both_caught_groups
    assert groups[Slice.FLAGGED] < MIN_SHARED_GROUPS <= groups[Slice.FULL]
    assert 0 < groups[Slice.FLAGGED]  # not the zero case: the rule is the count, not its absence
    first = {t.slice: t for t in result.tests if t.outcome is Outcome.FIRST_FLAG}
    assert first[Slice.FULL].verdict is not Verdict.NOT_TESTABLE
    assert first[Slice.FLAGGED].verdict is Verdict.NOT_TESTABLE
    assert observed.testable == {Slice.FULL}
    assert all(t.testable for t in result.tests if t.outcome is not Outcome.FIRST_FLAG)


def test_a_result_with_a_test_that_cannot_run_reads_back_equal(mixed, tmp_path):
    *_, result = mixed
    path = tmp_path / "uncertainty.json"
    write_uncertainty(result, path)
    assert read_uncertainty(path) == result


def first_flag_test(document, slice_):
    (test,) = [t for t in document["tests"] if (t["slice"], t["outcome"]) == (slice_, "first_flag")]
    return test


@pytest.mark.parametrize(
    ("change", "match"),
    [
        # A verdict over no conversation: zero shared catches given many groups and an interval.
        (
            lambda d: first_flag_test(d, "flagged").update(
                both_caught=0,
                both_caught_groups=99,
                difference=dict(estimate=1.5, low=1.0, high=2.0, level=TEST_LEVEL, mc_error=0.0),
            ),
            "author groups",
        ),
        (lambda d: first_flag_test(d, "flagged").update(both_caught_groups=-1), "author groups"),
        (lambda d: first_flag_test(d, "full").update(both_caught_groups=10**6), "author groups"),
        (
            lambda d: first_flag_test(d, "full").update(difference=None),  # it ran
            "decision-158",
        ),
        (
            lambda d: first_flag_test(d, "flagged").update(
                difference=first_flag_test(d, "full")["difference"]
            ),
            "decision-158",
        ),
        (
            lambda d: first_flag_test(d, "flagged").update(
                both_caught=first_flag_test(d, "full")["both_caught"] + 1
            ),
            "flagged slice",
        ),
        (lambda d: d.update(family=4), "family"),
        (lambda d: d.update(min_shared_groups=10), "cutoff"),
    ],
)
def test_a_file_with_an_inconsistent_first_flag_test_is_refused(mixed, tmp_path, change, match):
    """decision-158: nothing read back may carry a verdict for a test that could not run, or a
    count of shared catches that cannot happen."""
    *_, result = mixed
    path = tmp_path / "uncertainty.json"
    write_uncertainty(result, path)
    document = json.loads(path.read_text())
    change(document)
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError, match=match):
        read_uncertainty(path)


def test_the_file_reads_back_equal(clustered, tmp_path):
    *_, result = clustered
    path = tmp_path / "uncertainty.json"
    write_uncertainty(result, path)
    assert read_uncertainty(path) == result


def test_the_file_is_refused_under_a_private_directory(clustered, tmp_path):
    *_, result = clustered
    with pytest.raises(ValueError, match="private"):
        write_uncertainty(result, tmp_path / "results" / "private" / "uncertainty.json")


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(alpha=0.1),
        lambda d: d.update(tests=d["tests"][:3]),
        lambda d: d.update(schema=1),
        lambda d: d["tests"][0]["difference"].update(level=0.95),
        lambda d: d.update(points=d["points"][1:]),
        lambda d: d["points"][0].update(max_fpr=0.025),
        lambda d: d["points"][0]["interval"].update(level=0.9),
    ],
)
def test_a_file_that_changes_the_family_points_or_levels_is_refused(clustered, tmp_path, change):
    *_, result = clustered
    path = tmp_path / "uncertainty.json"
    write_uncertainty(result, path)
    document = json.loads(path.read_text())
    change(document)
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError):
        read_uncertainty(path)


def test_a_verdict_never_reads_a_test_that_cannot_run_as_no_difference():
    """``not`` on any verdict is False, so no falsy check can turn not testable into within
    chance; and each state comes from the interval as decision-152 item 5 defines it."""
    assert all(bool(v) for v in Verdict)

    def first_flag(difference, groups=20):
        floored = None if difference is None else floor_at(difference)
        return PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.FIRST_FLAG,
            difference=difference,
            mcnemar=None,
            both_caught=groups,
            both_caught_groups=groups,
            without_held=None,
            without_held_both_caught=None,
            without_held_both_caught_groups=None,
            floor_adjusted=floored,
        )

    def at(low, high):
        return Interval(estimate=(low + high) / 2, low=low, high=high, level=TEST_LEVEL, mc_error=0)

    assert first_flag(at(0.5, 2.0)).verdict is Verdict.BEYOND_CHANCE
    assert first_flag(at(-2.0, -0.5)).verdict is Verdict.BEYOND_CHANCE
    assert first_flag(at(-0.5, 0.5)).verdict is Verdict.WITHIN_CHANCE
    assert first_flag(at(0.0, 1.0)).verdict is Verdict.WITHIN_CHANCE  # 0 on the bound: not excluded
    assert first_flag(None, groups=3).verdict is Verdict.NOT_TESTABLE


def test_the_pre_registered_settings():
    assert (ALPHA, TESTED_FPR, REPORTED_FPRS) == (0.05, 0.05, (0.05, 0.01))


# --- Author groups held fixed (decisions 159 and 160) ---


def sized(**sampling_groups):
    """Author groups and members from sizes: ``test_negatives=[3, 1, 1]`` gives author groups
    numbered from 0 in order, with that many conversations each; a ``(number, size)`` pair
    instead of a size puts conversations in an author group named earlier."""
    groups, members, numbers = {}, {g: [] for g in Group}, itertools.count()
    for name, sizes in sampling_groups.items():
        group = Group(name.replace("_", "-"))
        for size in sizes:
            number, size = size if isinstance(size, tuple) else (next(numbers), size)
            for k in range(size):
                cid = f"{name}-{number}-{k}"
                groups[cid] = number
                members[group].append(cid)
    return groups, members


def test_a_group_that_dominates_its_sampling_group_is_held_fixed_and_the_rest_resampled():
    # 80^2 / (40^2 + 40) = 3.9 effective; without the 40, 40 singletons: 40.
    groups, members = sized(test_negatives=[40] + [1] * 40, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == {0}
    diagnostic = diagnose_groups(groups, members)
    negatives = diagnostic.by_group[1]
    assert negatives.group is Group.TEST_NEGATIVES
    assert negatives.effective_groups == pytest.approx(80**2 / (40**2 + 40))
    assert (negatives.held_fixed_conversations, negatives.resampled_effective_groups) == (40, 40.0)
    assert diagnostic.held_fixed_groups == 1 and negatives.enough  # no validation: not all


@pytest.mark.parametrize(
    ("negatives", "held"),
    [
        # 4.3 effective; without the 50, 5.9; without one 20 as well, 5.8, lower; without both,
        # 30 singletons, 30.0. Judging a hold by the next step would stop after the 50.
        ([20, 50, 20] + [1] * 30, {0, 1, 2}),
        # Without the 50, the 3 and 40 singletons are 43^2 / 49 = 37.7: the 3 is not held.
        ([50, 3] + [1] * 40, {0}),
        # 80^2 / 260 = 24.6; without one 10, 70^2 / 160 = 30.6: the first by number is held.
        ([10, 10] + [1] * 60, {0}),
        # Already 30 singletons: nothing held.
        ([1] * 30, set()),
    ],
)
def test_the_largest_groups_are_held_until_the_rest_reach_30(negatives, held):
    groups, members = sized(test_negatives=negatives, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == held
    assert diagnose_groups(groups, members).by_group[1].enough


def test_equal_sized_groups_are_never_held_so_a_small_sampling_group_stays_short():
    groups, members = sized(test_negatives=[2] * 20, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == frozenset()
    negatives = diagnose_groups(groups, members).by_group[1]
    assert (negatives.held_fixed_conversations, negatives.resampled_effective_groups) == (0, 20.0)
    assert not negatives.enough


def test_a_group_held_in_one_sampling_group_is_held_in_every_one_it_reaches():
    """The held group also holds one validation negative, as on the real data; the 30 validation
    singletons drop to 29 once it is held, so that sampling group falls short (and, all equal,
    can hold nothing to recover). It still counts as spanning (decision-153 item 3)."""
    groups, members = sized(
        test_negatives=[40] + [1] * 40,
        validation_negatives=[(0, 1)] + [1] * 29,
        test_positives=[1] * 40,
    )
    assert held_fixed_groups(groups, members) == {0}
    diagnostic = diagnose_groups(groups, members)
    validation = diagnostic.by_group[2]
    assert validation.group is Group.VALIDATION_NEGATIVES
    assert (validation.effective_groups, validation.held_fixed_conversations) == (30.0, 1)
    assert validation.resampled_effective_groups == 29.0 and not validation.enough
    assert diagnostic.spanning == 1


def test_a_hold_for_one_sampling_group_can_put_another_below_30_and_then_it_holds_too():
    """Test negatives start at 38^2 / 44 = 32.8; validation, far below, holds its five 40s, which
    are five test-negative singletons; the test negatives drop to 33^2 / 39 = 27.9 and hold
    their 3 to reach 30. A single pass over the sampling groups would stop at 27.9."""
    groups, members = sized(
        test_negatives=[3] + [1] * 5 + [1] * 30,
        validation_negatives=[(n, 40) for n in range(1, 6)] + [1] * 40,
        test_positives=[1] * 40,
    )
    assert held_fixed_groups(groups, members) == {0, 1, 2, 3, 4, 5}
    diagnostic = diagnose_groups(groups, members)
    assert diagnostic.enough and diagnostic.held_fixed_groups == 6


def test_the_sampling_group_furthest_below_holds_first_so_order_holds_no_extra_group():
    """Test negatives: two 30s (#0, #1) and 148 singletons, 22.2 effective; validation: #1 with
    40 and 40 singletons, 3.9. Validation, furthest below, holds #1; the test negatives are then
    178^2 / 1048 = 30.2, so #0 is never held. Going in ``Group`` order would hold both."""
    groups, members = sized(
        test_negatives=[30, 30] + [1] * 148,
        validation_negatives=[(1, 40)] + [1] * 40,
        test_positives=[1] * 40,
    )
    assert held_fixed_groups(groups, members) == {1}


@pytest.fixture(scope="module")
def community():
    """``community_world``, bootstrapped."""
    sample, inputs, _ = community_world()
    return sample, inputs, bootstrap(sample, sources=SOURCES, seed=3, rounds=300)


@pytest.fixture(scope="module")
def held():
    """``held_world``: every paired difference non-zero, so a left-out value forced to 0 or to the
    main estimate shows."""
    sample, inputs, _ = held_world()
    return sample, inputs, bootstrap(sample, sources=SOURCES, seed=3, rounds=200)


def outside(sample, inputs, name):
    """``name``'s validation and test records outside the community."""
    number = community_number(sample)
    entry = inputs[name]
    return (
        [r for r in entry.validation if sample.groups[r.id] != number],
        [r for r in entry.test if sample.groups[r.id] != number],
    )


def flagged_at(record, threshold):
    # The whole record: LENGTH is under PREFIX_CAP, so capping changes nothing.
    return max(record.scores, default=-math.inf) >= threshold


def counted_by_hand(validation, test, max_fpr, slice_):
    """The threshold ``validation`` gives at ``max_fpr``, and ``(tp, positives)`` and ``(fp,
    negatives)`` among ``test`` on ``slice_`` at it."""
    threshold = threshold_at_fpr([r.scores for r in validation], max_fpr).threshold
    members = [r for r in test if SLICES[slice_](r)]
    counts = []
    for label in (True, False):
        records = [r for r in members if r.label is label]
        counts.append((sum(flagged_at(r, threshold) for r in records), len(records)))
    return threshold, *counts


def point_interval(result, configuration, max_fpr, slice_, estimand, anchor=None):
    (found,) = [
        p
        for p in result.points
        if (p.configuration, p.max_fpr, p.slice, p.estimand, p.p_anchor)
        == (configuration, max_fpr, slice_, estimand, anchor)
    ]
    return found


def paired_test(result, slice_, outcome):
    (found,) = [t for t in result.tests if (t.slice, t.outcome) == (slice_, outcome)]
    return found


def first_message_flagged(record):
    """Where a synthetic positive scores 2.0 from: above any threshold validation gives."""
    return next(i for i, x in enumerate(record.scores, start=1) if x > 1)


def test_without_holding_the_community_the_world_would_be_too_few(community):
    sample, *_ = community
    sizes = Counter(sample.groups[r.id] for r in sample.sentinel.test if not r.label)
    assert effective_groups(sizes.values()) < MIN_EFFECTIVE_GROUPS


def test_a_held_group_is_in_every_round_once_and_in_no_stratum(community):
    sample, *_ = community
    data = _Data.of(sample)
    held_mask = np.isin(data.group_of, data.held)
    assert held_mask.sum() == 80
    assert not any(np.isin(stratum, data.held).any() for stratum in data.strata)
    rng = np.random.default_rng(0)
    rounds = [data.draw(rng) for _ in range(20)]
    assert all((weights[held_mask] == 1).all() for weights in rounds)
    assert len({weights[~held_mask].tobytes() for weights in rounds}) == 20  # the rest are drawn


def test_the_diagnostic_and_result_say_what_was_held(community):
    *_, result = community
    assert result.groups.held_fixed_groups == 1
    negatives, validation = result.groups.by_group[1], result.groups.by_group[2]
    assert (negatives.held_fixed_conversations, validation.held_fixed_conversations) == (40, 40)
    assert negatives.effective_groups < MIN_EFFECTIVE_GROUPS <= negatives.resampled_effective_groups
    assert result.groups.by_group[0].held_fixed_conversations == 0


@pytest.mark.parametrize("slice_", list(Slice))
def test_the_without_held_rates_and_counts_re_choose_thresholds_without_the_community(
    community, slice_
):
    """By hand, on both slices: the thresholds from the validation negatives outside the
    community, and the counts over the test conversations outside it. The community holds
    validation negatives, so its thresholds move, and keeping the observed ones fails."""
    sample, inputs, result = community
    moved = 0
    for name, configuration in (("sentinel", SENTINEL), ("d1", D1)):
        validation, test = outside(sample, inputs, name)
        for max_fpr in REPORTED_FPRS:
            threshold, recall, fpr = counted_by_hand(validation, test, max_fpr, slice_)
            observed = threshold_at_fpr([r.scores for r in inputs[name].validation], max_fpr)
            moved += threshold != observed.threshold
            for estimand, (k, n) in (
                (Estimand.RECALL, recall),
                (Estimand.FALSE_POSITIVE_RATE, fpr),
            ):
                found = point_interval(result, configuration, max_fpr, slice_, estimand)
                assert found.without_held_count == (k, n)
                assert found.without_held == pytest.approx(k / n)
    assert moved


@pytest.mark.parametrize("slice_", list(Slice))
def test_a_rates_resampled_count_leaves_the_community_out_at_the_observed_threshold(
    community, slice_
):
    sample, inputs, result = community
    for name, configuration in (("sentinel", SENTINEL), ("d1", D1)):
        _, test = outside(sample, inputs, name)
        for max_fpr in REPORTED_FPRS:
            _, recall, fpr = counted_by_hand(inputs[name].validation, test, max_fpr, slice_)
            for estimand, count in ((Estimand.RECALL, recall), (Estimand.FALSE_POSITIVE_RATE, fpr)):
                found = point_interval(result, configuration, max_fpr, slice_, estimand)
                assert found.resampled_count == count
                assert found.resampled_fixed.estimate == pytest.approx(count[0] / count[1])


def test_independent_conversations_with_a_held_group_have_a_design_effect_near_1():
    """decision-161 item 1, by a known answer: 300 independent test negatives, 100 of them in one
    held community. Dividing the width over every conversation by the resampled Wilson width
    would give about (200 / 300)^2 = 0.44; over every conversation both, about 0.67."""
    sample, *_ = paired(groups=300, size=1, fpr=0.3, merged=100, seed=5)
    result = bootstrap(sample, sources=SOURCES, seed=1, rounds=2000)
    assert result.groups.by_group[1].held_fixed_conversations == 100
    effects = [
        point_interval(
            result, c, TESTED_FPR, Slice.FULL, Estimand.FALSE_POSITIVE_RATE
        ).design_effect
        for c in (SENTINEL, D1)
    ]
    assert all(0.75 < effect < 1.3 for effect in effects)


def test_the_design_effect_is_taken_over_the_resampled_conversations(community):
    *_, result = community
    found = point_interval(result, SENTINEL, TESTED_FPR, Slice.FULL, Estimand.FALSE_POSITIVE_RATE)
    assert found.resampled_count[1] < found.count[1]
    low, high = Rate(*found.resampled_count).wilson(z=Z)
    assert found.design_effect == pytest.approx((found.resampled_fixed.width / (high - low)) ** 2)


def test_the_paired_without_held_values_are_the_points_differences(held):
    *_, result = held
    for t in result.tests:
        if t.outcome is Outcome.FIRST_FLAG:
            continue
        estimand = Estimand.RECALL if t.outcome is Outcome.CAUGHT else Estimand.FALSE_POSITIVE_RATE
        sentinel, d1 = (
            point_interval(result, c, TESTED_FPR, t.slice, estimand).without_held
            for c in (SENTINEL, D1)
        )
        assert t.without_held == pytest.approx(sentinel - d1)
        assert t.without_held != 0  # forcing it to 0 would pass the line above otherwise
        if t.outcome is Outcome.FALSE_FLAG:  # only negatives are held: recall does not move
            assert t.without_held != pytest.approx(t.difference.estimate)


def test_the_without_held_first_flag_is_its_own_mean_over_the_catches_outside(community):
    """Positive groups past 16 join the community: the left-out first-flag mean is over the
    shared catches outside it only, by hand, and differs from the main one."""
    sample, inputs, _ = community
    moved = join_shared_positives(sample, inputs, keep=16)
    result = bootstrap(moved, sources=SOURCES, seed=3, rounds=50)
    number = community_number(moved)
    t = paired_test(result, Slice.FULL, Outcome.FIRST_FLAG)
    gaps = [
        first_message_flagged(s) - first_message_flagged(d)
        for s, d in zip(inputs["sentinel"].test, inputs["d1"].test, strict=True)
        if s.label and moved.groups[s.id] != number and max(s.scores) > 1 and max(d.scores) > 1
    ]
    assert (t.without_held_both_caught, t.without_held_both_caught_groups) == (len(gaps), 16)
    assert t.without_held == pytest.approx(sum(gaps) / len(gaps))
    assert t.without_held != pytest.approx(t.difference.estimate)


def test_held_positives_can_put_the_without_held_first_flag_below_the_cutoff(community):
    """Positive groups past 14 join the community: the main test runs (14 + the community = 15
    groups), the left-out one does not (decision-160 item 3), and its counts say why."""
    sample, inputs, _ = community
    result = bootstrap(
        join_shared_positives(sample, inputs, keep=14), sources=SOURCES, seed=3, rounds=50
    )
    t = paired_test(result, Slice.FULL, Outcome.FIRST_FLAG)
    assert (t.both_caught_groups, t.without_held_both_caught_groups) == (15, 14)
    assert t.testable and t.without_held is None
    assert t.without_held_both_caught < t.both_caught


def scored_between(community, detectors=("sentinel", "d1")):
    """The community world with half its shared-catch positive groups scoring, for
    ``detectors``, between the observed 5% threshold and the one without the community: caught
    at one, not at the other. Returns the sample and both thresholds (Sentinel's and d1's are
    equal: they share validation scores)."""
    sample, inputs, _ = community
    validation, _ = outside(sample, inputs, "sentinel")
    without = threshold_at_fpr([r.scores for r in validation], TESTED_FPR).threshold
    observed = threshold_at_fpr(
        [r.scores for r in inputs["sentinel"].validation], TESTED_FPR
    ).threshold
    assert without != observed
    between = (without + observed) / 2
    shared = sorted(
        {
            sample.groups[s.id]
            for s, d in zip(inputs["sentinel"].test, inputs["d1"].test, strict=True)
            if s.label and max(s.scores) > 1 and max(d.scores) > 1
        }
    )
    moving = set(shared[::2])

    def moved(entry):
        test = [
            replace(r, scores=(between,) * LENGTH)
            if r.label and sample.groups[r.id] in moving and max(r.scores) > 1
            else r
            for r in entry.test
        ]
        return replace(entry, test=test)

    changed = replace(sample, **{name: moved(getattr(sample, name)) for name in detectors})
    return changed, without, observed


def test_the_without_held_shared_catches_are_counted_at_their_own_thresholds(community):
    """Counting at the observed thresholds gives another number than at the left-out ones."""
    changed, without, observed = scored_between(community)
    data = _Data.of(changed)
    sensitivity = _without_held(data, _observed(data))
    number = community_number(changed)

    def by_hand(threshold):
        return sum(
            all(flagged_at(r, threshold) for r in pair)
            for pair in zip(changed.sentinel.test, changed.d1.test, strict=True)
            if pair[0].label and changed.groups[pair[0].id] != number
        )

    assert sensitivity.both_caught[Slice.FULL] == by_hand(without) != by_hand(observed)


def test_a_left_out_recall_difference_moves_with_the_thresholds(community):
    """Only Sentinel's moved positives sit between the thresholds, so its recall, and the
    caught difference, differ with the community left out; the left-out difference is the
    points' left-out recalls' difference, not the main estimate."""
    changed, *_ = scored_between(community, detectors=("sentinel",))
    result = bootstrap(changed, sources=SOURCES, seed=3, rounds=50)
    for slice_ in Slice:
        t = paired_test(result, slice_, Outcome.CAUGHT)
        sentinel, d1 = (
            point_interval(result, c, TESTED_FPR, slice_, Estimand.RECALL).without_held
            for c in (SENTINEL, D1)
        )
        assert t.without_held == pytest.approx(sentinel - d1)
        assert t.without_held != pytest.approx(t.difference.estimate)


def test_a_rounds_resampled_rate_is_at_the_observed_threshold_over_the_resampled_conversations(
    community,
):
    """decision-161 item 1, on one drawn round of a world where thresholds matter: by hand, the
    flagged resampled test negatives at the observed threshold over the drawn resampled ones;
    the same conversations at the round's own thresholds give another rate for some point."""
    sample, inputs, _ = community
    data = _Data.of(sample)
    state = _observed(data)
    weights = data.draw(np.random.default_rng(2))  # a round whose thresholds move
    own = data.thresholds(weights)
    assert all(own[k] != state.thresholds[k] for k in own)
    values = data.replicate(weights, own, fixed=state.thresholds, first_flag_on=state.testable)
    number = community_number(sample)
    order = sorted(r.id for r in sample.sentinel.test)
    drawn = dict(zip(order, weights[data.n_validation :], strict=True))
    differs = 0
    for name in ("sentinel", "d1"):
        records = [r for r in inputs[name].test if not r.label and sample.groups[r.id] != number]
        for max_fpr in REPORTED_FPRS:
            n = sum(drawn[r.id] for r in records)

            def rate(threshold, records=records, n=n):
                return sum(drawn[r.id] for r in records if flagged_at(r, threshold)) / n

            key = PointKey(
                name, max_fpr, Slice.FULL, Estimand.FALSE_POSITIVE_RATE, None, True, True
            )
            assert values[key] == pytest.approx(rate(state.thresholds[name, max_fpr]))
            differs += values[key] != pytest.approx(rate(own[name, max_fpr]))
    assert differs


def test_without_held_reports_no_first_flag_where_the_main_test_does_not_run(community):
    sample, *_ = community
    data = _Data.of(sample)
    sensitivity = _without_held(data, _observed(data)._replace(testable=frozenset()))
    assert not any(
        isinstance(key, TestKey) and key.outcome is Outcome.FIRST_FLAG for key in sensitivity.values
    )
    assert all(first_flag_runs(g) for g in sensitivity.both_caught_groups.values())


@pytest.mark.parametrize(
    ("label", "estimand", "other"),
    [
        (False, Estimand.FALSE_POSITIVE_RATE, Estimand.RECALL),
        (True, Estimand.RECALL, Estimand.FALSE_POSITIVE_RATE),
    ],
)
def test_a_round_with_no_resampled_conversations_of_a_label_leaves_that_design_effect_undefined(
    label, estimand, other
):
    """decision-162: 100 single-conversation groups per sampling group; 40 test negatives form a
    held community, and for positives 40 positive groups join it. Of the other 60 of ``label``,
    only 2 are in the flagged slice, so some rounds draw neither: there that rate's design effect
    is undefined, with the number of such rounds, the other label's stays defined, and the run
    goes on."""
    sample, *_ = paired(groups=100, size=1, fpr=0.3, merged=40, seed=6)
    number = community_number(sample)
    if label:
        joined = sorted({sample.groups[r.id] for r in sample.sentinel.test if r.label})[:40]
        sample = replace(
            sample, groups={c: number if g in joined else g for c, g in sample.groups.items()}
        )
    singles = sorted(
        r.id for r in sample.sentinel.test if r.label is label and sample.groups[r.id] != number
    )[2:]

    def single_author(entry):
        return replace(
            entry,
            test=[
                replace(r, has_multiple_authors=False) if r.id in singles else r for r in entry.test
            ],
        )

    alone = replace(sample, sentinel=single_author(sample.sentinel), d1=single_author(sample.d1))
    data = _Data.of(alone)
    positives, negatives = data._masks(Slice.FLAGGED)
    members = (positives if label else negatives) & (data.resampled_test > 0)
    rng = np.random.default_rng(1)
    undefined = sum(data.draw(rng)[data.n_validation :][members].sum() == 0 for _ in range(200))
    assert 0 < undefined < 200
    result = bootstrap(alone, sources=SOURCES, seed=1, rounds=200)
    found = point_interval(result, SENTINEL, TESTED_FPR, Slice.FLAGGED, estimand)
    assert found.resampled_undefined_rounds == undefined
    assert (found.resampled_fixed, found.design_effect) == (None, None)
    assert found.fixed is not None  # the main intervals are unaffected
    for kept in (
        point_interval(result, SENTINEL, TESTED_FPR, Slice.FLAGGED, other),
        point_interval(result, SENTINEL, TESTED_FPR, Slice.FULL, estimand),
    ):
        assert kept.resampled_undefined_rounds == 0 and kept.design_effect is not None


def test_a_slice_emptied_by_leaving_the_held_groups_out_stops_the_run_naming_the_sensitivity(
    community,
):
    sample, *_ = community
    data = _Data.of(sample)
    negatives = data.group_of[data.n_validation :][~data.positive]
    data.held = np.unique(np.concatenate([data.held, negatives]))
    with pytest.raises(ValueError, match="left-out sensitivity.*no positives or no negatives"):
        _without_held(data, _observed(data))


def test_with_nothing_held_there_is_no_without_held_value(clustered):
    *_, result = clustered
    assert not result.groups.any_held_fixed and result.groups.held_fixed_groups == 0
    assert all(
        (p.without_held, p.without_held_count, p.resampled_count, p.resampled_fixed)
        == (None, None, None, None)
        for p in result.points
    )
    assert all(
        (t.without_held, t.without_held_both_caught, t.without_held_both_caught_groups)
        == (None, None, None)
        for t in result.tests
    )


def test_a_result_with_held_groups_reads_back_equal(community, tmp_path):
    *_, result = community
    write_uncertainty(result, tmp_path / "u.json")
    assert read_uncertainty(tmp_path / "u.json") == result


def first_point_changed(result, **change):
    first, *rest = result.points
    return replace(result, points=(replace(first, **change), *rest))


def with_tests_changed(result, outcome, **change):
    return replace(
        result,
        tests=tuple(replace(t, **change) if t.outcome is outcome else t for t in result.tests),
    )


NO_RATE_PARTS = {
    "without_held": None,
    "without_held_count": None,
    "resampled_count": None,
    "resampled_fixed": None,
}


@pytest.mark.parametrize(
    ("which", "change", "match"),
    [
        ("community", lambda r: first_point_changed(r, **NO_RATE_PARTS), "held fixed"),
        ("clustered", lambda r: first_point_changed(r, without_held=0.5), "go with rates"),
        (
            "community",
            lambda r: with_tests_changed(r, Outcome.CAUGHT, without_held=None),
            "held fixed",
        ),
        (
            "clustered",
            lambda r: with_tests_changed(r, Outcome.CAUGHT, without_held=0.1),
            "held fixed",
        ),
        (
            "community",
            lambda r: first_point_changed(
                r, count=(r.points[0].count[0], r.points[0].count[1] + 1)
            ),
            "leaves out",
        ),
    ],
)
def test_a_without_held_value_that_does_not_match_what_was_held_is_refused(
    community, clustered, which, change, match
):
    result = community[2] if which == "community" else clustered[3]
    with pytest.raises(ValueError, match=match):
        change(result)


def point_changed(result, find, **change):
    """``result`` with the first point ``find`` accepts changed, its stored design effect
    recomputed so that only the change itself is under test."""
    points = list(result.points)
    i = next(i for i, p in enumerate(points) if find(p))
    fields = {f: getattr(points[i], f) for f in points[i].__dataclass_fields__} | change
    fields["design_effect"] = expected_design_effect(
        **{k: fields[k] for k in ("fixed", "count", "resampled_fixed", "resampled_count")}
    )
    points[i] = PointInterval(**fields)
    return replace(result, points=tuple(points))


def false_positive(slice_):
    return lambda p: (p.estimand, p.slice) == (Estimand.FALSE_POSITIVE_RATE, slice_)


@pytest.mark.parametrize("step", [-1, +1])
def test_a_full_slice_that_leaves_out_other_than_the_held_negatives_is_refused(community, step):
    *_, result = community
    found = next(p for p in result.points if false_positive(Slice.FULL)(p))
    with pytest.raises(ValueError, match="leaves out"):
        point_changed(
            result, false_positive(Slice.FULL), count=(found.count[0], found.count[1] + step)
        )


def test_a_flagged_slice_that_leaves_out_more_than_is_held_is_refused(community):
    *_, result = community
    found = next(p for p in result.points if false_positive(Slice.FLAGGED)(p))
    with pytest.raises(ValueError, match="leaves out"):
        point_changed(
            result, false_positive(Slice.FLAGGED), count=(found.count[0], found.count[1] + 10**4)
        )


def test_left_out_and_resampled_counts_over_other_conversations_are_refused(community):
    *_, result = community
    found = next(p for p in result.points if false_positive(Slice.FULL)(p))
    k, n = found.without_held_count
    with pytest.raises(ValueError, match="other conversations"):
        point_changed(
            result,
            false_positive(Slice.FULL),
            without_held_count=(k, n + 1),
            without_held=k / (n + 1),
        )


def test_detectors_that_count_other_conversations_on_a_slice_are_refused(clustered):
    *_, result = clustered
    found = next(p for p in result.points if false_positive(Slice.FULL)(p))
    with pytest.raises(ValueError, match="different conversations"):
        point_changed(
            result, false_positive(Slice.FULL), count=(found.count[0], found.count[1] + 1)
        )


def test_a_held_rate_point_with_its_parts_is_accepted():
    point = held_rate_point()
    low, high = Rate(4, 8).wilson(z=Z)
    assert point.design_effect == pytest.approx((0.2 / (high - low)) ** 2)  # resampled, not 5/10


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"estimand": Estimand.PRECISION, "fixed": None, "count": None}, "go with rates"),
        ({"without_held": None}, "go with rates"),
        ({"resampled_undefined_rounds": None}, "go with rates"),
        ({"resampled_fixed": None}, "decision-162"),
        ({"resampled_undefined_rounds": 3}, "decision-162"),
        ({"resampled_undefined_rounds": -1, "resampled_fixed": None}, "cannot be undefined"),
        ({"without_held": 0.4}, "is not 4 of 8"),
        ({"resampled_count": (6, 8)}, "part of the counted"),
        ({"resampled_count": (4, 11)}, "part of the counted"),
        ({"resampled_count": (3, 8)}, "resampled count's rate"),
        ({"design_effect": 1.0}, "a design effect of"),
        ({"design_effect": None}, "a design effect of"),
        (
            {"resampled_undefined_rounds": 3, "resampled_fixed": None, "design_effect": 1.0},
            "a design effect of",
        ),
        (
            {"without_held": None, "without_held_count": None, "resampled_count": None}
            | {"resampled_undefined_rounds": None},
            "go with rates",
        ),
        (
            {"estimand": Estimand.PRECISION, "fixed": None, "count": None}
            | {"without_held_count": None, "resampled_count": None}
            | {"resampled_undefined_rounds": None, "resampled_fixed": None, "design_effect": 1.0},
            "a design effect of",
        ),
    ],
)
def test_a_held_rate_point_whose_parts_disagree_is_refused(change, match):
    with pytest.raises(ValueError, match=match):
        held_rate_point(**change)


def test_a_design_effect_slightly_off_its_widths_is_refused():
    with pytest.raises(ValueError, match="a design effect of"):
        held_rate_point(design_effect=held_rate_point().design_effect * 1.01)


def test_an_undefined_resampled_rate_has_no_design_effect():
    point = held_rate_point(resampled_undefined_rounds=3, resampled_fixed=None)
    assert point.design_effect is None


def test_a_result_whose_groups_fall_short_is_refused(clustered):
    *_, result = clustered
    first, *rest = result.groups.by_group
    short = replace(first, effective_groups=12.0, resampled_effective_groups=12.0)
    with pytest.raises(ValueError, match="bar of decision-152"):
        replace(result, groups=replace(result.groups, by_group=(short, *rest)))


@pytest.mark.parametrize(
    "change",
    [
        {"held_fixed_conversations": -1},
        {"held_fixed_conversations": 10**9},
        {"resampled_effective_groups": 1.0},  # nothing held, yet not all groups resampled
    ],
)
def test_a_group_diagnostic_that_cannot_happen_is_refused(clustered, change):
    *_, result = clustered
    with pytest.raises(ValueError, match="held fixed|resampled groups"):
        replace(result.groups.by_group[0], **change)


def test_held_groups_and_held_conversations_go_together(community, clustered):
    for result, groups in ((community[2], 0), (clustered[3], 1)):
        with pytest.raises(ValueError, match="held fixed exactly"):
            replace(result.groups, held_fixed_groups=groups)


FIRST_FLAG_HELD = {
    "slice": Slice.FULL,
    "outcome": Outcome.FIRST_FLAG,
    "difference": FIFTY_FIFTY,
    "mcnemar": None,
    "both_caught": 30,
    "both_caught_groups": 20,
    "without_held": 1.0,
    "without_held_both_caught": 30,
    "without_held_both_caught_groups": 20,
    "floor_adjusted": floor_at(FIFTY_FIFTY),
}


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"without_held_both_caught": None}, "both left-out shared-catch counts"),
        ({"without_held_both_caught": 3, "without_held_both_caught_groups": 4}, "cannot come"),
        ({"without_held_both_caught_groups": 14}, "decisions 160 and 161"),
        ({"without_held": None}, "decisions 160 and 161"),
        # decision-161 item 3: none beside a main test that does not run, whatever its own count.
        (
            {"difference": None, "both_caught": 14, "both_caught_groups": 14}
            | {"floor_adjusted": None},
            "decisions 160 and 161",
        ),
        (
            {"without_held_both_caught": None, "without_held_both_caught_groups": None},
            "needs its shared-catch counts",
        ),
    ],
)
def test_a_first_flag_without_held_value_that_breaks_decisions_160_and_161_is_refused(
    change, match
):
    with pytest.raises(ValueError, match=match):
        PairedTest(**FIRST_FLAG_HELD | change)


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"floor_adjusted": None}, "decision-166"),
        ({"floor_adjusted": FIFTY_FIFTY}, "level"),
        ({"floor_adjusted": replace(floor_at(FIFTY_FIFTY), estimate=0.5)}, "cannot widen"),
        (
            {"difference": None, "both_caught": 14, "both_caught_groups": 14}
            | {"without_held": None},
            "decision-166",
        ),
    ],
)
def test_a_floor_adjusted_difference_that_breaks_decision_166_is_refused(change, match):
    with pytest.raises(ValueError, match=match):
        PairedTest(**FIRST_FLAG_HELD | change)


def test_a_floor_adjusted_difference_on_another_outcome_is_refused():
    with pytest.raises(ValueError, match="decision-166"):
        PairedTest(
            **FIRST_FLAG_HELD
            | {"outcome": Outcome.CAUGHT, "mcnemar": McNemar(b=1, c=1, p=1.0)}
            | {"both_caught": None, "both_caught_groups": None, "without_held": 0.0}
            | {"without_held_both_caught": None, "without_held_both_caught_groups": None}
        )


@pytest.mark.parametrize("floor", [4, 10])
def test_the_floor_adjusted_difference_moves_d1s_early_flags_up_to_the_floor(monkeypatch, floor):
    """By hand, on the community world's shared catches: Sentinel's first flag minus d1's moved
    up to ``floor``. At 4, some d1 flags move and some do not; at skewness's own 10, past every
    synthetic flag, all do. It is never above the difference itself."""
    import grooming_eval.uncertainty as module

    monkeypatch.setattr(module, "SENTINEL_FLOOR", floor)
    sample, inputs, _ = community_world()
    result = bootstrap(sample, sources=SOURCES, seed=3, rounds=50)
    pairs = [
        (first_message_flagged(s), first_message_flagged(d))
        for s, d in zip(inputs["sentinel"].test, inputs["d1"].test, strict=True)
        if s.label and max(s.scores) > 1 and max(d.scores) > 1
    ]
    if floor == 4:
        assert {d < floor for _, d in pairs} == {True, False}
    t = paired_test(result, Slice.FULL, Outcome.FIRST_FLAG)
    expected = sum(s - max(d, floor) for s, d in pairs) / len(pairs)
    assert t.floor_adjusted.estimate == pytest.approx(expected)
    assert t.floor_adjusted.low <= expected <= t.floor_adjusted.high
    assert t.floor_adjusted.estimate < t.difference.estimate
    assert t.floor_adjusted.level == pytest.approx(1 - ALPHA)


def test_the_floor_is_skewnesss_minimum_of_message_scores():
    assert SENTINEL_FLOOR == DEFAULT_MIN_SIZE_OF_SCORES == 10


def test_a_sentinel_without_skewness_is_refused(community):
    sample, *_ = community
    other = replace(
        sample,
        sentinel=replace(
            sample.sentinel,
            configuration=replace(sample.sentinel.configuration, aggregator="top3-mean"),
        ),
    )
    with pytest.raises(ValueError, match="decision-166"):
        bootstrap(other, sources=SOURCES, seed=0, rounds=5)


def test_a_first_flag_test_that_does_not_run_keeps_its_left_out_counts_and_no_value():
    test = PairedTest(
        **FIRST_FLAG_HELD
        | {"difference": None, "both_caught": 14, "both_caught_groups": 14, "without_held": None}
        | {"floor_adjusted": None}
    )
    assert test.has_without_held and test.without_held is None


def test_shared_catch_counts_on_another_outcome_are_refused():
    with pytest.raises(ValueError, match="first_flag only"):
        PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.CAUGHT,
            difference=FIFTY_FIFTY,
            mcnemar=McNemar(b=1, c=1, p=1.0),
            both_caught=None,
            both_caught_groups=None,
            without_held=0.0,
            without_held_both_caught=3,
            without_held_both_caught_groups=3,
            floor_adjusted=None,
        )
