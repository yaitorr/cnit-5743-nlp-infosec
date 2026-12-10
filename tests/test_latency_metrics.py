"""Latency-weighted F1 and detection-rate curves on hand-computed and generated flags (TASK-10).

The hand values follow Vogt et al. (2021): penalty(l) = -1 + 2 / (1 + exp(-p(l - 1))), Sec. 3.2.2,
with p = ln(3)/89 from Sec. 5.1. Inputs are labels and first-flag positions only, so nothing here
touches a dataset.
"""

import math
from fractions import Fraction
from statistics import mean

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.harness import first_flag
from grooming_eval.metrics import (
    DEFAULT_P,
    detection_curve,
    flag_rate_by_k,
    latency_f1,
    latency_penalty,
    p_from_anchor,
    population_estimate,
    speed,
    threshold_at_fpr,
)

# Hand-computed (and printed in docs/latency-metrics.md): penalty at message 45 with the default p.
PENALTY_45 = 0.2651
HAND_SPEED = 0.7349  # 1 - median(0, 0.2651, 0.5)
HAND_F_LATENCY = 0.5879  # 0.8 * 0.7349
FOUR_DP = 5e-5
K = 300  # the curve range for generated flags, all of which are at most 300

flag_positions = st.one_of(st.none(), st.integers(1, K))
labelled_flags = st.lists(st.tuples(st.booleans(), flag_positions), max_size=40)


def unzip(pairs):
    return [label for label, _ in pairs], [flag for _, flag in pairs]


# --- The penalty and its constant -----------------------------------------------------------------


def test_default_p_is_vogts_value():
    assert DEFAULT_P == pytest.approx(0.0123, abs=FOUR_DP)  # "p = ln(3)/(90 - 1) ≈ 0.0123"
    assert p_from_anchor(90) == DEFAULT_P


@pytest.mark.parametrize(
    ("latency", "expected"),
    [
        pytest.param(1, 0.0, id="first-message-costs-nothing"),
        pytest.param(45, PENALTY_45, id="hand-computed-at-45"),
        pytest.param(90, 0.5, id="half-at-the-anchor"),
    ],
)
def test_penalty_at_known_latencies(latency, expected):
    assert latency_penalty(latency) == pytest.approx(expected, abs=FOUR_DP)


def test_penalty_is_concave_so_it_lies_above_the_straight_line():
    """The line from (1, 0) to (90, 0.5) gives 0.5 * 44/89 ≈ 0.2472 at message 45."""
    assert latency_penalty(45) > 0.5 * 44 / 89


@given(st.integers(2, 100_000))
def test_anchor_puts_half_penalty_at_m(m):
    assert latency_penalty(m, p=p_from_anchor(m)) == pytest.approx(0.5)


@given(st.integers(1, 100_000), st.integers(1, 100_000))
def test_penalty_is_bounded_and_never_decreases(a, b):
    low, high = sorted((a, b))
    assert 0.0 <= latency_penalty(low) <= latency_penalty(high) <= 1.0


@pytest.mark.parametrize("m", [1, 0, -5])
def test_anchor_below_two_is_refused(m):
    with pytest.raises(ValueError, match="anchor m"):
        p_from_anchor(m)


@pytest.mark.parametrize("latency", [0, -1, 2.5, True], ids=["zero", "negative", "float", "bool"])
def test_latency_must_be_an_integer_of_at_least_one(latency):
    with pytest.raises(ValueError, match="latency"):
        latency_penalty(latency)


@pytest.mark.parametrize("p", [0.0, -0.1, math.nan, math.inf])
def test_penalty_constant_must_be_positive_and_finite(p):
    with pytest.raises(ValueError, match="penalty constant p"):
        latency_penalty(5, p=p)


# --- Speed ----------------------------------------------------------------------------------------


def test_speed_hand_example():
    assert speed([1, 45, 90]) == pytest.approx(HAND_SPEED, abs=FOUR_DP)


