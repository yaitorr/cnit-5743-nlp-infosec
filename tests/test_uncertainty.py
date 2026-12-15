"""Tests for TASK-37's uncertainty module and the count-level metrics it shares with the sweep
(decisions 152 and 153). Every record is synthetic; nothing here is a real conversation.

The synthetic world is ``paired_world.world``. Known answers come from three places: hand counts,
the existing sweep (the bootstrap's observed round must reproduce it exactly), and the design
effect ``1 + (m - 1)rho``.
"""

import json
import math
import random
from collections import Counter
from dataclasses import replace
from statistics import median

import numpy as np
import pytest
from paired_world import D1, LENGTH, SENTINEL, SOURCES, committed, paired, world
from scipy.stats import binomtest

from grooming_eval.data import Conversation, Message, Split
from grooming_eval.data.eval_subset import PREFIX_CAP, Group
from grooming_eval.evaluation import (
    COMPARISON,
    GRIDS,
    HIGHEST_SCORE,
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
from grooming_eval.uncertainty import (
    ALPHA,
    FAMILY,
    MIN_EFFECTIVE_GROUPS,
    MIN_SHARED_GROUPS,
    P_ANCHORS,
    REPORTED_FPRS,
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
    _Data,
    _percentile,
    author_group_of,
    bootstrap,
    diagnose_groups,
    effective_groups,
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
            left_out=None,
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
            left_out=None,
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
            left_out=None,
        )


FIFTY_FIFTY = Interval(estimate=0.0, low=-1.0, high=1.0, level=TEST_LEVEL, mc_error=0.0)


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
            left_out=None,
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
            left_out=None,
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
        return PairedTest(
            slice=Slice.FULL,
            outcome=Outcome.FIRST_FLAG,
            difference=difference,
            mcnemar=None,
            both_caught=groups,
            both_caught_groups=groups,
            left_out=None,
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


# --- Author groups held fixed (decision-159) ---


def sized(**sampling_groups):
    """Author groups and members from sizes: ``test_negatives=[3, 1, 1]`` gives author groups
    numbered from 0 in order, with that many conversations each; a name is reused by passing a
    ``(number, size)`` pair instead of a size."""
    groups, members, number = {}, {g: [] for g in Group}, iter(range(10**6))
    for name, sizes in sampling_groups.items():
        group = Group(name.replace("_", "-"))
        for size in sizes:
            n, size = size if isinstance(size, tuple) else (next(number), size)
            for k in range(size):
                cid = f"{name}-{n}-{k}"
                groups[cid] = n
                members[group].append(cid)
    return groups, members


def test_a_group_that_dominates_its_sampling_group_is_held_fixed_and_the_rest_resampled():
    # 40 + 40 singletons: 6400 / (1600 + 40) = 3.9 effective; without it, 40.
    groups, members = sized(test_negatives=[40] + [1] * 40, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == {0}
    negatives = diagnose_groups(groups, members).by_group[1]
    assert negatives.group is Group.TEST_NEGATIVES
    assert negatives.effective_groups == pytest.approx(80**2 / (40**2 + 40))
    assert (negatives.held_fixed, negatives.resampled_effective_groups) == (40, 40.0)
    assert negatives.enough


@pytest.mark.parametrize(
    ("negatives", "held"),
    [
        # 4.3 effective; without the 50, 5.9; without one 20 as well, 5.8, lower; without both,
        # 30 singletons, 30.0. Stopping when one more hold lowers the rest would hold only the 50.
        ([20, 50, 20] + [1] * 30, {0, 1, 2}),
        # Without the 50, the 3 and 40 singletons are 1849 / 49 = 37.7: the 3 is not held.
        ([50, 3] + [1] * 40, {0}),
        # 80^2 / 260 = 24.6; without one 10, 70^2 / 160 = 30.6: the first by number is held.
        ([10, 10] + [1] * 60, {0}),
        # Already 30 singletons: nothing held.
        ([1] * 30, set()),
    ],
)
def test_the_fewest_largest_groups_that_reach_30_are_held(negatives, held):
    groups, members = sized(test_negatives=negatives, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == held
    assert diagnose_groups(groups, members).by_group[1].enough


def test_equal_sized_groups_are_never_held_so_a_small_sampling_group_stays_short():
    groups, members = sized(test_negatives=[2] * 20, test_positives=[1] * 40)
    assert held_fixed_groups(groups, members) == frozenset()
    negatives = diagnose_groups(groups, members).by_group[1]
    assert (negatives.held_fixed, negatives.resampled_effective_groups) == (0, 20.0)
    assert not negatives.enough


def test_a_group_held_in_one_sampling_group_is_held_in_every_one_it_reaches():
    """The held group also holds one validation negative, as on the real data; and the 30
    validation singletons drop to 29 once it is held, so that sampling group falls short: the
    diagnostic is taken after every hold, not one sampling group at a time."""
    groups, members = sized(
        test_negatives=[40] + [1] * 40, validation_negatives=[(0, 1)] + [1] * 29
    )
    assert held_fixed_groups(groups, members) == {0}
    diagnostic = diagnose_groups(groups, members)
    validation = diagnostic.by_group[2]
    assert validation.group is Group.VALIDATION_NEGATIVES
    assert (validation.effective_groups, validation.held_fixed) == (30.0, 1)
    assert validation.resampled_effective_groups == 29.0 and not diagnostic.enough


@pytest.fixture(scope="module")
def community():
    """60 author groups of 2 per sampling group, the first 20 test-negative groups one community
    of 40: 8.2 effective test-negative groups, 40 once it is held fixed."""
    sample, inputs, sampling = paired(groups=60, size=2, fpr=0.3, merged=20, seed=11)
    return sample, inputs, bootstrap(sample, sources=SOURCES, seed=3, rounds=300)


def test_without_holding_the_community_the_world_would_be_too_few(community):
    sample, *_ = community
    sizes = Counter(sample.groups[r.id] for r in sample.sentinel.test if not r.label)
    assert effective_groups(sizes.values()) < MIN_EFFECTIVE_GROUPS


def test_a_held_group_is_in_every_round_once(community):
    sample, *_ = community
    data = _Data.of(sample)
    held = np.isin(data.group_of, data.held)
    assert held.sum() == 40
    rng = np.random.default_rng(0)
    for _ in range(20):
        weights = data.draw(rng)
        assert (weights[held] == 1).all()
        assert weights[~held].sum() == (~held).sum()  # the rest still draw as many as they hold


def test_the_diagnostic_and_result_say_what_was_held(community):
    _, _, result = community
    negatives = result.groups.by_group[1]
    assert negatives.group is Group.TEST_NEGATIVES
    assert negatives.held_fixed == 40
    assert negatives.effective_groups < MIN_EFFECTIVE_GROUPS <= negatives.resampled_effective_groups
    assert all(p.left_out is not None for p in result.points)
    assert all(t.left_out is not None for t in result.tests if t.testable)


def test_the_left_out_false_positive_rate_counts_only_conversations_outside_the_community(
    community,
):
    """By hand: validation holds no community conversation, so the thresholds do not move, and
    the left-out rate is the flagged negatives outside the community over the negatives there."""
    sample, inputs, result = community
    community_group = Counter(
        sample.groups[r.id] for r in sample.sentinel.test if not r.label
    ).most_common(1)[0][0]
    for name, configuration in (("sentinel", SENTINEL), ("d1", D1)):
        outside = [
            r for r in inputs[name].test if not r.label and sample.groups[r.id] != community_group
        ]
        for max_fpr in REPORTED_FPRS:
            threshold = threshold_at_fpr([r.scores for r in inputs[name].validation], max_fpr)
            flagged = sum(max(r.scores) >= threshold.threshold for r in outside)
            (point,) = [
                p
                for p in result.points
                if (p.configuration, p.max_fpr, p.slice, p.estimand)
                == (configuration, max_fpr, Slice.FULL, Estimand.FALSE_POSITIVE_RATE)
            ]
            assert point.left_out == pytest.approx(flagged / len(outside))


def test_with_nothing_held_there_is_no_left_out_estimate(clustered):
    *_, result = clustered
    assert not result.groups.any_held_fixed
    assert all(p.left_out is None for p in result.points)
    assert all(t.left_out is None for t in result.tests)


def test_a_result_with_held_groups_reads_back_equal(community, tmp_path):
    *_, result = community
    write_uncertainty(result, tmp_path / "u.json")
    assert read_uncertainty(tmp_path / "u.json") == result


@pytest.mark.parametrize("held", [True, False])
def test_a_left_out_estimate_that_does_not_match_what_was_held_is_refused(
    community, clustered, held
):
    result = community[2] if held else clustered[3]
    first, *rest = result.points
    changed = replace(first, left_out=None if held else 0.5)
    with pytest.raises(ValueError, match="decision-159"):
        replace(result, points=(changed, *rest))
