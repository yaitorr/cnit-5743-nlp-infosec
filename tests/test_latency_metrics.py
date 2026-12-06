"""Latency-weighted F1 and detection-rate curves on hand-computed and generated flags (TASK-10).

The hand values follow Vogt et al. (2021): penalty(l) = -1 + 2 / (1 + exp(-p(l - 1))), Sec. 3.2.2,
with p = ln(3)/89 from Sec. 5.1. Inputs are labels and first-flag positions only, so nothing here
touches a dataset.
"""

import math
from statistics import mean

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
    speed,
    threshold_at_fpr,
)

# Hand-computed (and printed in docs/latency-metrics.md): penalty at message 45 with the default p.
PENALTY_45 = 0.2651
HAND_SPEED = 0.7349  # 1 - median(0, 0.2651, 0.5)
HAND_F_LATENCY = 0.5879  # 0.8 * 0.7349
FOUR_DP = 5e-5

flag_positions = st.one_of(st.none(), st.integers(1, 300))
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


def test_penalty_is_concave_so_halfway_costs_more_than_half():
    """Above the straight line from (1, 0) to (90, 0.5): a linear penalty would give 0.25 at 45."""
    assert latency_penalty(45) > 0.25


@given(st.integers(2, 100_000))
def test_anchor_puts_half_penalty_at_m(m):
    assert latency_penalty(m, p_from_anchor(m)) == pytest.approx(0.5)


@given(st.integers(1, 100_000), st.integers(1, 100_000))
def test_penalty_is_bounded_and_never_decreases(a, b):
    low, high = sorted((a, b))
    assert 0.0 <= latency_penalty(low) <= latency_penalty(high) <= 1.0


@pytest.mark.parametrize("m", [1, 0, -5])
def test_anchor_below_two_is_refused(m):
    with pytest.raises(ValueError, match="m"):
        p_from_anchor(m)


@pytest.mark.parametrize("latency", [0, -1])
def test_latency_below_one_is_refused(latency):
    with pytest.raises(ValueError, match="latency"):
        latency_penalty(latency)


@pytest.mark.parametrize("p", [0.0, -0.1, math.nan, math.inf])
def test_penalty_constant_must_be_positive_and_finite(p):
    with pytest.raises(ValueError, match="p"):
        latency_penalty(5, p)


# --- Speed ----------------------------------------------------------------------------------------


def test_speed_hand_example():
    assert speed([1, 45, 90]) == pytest.approx(HAND_SPEED, abs=FOUR_DP)


def test_speed_uses_the_median_not_the_mean():
    """A very late catch moves a mean but not a median."""
    assert speed([1, 45, 1000]) == speed([1, 45, 90])
    mean_based = 1 - mean(latency_penalty(lat) for lat in [1, 45, 90])
    assert mean_based == pytest.approx(0.7450, abs=FOUR_DP)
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
    assert (result.tp, result.fp, result.fn) == (6, 2, 1)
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
    assert (result.tp, result.fp, result.fn) == (0, 1, 2)
    assert result.speed is None
    assert result.f1 == 0.0
    assert result.f_latency == 0.0


def test_no_flags_at_all_gives_zero_precision():
    result = latency_f1([True, False], [None, None])
    assert (result.precision, result.recall, result.f1) == (0.0, 0.0, 0.0)


def test_no_positives_gives_zero_recall():
    result = latency_f1([False, False], [2, None])
    assert (result.precision, result.recall, result.f1) == (0.0, 0.0, 0.0)


def test_empty_positive_conversation_counts_as_a_miss():
    """A positive with no messages can never be flagged; dropping it would inflate recall."""
    assert latency_f1([True, True], [3, None]).recall == 0.5


def test_latency_f1_passes_p_through_to_speed():
    assert latency_f1([True], [45], p=p_from_anchor(45)).speed == pytest.approx(0.5)


@given(labelled_flags)
def test_latency_f1_counts_and_bounds(pairs):
    labels, flags = unzip(pairs)
    result = latency_f1(labels, flags)
    assert result.tp + result.fn == sum(labels)
    assert result.fp == sum(1 for label, flag in pairs if not label and flag is not None)
    assert 0.0 <= result.f_latency <= result.f1 <= 1.0
    if result.precision and result.recall:
        harmonic = 2 * result.precision * result.recall / (result.precision + result.recall)
        assert result.f1 == pytest.approx(harmonic)
    tp_latencies = [flag for label, flag in pairs if label and flag is not None]
    assert result.speed == speed(tp_latencies)