def test_speed_uses_the_median_not_the_mean():
    """A very late catch moves a mean but not a median. Here a mean would give 0.7450."""
    assert speed([1, 45, 1000]) == speed([1, 45, 90])
    mean_based = 1 - mean(latency_penalty(lat) for lat in [1, 45, 90])
    assert speed([1, 45, 90]) != pytest.approx(mean_based, abs=FOUR_DP)


def test_speed_with_an_even_count_averages_the_middle_two():
    assert speed([1, 90]) == pytest.approx(0.75)  # 1 - (0 + 0.5) / 2


def test_speed_ignores_order():
    assert speed([90, 1, 45]) == speed([1, 45, 90])


def test_single_catch_at_the_first_message_has_speed_one():
    assert speed([1]) == 1.0


def test_speed_of_no_catches_is_undefined():
    assert speed([]) is None


def test_speed_uses_the_given_p():
    assert speed([45], p=p_from_anchor(45)) == pytest.approx(0.5)


def test_speed_checks_p_even_with_no_catches():
    with pytest.raises(ValueError, match="penalty constant p"):
        speed([], p=-1)


# --- Latency-weighted F1 --------------------------------------------------------------------------


def hand_example():
    """Catches at 1, 1, 45, 45, 90, 90; one missed positive; two false alarms; five quiet negatives.

    The false alarms are at message 1 on purpose: if speed wrongly included them, the median penalty
    would fall from 0.2651 to about 0.1326.
    """
    positives = [(True, 1), (True, 1), (True, 45), (True, 45), (True, 90), (True, 90), (True, None)]
    negatives = [(False, 1), (False, 1)] + [(False, None)] * 5
    return unzip(positives + negatives)


def test_latency_f1_hand_example():
    result = latency_f1(*hand_example())
    assert (result.tp, result.fp, result.fn, result.tn) == (6, 2, 1, 5)
    assert result.precision == pytest.approx(6 / 8)
    assert result.recall == pytest.approx(6 / 7)
    assert result.f1 == pytest.approx(0.8)
    assert result.speed == pytest.approx(HAND_SPEED, abs=FOUR_DP)
    assert result.f_latency == pytest.approx(HAND_F_LATENCY, abs=FOUR_DP)


def test_false_alarm_positions_do_not_change_speed():
    labels, flags = hand_example()
    moved = [
        200 if (not label and flag is not None) else flag
        for label, flag in zip(labels, flags, strict=True)
    ]
    assert latency_f1(labels, moved).speed == latency_f1(labels, flags).speed


def test_single_true_positive_at_message_one():
    result = latency_f1([True, False], [1, None])
    assert result.speed == 1.0
    assert result.f_latency == result.f1 == 1.0


def test_no_true_positives_gives_undefined_speed_and_zero_f_latency():
    result = latency_f1([True, True, False], [None, None, 3])
    assert (result.tp, result.fp, result.fn, result.tn) == (0, 1, 2, 0)
    assert result.speed is None
    assert result.f1 == 0.0
    assert result.f_latency == 0.0


def test_no_flags_at_all_gives_zero_precision():
    result = latency_f1([True, False], [None, None])
    assert (result.precision, result.recall, result.f1) == (0.0, 0.0, 0.0)


def test_no_positives_gives_zero_recall_and_the_counts_show_why():
    result = latency_f1([False, False], [2, None])
    assert (result.precision, result.recall, result.f1) == (0.0, 0.0, 0.0)
    assert result.tp + result.fn == 0


def test_empty_positive_conversation_counts_as_a_miss():
    """A positive with no messages can never be flagged; dropping it would inflate recall."""
    assert latency_f1([True, True], [3, None]).recall == 0.5


def test_latency_f1_passes_p_through_to_speed():
    assert latency_f1([True], [45], p=p_from_anchor(45)).speed == pytest.approx(0.5)


def test_latency_f1_checks_p_even_with_no_catches():
    with pytest.raises(ValueError, match="penalty constant p"):
        latency_f1([True], [None], p=0)


@pytest.mark.parametrize(
    "labels",
    [
        pytest.param(np.array([True, False]), id="numpy-bools"),
        pytest.param([1, 0], id="ints"),
    ],
)
def test_labels_are_read_by_truth_value(labels):
    result = latency_f1(labels, [1, 2])
    assert (result.tp, result.fp) == (1, 1)


@given(labelled_flags)
def test_latency_f1_counts_and_bounds(pairs):
    labels, flags = unzip(pairs)
    result = latency_f1(labels, flags)
    assert result.tp + result.fn == labels.count(True)
    assert result.fp + result.tn == labels.count(False)
    assert result.tp + result.fp == sum(flag is not None for flag in flags)
    assert 0.0 <= result.f_latency <= result.f1 <= 1.0
    if result.precision and result.recall:
        harmonic = 2 * result.precision * result.recall / (result.precision + result.recall)
        assert result.f1 == pytest.approx(harmonic)
    if result.speed is None:
        assert result.tp == 0
    else:
        assert result.f_latency == pytest.approx(result.f1 * result.speed)


def test_latency_f1_refuses_mismatched_lengths():
    with pytest.raises(ValueError, match="length"):
        latency_f1([True, False], [1])


@pytest.mark.parametrize("bad", [0, -3, 2.0, True], ids=["zero", "negative", "float", "bool"])
def test_flag_positions_must_be_integers_of_at_least_one(bad):
    with pytest.raises(ValueError, match="index"):
        latency_f1([True, False], [None, bad])


# --- Threshold at a fixed false-positive rate -----------------------------------------------------


def negatives_with_maxima(maxima):
    """One score sequence per negative whose maximum is the given value, not in last place."""
    return [[min(value, 0.0), value, min(value, 0.0)] for value in maxima]


def distinct_hundredths():
    """100 negatives with distinct maxima 0.00, 0.01, ..., 0.99."""
    return [[i / 100] for i in range(100)]


def test_threshold_takes_the_lowest_value_with_the_same_selection_rate():
    """Maxima 0.9 (2), 0.7 (8), 0.0 (90), target 5%. Anything in (0.7, 0.9] flags the same two
    negatives (2%); the lowest of that range is the float just above 0.7. At 0.7 ten flag (10%)."""
    point = threshold_at_fpr(negatives_with_maxima([0.0] * 90 + [0.7] * 8 + [0.9] * 2), 0.05)
    assert point.threshold == math.nextafter(0.7, math.inf)
    assert (point.n_flagged, point.n_negatives) == (2, 100)
    assert point.fpr == pytest.approx(0.02)
    assert point.max_fpr == 0.05


def test_threshold_lands_on_the_target_when_no_tie_is_in_the_way():
    maxima = [0.0] * 90 + [i / 10 for i in range(1, 11)]  # 10 distinct values above the tie
    point = threshold_at_fpr(negatives_with_maxima(maxima), 0.05)
    assert point.n_flagged == 5  # 0.6 to 1.0
    assert point.threshold == math.nextafter(0.5, math.inf)


@pytest.mark.parametrize("max_fpr", [0.07, 0.29, 0.57])
def test_threshold_hits_a_target_that_is_exactly_reachable(max_fpr):
    """0.57 * 100 is 56.999... in floating point; a target of exactly k/n must still allow k."""
    assert threshold_at_fpr(distinct_hundredths(), max_fpr).n_flagged == round(max_fpr * 100)


def test_threshold_never_overshoots_a_target_just_below_a_reachable_rate():
    point = threshold_at_fpr(distinct_hundredths(), math.nextafter(0.05, 0.0))
    assert point.n_flagged == 4