def test_latency_f1_refuses_mismatched_lengths():
    with pytest.raises(ValueError, match="length"):
        latency_f1([True, False], [1])


@pytest.mark.parametrize("bad", [0, -3])
def test_latency_f1_refuses_positions_below_one(bad):
    with pytest.raises(ValueError, match="position"):
        latency_f1([True], [bad])


# --- Threshold at a fixed false-positive rate -----------------------------------------------------


def negatives_with_maxima(maxima):
    """One score sequence per negative whose maximum is the given value, not in last place."""
    return [[min(value, 0.0), value, min(value, 0.0)] for value in maxima]


def test_threshold_skips_a_tie_that_would_overshoot():
    """90 negatives peak at 0.0, 8 at 0.7, 2 at 0.9. At 0.7 ten flag (10%), so 0.9 it is (2%)."""
    point = threshold_at_fpr(negatives_with_maxima([0.0] * 90 + [0.7] * 8 + [0.9] * 2), 0.05)
    assert point.threshold == 0.9
    assert (point.n_flagged, point.n_negatives) == (2, 100)
    assert point.fpr == pytest.approx(0.02)


def test_threshold_lands_on_the_target_when_no_tie_is_in_the_way():
    maxima = [0.0] * 90 + [0.1 * i for i in range(1, 11)]  # 10 distinct values above the tie
    point = threshold_at_fpr(negatives_with_maxima(maxima), 0.05)
    assert point.fpr == pytest.approx(0.05)
    assert point.threshold == pytest.approx(0.6)


def test_threshold_is_inclusive_like_first_flag():
    """A negative whose maximum equals the threshold is flagged, the rule first_flag applies."""
    point = threshold_at_fpr([[0.5], [0.2]], 0.5)
    assert point.threshold == 0.5
    assert first_flag([0.5], point.threshold) == 1
    assert point.n_flagged == 1


def test_zero_fpr_puts_the_threshold_just_above_the_top_score():
    point = threshold_at_fpr([[0.3], [0.8]], 0.0)
    assert point.threshold == math.nextafter(0.8, math.inf)
    assert point.n_flagged == 0


def test_full_fpr_puts_the_threshold_at_the_lowest_maximum():
    point = threshold_at_fpr([[0.3, -1.0], [0.8]], 1.0)
    assert point.threshold == 0.3
    assert point.fpr == 1.0


def test_empty_negatives_are_counted_but_never_flagged():
    point = threshold_at_fpr([[], [0.4], [0.9]], 1.0)
    assert (point.n_flagged, point.n_negatives) == (2, 3)


def test_infinite_top_score_cannot_be_excluded():
    with pytest.raises(ValueError, match="inf"):
        threshold_at_fpr([[math.inf], [0.0]], 0.0)


@pytest.mark.parametrize(
    "negatives", [pytest.param([], id="no-negatives"), pytest.param([[], []], id="no-scores")]
)
def test_threshold_needs_at_least_one_scored_negative(negatives):
    with pytest.raises(ValueError, match="negative"):
        threshold_at_fpr(negatives, 0.05)


@pytest.mark.parametrize("max_fpr", [-0.01, 1.01, math.nan])
def test_threshold_refuses_a_rate_outside_zero_to_one(max_fpr):
    with pytest.raises(ValueError, match="max_fpr"):
        threshold_at_fpr([[0.1]], max_fpr)


def test_threshold_refuses_nan_scores():
    with pytest.raises(ValueError, match="NaN"):
        threshold_at_fpr([[0.1], [0.2, math.nan]], 0.05)


tied_scores = st.sampled_from([-math.inf, -1.0, 0.0, 0.0, 0.0, 0.1, 0.5, 0.7, 0.9])
score_sequences = st.lists(st.one_of(tied_scores, st.floats(-10, 10)), max_size=5)