def test_threshold_is_inclusive_like_first_flag():
    """When every negative fits, the threshold is the lowest maximum itself, and >= flags it."""
    point = threshold_at_fpr([[0.3, -1.0], [0.8]], 1.0)
    assert point.threshold == 0.3
    assert first_flag([0.3, -1.0], point.threshold) == 1
    assert point.fpr == 1.0


def test_zero_fpr_puts_the_threshold_just_above_the_top_score():
    point = threshold_at_fpr([[0.3], [0.8]], 0.0)
    assert point.threshold == math.nextafter(0.8, math.inf)
    assert point.n_flagged == 0


def test_empty_negatives_are_counted_but_never_flagged():
    point = threshold_at_fpr([[], [0.4], [0.9]], 1.0)
    assert (point.n_flagged, point.n_negatives) == (2, 3)


def test_an_infinite_top_score_can_be_allowed():
    point = threshold_at_fpr([[math.inf], [0.0]], 0.5)
    assert point.n_flagged == 1
    assert point.threshold == math.nextafter(0.0, math.inf)


@pytest.mark.parametrize(
    ("negatives", "max_fpr"),
    [
        pytest.param([[math.inf], [0.0]], 0.0, id="one-of-two"),
        pytest.param([[math.inf], [math.inf]], 0.4, id="all-infinite"),
    ],
)
def test_an_infinite_score_that_must_be_excluded_is_refused(negatives, max_fpr):
    with pytest.raises(ValueError, match="inf"):
        threshold_at_fpr(negatives, max_fpr)


def test_a_minus_infinite_lowest_maximum_gives_a_minus_infinite_threshold():
    """Every scored negative fits, so the threshold is their lowest maximum: -inf flags them all."""
    assert threshold_at_fpr([[-math.inf], [0.2]], 1.0).threshold == -math.inf


@pytest.mark.parametrize(
    "negatives", [pytest.param([], id="no-negatives"), pytest.param([[], []], id="no-scores")]
)
def test_threshold_needs_at_least_one_scored_negative(negatives):
    with pytest.raises(ValueError, match="no negative"):
        threshold_at_fpr(negatives, 0.05)


@pytest.mark.parametrize("max_fpr", [-0.01, 1.01, math.nan])
def test_threshold_refuses_a_rate_outside_zero_to_one(max_fpr):
    with pytest.raises(ValueError, match="max_fpr"):
        threshold_at_fpr([[0.1]], max_fpr)


@pytest.mark.parametrize(
    "scores",
    [[math.nan], [math.nan, 0.2], [0.2, math.nan]],
    ids=["only", "first", "last"],
)
def test_threshold_refuses_nan_scores(scores):
    with pytest.raises(ValueError, match="NaN"):
        threshold_at_fpr([[0.1], scores], 0.05)


tied_scores = st.sampled_from([-math.inf, -1.0, 0.0, 0.0, 0.0, 0.1, 0.5, 0.7, 0.9])
score_sequences = st.lists(st.one_of(tied_scores, st.floats(-10, 10)), max_size=5)


@st.composite
def negatives_and_target(draw):
    """Negatives with ties, and a target often exactly k/n or one float either side of it."""
    negatives = draw(st.lists(score_sequences, min_size=1, max_size=30).filter(any))
    k = draw(st.integers(0, len(negatives)))
    exact = k / len(negatives)
    target = draw(
        st.sampled_from([exact, math.nextafter(exact, 0.0), math.nextafter(exact, 1.0)]).filter(
            lambda t: 0.0 <= t <= 1.0
        )
        | st.floats(0.0, 1.0)
    )
    return negatives, target


@given(negatives_and_target())
def test_threshold_is_the_lowest_that_keeps_within_the_target(case):
    negatives, max_fpr = case
    point = threshold_at_fpr(negatives, max_fpr)
    flagged = [first_flag(scores, point.threshold) is not None for scores in negatives]
    assert point.n_flagged == sum(flagged)
    assert point.n_negatives == len(negatives)
    assert point.fpr <= max_fpr
    # Lowest: the next maximum below the threshold would flag more than the target allows, and the
    # threshold sits immediately above it.
    maxima = [max(s) for s in negatives if s]
    below = [m for m in maxima if m < point.threshold]
    if below:
        next_down = max(below)
        assert sum(m >= next_down for m in maxima) / len(negatives) > max_fpr
        assert point.threshold == math.nextafter(next_down, math.inf)
    else:
        assert point.threshold == min(maxima)


# --- Flag rates by messages seen ------------------------------------------------------------------


def test_flag_rate_by_k_counts_cumulatively():
    rates = flag_rate_by_k([1, 3, None, 3, 7], max_messages=5)
    assert rates.messages_seen == (1, 2, 3, 4, 5)
    assert rates.n_flagged == (1, 1, 3, 3, 3)
    assert rates.n_total == 5
    assert rates.rate == pytest.approx((0.2, 0.2, 0.6, 0.6, 0.6))


def test_flag_rate_by_k_works_on_a_negatives_only_group():
    """The benign-chat case (TASK-15): a false-positive curve needs no positives."""
    assert flag_rate_by_k([None, 2, None, None], max_messages=3).rate == (0.0, 0.25, 0.25)


@given(st.lists(flag_positions, min_size=1, max_size=40), st.integers(1, K))
def test_flag_rate_by_k_counts_every_flag_up_to_each_k(flags, max_messages):
    rates = flag_rate_by_k(flags, max_messages)
    assert rates.messages_seen == tuple(range(1, max_messages + 1))
    for k, n in zip(rates.messages_seen, rates.n_flagged, strict=True):
        assert n == sum(flag is not None and flag <= k for flag in flags)
    assert rates.n_total == len(flags)


def test_flag_rate_by_k_refuses_an_empty_group():
    with pytest.raises(ValueError, match="empty"):
        flag_rate_by_k([], max_messages=3)


@pytest.mark.parametrize("max_messages", [0, -1])
def test_flag_rate_by_k_refuses_a_range_below_one(max_messages):
    with pytest.raises(ValueError, match="max_messages"):
        flag_rate_by_k([1], max_messages)


def test_flag_rate_by_k_refuses_positions_below_one():
    with pytest.raises(ValueError, match="index"):
        flag_rate_by_k([0, 2], max_messages=3)


# --- Detection curve ------------------------------------------------------------------------------


def test_detection_curve_splits_by_label_over_a_shared_range():
    labels = [True, True, True, False, False]
    curve = detection_curve(labels, [2, None, 4, 1, None], max_messages=4)
    assert curve.positives.messages_seen == curve.negatives.messages_seen == (1, 2, 3, 4)
    assert curve.positives.n_flagged == (0, 1, 1, 2)
    assert curve.negatives.n_flagged == (1, 1, 1, 1)
    assert (curve.positives.n_total, curve.negatives.n_total) == (3, 2)


def test_a_short_unflagged_positive_stays_a_miss_at_every_k():
    """The denominator is every positive: one that ended unflagged still counts at message 10."""
    curve = detection_curve([True, True, False], [10, None, None], max_messages=10)
    assert set(curve.positives.rate[:9]) == {0.0}
    assert curve.positives.rate[9] == 0.5


def test_detection_curve_extends_flat_past_the_last_flag():
    curve = detection_curve([True, False], [2, None], max_messages=5)
    assert curve.positives.rate == (0.0, 1.0, 1.0, 1.0, 1.0)


def test_detection_curve_range_is_never_read_off_the_data():
    with pytest.raises(TypeError, match="max_messages"):
        detection_curve([True, False], [1, None])


@given(labelled_flags.filter(lambda p: {label for label, _ in p} == {True, False}))
def test_detection_curve_ends_at_recall_and_overall_fpr(pairs):
    labels, flags = unzip(pairs)
    curve = detection_curve(labels, flags, max_messages=K)
    result = latency_f1(labels, flags)
    assert curve.positives.rate[-1] == pytest.approx(result.recall)
    assert curve.negatives.rate[-1] == pytest.approx(result.fp / (result.fp + result.tn))