@given(
    st.lists(score_sequences, min_size=1, max_size=30).filter(any),
    st.floats(0.0, 1.0),
)
def test_threshold_is_the_lowest_that_keeps_within_the_target(negatives, max_fpr):
    point = threshold_at_fpr(negatives, max_fpr)
    flagged = [first_flag(scores, point.threshold) is not None for scores in negatives]
    assert point.n_flagged == sum(flagged)
    assert point.n_negatives == len(negatives)
    assert point.fpr == point.n_flagged / point.n_negatives <= max_fpr
    # Lowest: the next maximum below the threshold would flag more than the target allows.
    below = [max(s) for s in negatives if s and max(s) < point.threshold]
    if below:
        next_down = max(below)
        n_next = sum(1 for s in negatives if s and max(s) >= next_down)
        assert n_next / len(negatives) > max_fpr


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


@given(st.lists(flag_positions, min_size=1, max_size=40), st.integers(1, 300))
def test_flag_rate_by_k_properties(flags, max_messages):
    rates = flag_rate_by_k(flags, max_messages)
    assert rates.messages_seen == tuple(range(1, max_messages + 1))
    assert list(rates.n_flagged) == sorted(rates.n_flagged)
    assert rates.n_flagged[-1] == sum(1 for f in flags if f is not None and f <= max_messages)
    assert rates.rate == tuple(n / len(flags) for n in rates.n_flagged)


def test_flag_rate_by_k_refuses_an_empty_group():
    with pytest.raises(ValueError, match="empty"):
        flag_rate_by_k([], max_messages=3)


@pytest.mark.parametrize("max_messages", [0, -1])
def test_flag_rate_by_k_refuses_a_range_below_one(max_messages):
    with pytest.raises(ValueError, match="max_messages"):
        flag_rate_by_k([1], max_messages)


def test_flag_rate_by_k_refuses_positions_below_one():
    with pytest.raises(ValueError, match="position"):
        flag_rate_by_k([0, 2], max_messages=3)


# --- Detection curve ------------------------------------------------------------------------------


def test_detection_curve_splits_by_label_over_a_shared_range():
    labels = [True, True, True, False, False]
    curve = detection_curve(labels, [2, None, 4, 1, None])
    assert curve.positives.messages_seen == curve.negatives.messages_seen == (1, 2, 3, 4)
    assert curve.positives.n_flagged == (0, 1, 1, 2)
    assert curve.negatives.n_flagged == (1, 1, 1, 1)
    assert (curve.positives.n_total, curve.negatives.n_total) == (3, 2)


def test_a_short_unflagged_positive_stays_a_miss_at_every_k():
    """The denominator is every positive: one that ended at message 3 unflagged still counts."""
    curve = detection_curve([True, True, False], [10, None, None])
    assert set(curve.positives.rate[:9]) == {0.0}
    assert curve.positives.rate[9] == 0.5


def test_detection_curve_extends_flat_past_the_last_flag():
    curve = detection_curve([True, False], [2, None], max_messages=5)
    assert curve.positives.rate == (0.0, 1.0, 1.0, 1.0, 1.0)


def test_detection_curve_with_no_flags_has_one_point():
    curve = detection_curve([True, False], [None, None])
    assert curve.positives.messages_seen == (1,)
    assert curve.positives.rate == curve.negatives.rate == (0.0,)


@given(labelled_flags.filter(lambda p: {label for label, _ in p} == {True, False}))
def test_detection_curve_ends_at_recall_and_overall_fpr(pairs):
    labels, flags = unzip(pairs)
    curve = detection_curve(labels, flags)
    result = latency_f1(labels, flags)
    assert curve.positives.rate[-1] == pytest.approx(result.recall)
    assert curve.negatives.rate[-1] == pytest.approx(result.fp / labels.count(False))


@pytest.mark.parametrize(
    "labels",
    [pytest.param([True, True], id="no-negatives"), pytest.param([False], id="no-positives")],
)
def test_detection_curve_needs_both_classes(labels):
    with pytest.raises(ValueError, match="empty"):
        detection_curve(labels, [None] * len(labels))


def test_detection_curve_refuses_mismatched_lengths():
    with pytest.raises(ValueError, match="length"):
        detection_curve([True, False], [None])