@pytest.mark.parametrize(
    "labels",
    [pytest.param([True, True], id="no-negatives"), pytest.param([False], id="no-positives")],
)
def test_detection_curve_needs_both_classes(labels):
    with pytest.raises(ValueError, match="empty"):
        detection_curve(labels, [None] * len(labels), max_messages=3)


def test_detection_curve_refuses_mismatched_lengths():
    with pytest.raises(ValueError, match="length"):
        detection_curve([True, False], [None], max_messages=3)


# --- The AC2 pipeline, end to end -----------------------------------------------------------------


def test_threshold_from_selection_negatives_then_curve_on_held_out():
    """Fix the threshold on selection negatives, apply it with first_flag, and draw the curve.

    In a run the selection negatives are the validation carve-out (decision-58). On them, the
    curve's last false-positive rate is the operating point's.
    On held-out conversations it is whatever the held-out scores give, here higher than the target.
    """
    selection_negatives = [[0.0, 0.1], [0.2, 0.9], [0.0], [0.3, 0.4], [0.0, 0.0, 0.6]]
    point = threshold_at_fpr(selection_negatives, 0.2)  # one of five may be flagged: the 0.9
    assert point.n_flagged == 1

    selection_flags = [first_flag(scores, point.threshold) for scores in selection_negatives]
    selection_curve = detection_curve([True] + [False] * 5, [1, *selection_flags], max_messages=3)
    assert selection_curve.negatives.rate[-1] == point.fpr

    held_out = {  # label: score sequences
        True: [[0.1, 0.7, 0.9], [0.0, 0.0, 0.0], [0.65]],
        False: [[0.0, 0.61], [0.1]],
    }
    labels = [label for label, group in held_out.items() for _ in group]
    flags = [first_flag(s, point.threshold) for group in held_out.values() for s in group]
    curve = detection_curve(labels, flags, max_messages=3)
    # The threshold is the float just above 0.6: 0.65 flags at message 1, 0.7 at message 2.
    assert curve.positives.n_flagged == (1, 2, 2)
    assert curve.negatives.n_flagged == (0, 1, 1)  # 0.61 flags at message 2: 50%, over the 20%


# --- The population estimate (decision-115) ------------------------------------------------------


def counts(tp, fp, fn, tn, caught_at=(1, 45, 90)):
    """A ``LatencyF1`` whose counts are as given; its rates come from ``latency_f1`` itself. The
    true positives are caught at ``caught_at``'s messages in turn, so speed is not 1 and
    ``F_latency`` is not F1: a test of ``F_latency`` can tell them apart."""
    labels = [True] * (tp + fn) + [False] * (fp + tn)
    caught = [caught_at[i % len(caught_at)] for i in range(tp)]
    flagged = [*caught, *[None] * fn, *[1] * fp, *[None] * tn]
    return latency_f1(labels, flagged)


def test_a_sampled_label_is_weighted_back_to_its_population():
    """30 of 40 positives caught (all positives scored); 5 of 100 scored negatives flagged, out of
    1,000: the 5 stand for 50. Precision 30 / 80; recall 3/4; F1 = 2·30 / (2·30 + 50 + 10) = 1/2."""
    metrics = counts(tp=30, fp=5, fn=10, tn=95)
    estimate = population_estimate(metrics, negatives=1_000, positives=40)
    assert metrics.speed < 1
    assert estimate.precision == 0.375
    assert estimate.f1 == 0.5
    assert estimate.f_latency == 0.5 * metrics.speed


@given(
    st.integers(1, 30),
    st.integers(0, 30),
    st.integers(0, 30),
    st.integers(1, 30),
    st.integers(0, 500),
    st.integers(0, 5_000),
)
def test_the_estimate_is_the_prevalence_correction_of_recall_and_fpr(
    tp, fp, fn, tn, more_pos, more_neg
):
    """Precision = R·N_pos / (R·N_pos + FPR·N_neg): the identity decision-115 rests on. The
    populations are any size at or above the counts, so the weights are rarely whole numbers."""
    metrics = counts(tp=tp, fp=fp, fn=fn, tn=tn)
    n_pos, n_neg = tp + fn + more_pos, fp + tn + more_neg
    estimate = population_estimate(metrics, negatives=n_neg, positives=n_pos)
    recall = Fraction(tp, tp + fn)
    fpr = Fraction(fp, fp + tn)
    expected = recall * n_pos / (recall * n_pos + fpr * n_neg)
    assert estimate.precision == float(expected)
    f1 = float(2 * expected * recall / (expected + recall))
    assert estimate.f1 == f1
    assert estimate.f_latency == f1 * metrics.speed


@given(
    st.integers(0, 30),
    st.integers(0, 30),
    st.integers(0, 30),
    st.integers(0, 30),
    st.lists(st.integers(1, 300), min_size=1, max_size=5),
)
def test_a_population_equal_to_the_counts_changes_nothing_bit_for_bit(tp, fp, fn, tn, caught_at):
    """A full-split row: f = 1, so the committed rows' numbers stay exactly as they are. Catches
    at varied messages make speed a non-trivial float, where F1 times speed rounded once and
    rounded twice differ."""
    metrics = counts(tp=tp, fp=fp, fn=fn, tn=tn, caught_at=tuple(caught_at))
    estimate = population_estimate(metrics, negatives=fp + tn, positives=tp + fn)
    assert (estimate.precision, estimate.f1, estimate.f_latency) == (
        metrics.precision,
        metrics.f1,
        metrics.f_latency,
    )


@pytest.mark.parametrize(
    ("tp", "fp", "fn", "tn", "expected"),
    [
        pytest.param(0, 0, 3, 7, (0.0, 0.0, 0.0), id="no-flags"),
        pytest.param(0, 4, 3, 7, (0.0, 0.0, 0.0), id="no-true-positives"),
    ],
)
def test_the_zero_rules_are_latency_f1_s(tp, fp, fn, tn, expected):
    """decision-43: 0.0 when a denominator is 0 or nothing was caught."""
    estimate = population_estimate(counts(tp, fp, fn, tn), negatives=100, positives=10)
    assert (estimate.precision, estimate.f1, estimate.f_latency) == expected


@pytest.mark.parametrize(
    ("negatives", "positives"),
    [
        pytest.param(9, 10, id="fewer-negatives-than-scored"),
        pytest.param(100, 3, id="fewer-positives-than-scored"),
    ],
)
def test_a_population_below_its_sample_is_refused(negatives, positives):
    with pytest.raises(ValueError):
        population_estimate(
            counts(tp=2, fp=1, fn=2, tn=9), negatives=negatives, positives=positives
        )


@pytest.mark.parametrize(
    ("sample", "population"),
    [
        pytest.param(
            dict(tp=0, fp=1, fn=0, tn=9), dict(negatives=100, positives=10), id="positives"
        ),
        pytest.param(
            dict(tp=2, fp=0, fn=2, tn=0), dict(negatives=100, positives=4), id="negatives"
        ),
    ],
)
def test_a_label_with_a_population_but_nothing_scored_is_refused(sample, population):
    """No scored conversation can stand for a population of its label."""
    with pytest.raises(ValueError):
        population_estimate(counts(**sample), **population)


def test_a_label_with_neither_population_nor_sample_is_allowed():
    """A slice with no negatives at all: nothing to weight, nothing to stand for."""
    estimate = population_estimate(counts(tp=2, fp=0, fn=2, tn=0), negatives=0, positives=4)
    assert (estimate.precision, estimate.f1) == (1.0, float(Fraction(2, 3)))
