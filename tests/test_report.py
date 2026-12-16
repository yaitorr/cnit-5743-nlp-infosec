"""How the results page states a number: hand-checked values, edges and the greying rule."""

import math
import re
from dataclasses import replace

import pytest

from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    COMPARISON,
    FULL_SPLIT,
    Configuration,
    Grid,
    Population,
    Slice,
    SweepCurve,
    SweepFile,
    SweepMeta,
    SweepRow,
)
from grooming_eval.report import (
    MIN_N,
    REVIEW_BUDGET,
    REVIEW_BUDGET_RANGE,
    UNRELIABLE,
    Rate,
    caught,
    false_alarms,
    first_reviews,
    median_first_flag,
    missed,
    one_step_below,
    precision,
    reviews_per_thousand,
    second_reviews,
    share_caught_by,
    share_flagged_by,
    targets_by_threshold,
)


def test_a_rate_states_its_value_count_and_interval():
    rate = Rate(1092, 3737)
    assert rate.percent() == "29.2%"
    assert rate.counts() == "1,092 / 3,737"
    assert rate.interval() == "27.8–30.7"


@pytest.mark.parametrize(
    ("k", "n", "expected"),
    [
        # Worked by hand from the Wilson formula with z = 1.96.
        pytest.param(0, 10, (0.0, 0.2775), id="none-of-10"),
        pytest.param(10, 10, (0.7225, 1.0), id="all-of-10"),
        pytest.param(5, 10, (0.2366, 0.7634), id="half"),
    ],
)
def test_the_wilson_interval_matches_hand_values(k, n, expected):
    low, high = Rate(k, n).wilson()
    assert (round(low, 4), round(high, 4)) == expected


@pytest.mark.parametrize(("k", "n"), [(0, 3), (3, 3), (0, 1), (1, 1)])
def test_an_interval_at_none_or_all_ends_exactly_at_0_or_1(k, n):
    low, high = Rate(k, n).wilson()
    assert (low == 0.0) is (k == 0)
    assert (high == 1.0) is (k == n)


def test_a_narrow_interval_gets_enough_decimals_to_tell_its_bounds_apart():
    assert Rate(1067, 151391).interval() == "0.66–0.75"


def test_the_decimals_stop_at_three():
    assert Rate(1, 10**8).interval() == "0.000–0.000"


def test_the_minimum_is_ten_conversations():
    """The page's intro promises 10; this pins the constant to the promise."""
    assert MIN_N == 10


@pytest.mark.parametrize(("n", "marked"), [(MIN_N - 1, True), (MIN_N, False)])
def test_a_rate_under_the_minimum_is_marked_unreliable(n, marked):
    rate = Rate(1, n)
    assert rate.reliable is not marked
    assert rate.percent().endswith(UNRELIABLE) is marked


def test_an_interval_can_be_drawn_at_another_width():
    """The subset check's step 1 is judged at a Bonferroni width, not at 95%."""
    rate = Rate(65, 6289)
    assert rate.interval(2) == "0.81–1.32"  # 95%
    low, high = rate.wilson(2.734)
    assert rate.interval(2, z=2.734) == f"{100 * low:.2f}–{100 * high:.2f}"
    assert rate.interval(2, z=2.734) != rate.interval(2)


def test_one_step_below_holds_only_for_adjacent_floats():
    higher = 0.26726124191242445
    lower = math.nextafter(higher, -math.inf)
    assert one_step_below(lower, higher)
    assert not one_step_below(higher, higher)
    assert not one_step_below(math.nextafter(lower, -math.inf), higher)
    assert not one_step_below(higher, lower)  # above, not below


def test_a_rate_over_no_conversations_has_no_value_or_interval():
    rate = Rate(0, 0)
    assert (rate.value, rate.wilson(), rate.percent(), rate.interval()) == (None, None, "–", "")


def test_a_rate_per_thousand_reads_like_its_percent():
    assert Rate(1, 40).per_thousand() == "25.0"
    assert Rate(5, 10).interval(per=1000) == "236.6–763.4"  # the hand-worked half, per 1,000
    assert Rate(1, MIN_N - 1).per_thousand().endswith(UNRELIABLE)
    assert Rate(0, 0).per_thousand() == "–"


@pytest.mark.parametrize(("k", "n"), [(-1, 5), (6, 5)])
def test_an_impossible_rate_is_refused(k, n):
    with pytest.raises(ValueError):
        Rate(k, n)


CURVE = SweepCurve(
    configuration=Configuration(detector="d", score="s", aggregator="a"),
    evaluation=FULL_SPLIT,
    max_fpr=0.05,
    slice=Slice.FULL,
    messages_seen=(1, 2, 3, 4, 5),
    positives_flagged=(0, 1, 3, 3, 4),
    n_positives=10,
    negatives_flagged=(0, 0, 2, 2, 5),
    n_negatives=100,
)


def test_shares_by_a_message_read_the_curve_at_that_message():
    assert share_caught_by(CURVE, 3) == Rate(3, 10)
    assert share_flagged_by(CURVE, 5) == Rate(5, 100)


def test_a_message_off_the_curve_is_refused():
    with pytest.raises(ValueError, match="message 6"):
        share_caught_by(CURVE, 6)


@pytest.mark.parametrize(
    ("n_caught", "expected"),
    [
        pytest.param(4, 3, id="half-of-4-is-2-reached-at-message-3"),
        pytest.param(6, 3, id="half-of-6-is-3-also-reached-at-message-3"),
        pytest.param(7, 5, id="half-of-7-rounds-up-to-4-reached-at-message-5"),
        pytest.param(9, None, id="half-lies-past-the-curve"),
    ],
)
def test_the_median_first_flag_counts_flags_past_the_curve(n_caught, expected):
    """n_caught is the row's tp: a flag after the last message still counts toward the half."""
    assert median_first_flag(CURVE, n_caught) == expected


def test_nothing_caught_has_no_median():
    nothing = replace(CURVE, positives_flagged=(0, 0, 0, 0, 0))
    assert median_first_flag(nothing, 0) is None


@pytest.mark.parametrize("n_caught", [3, 11])
def test_a_catch_count_the_curve_rules_out_is_refused(n_caught):
    """Fewer than the curve's last count (4), or more than its 10 positives."""
    with pytest.raises(ValueError, match="n_caught"):
        median_first_flag(CURVE, n_caught)


# --- What review costs ---------------------------------------------------------------------------


CONFIG = Configuration(detector="sentinel", score="clipped", aggregator="skewness")


def a_row(*, tp, fp, fn, tn, max_fpr=0.05, threshold=0.5):
    """A full-split sweep row whose counts are all that matter here."""
    return SweepRow(
        configuration=CONFIG,
        evaluation=FULL_SPLIT,
        max_fpr=max_fpr,
        p_anchor=15,
        p=0.08,
        slice=Slice.FULL,
        threshold=threshold,
        near_tolerance=0.0,
        near_rule="highest_score",
        selection_n_flagged=0,
        selection_n_negatives=0,
        validation_n_flagged=0,
        validation_n_negatives=0,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        population=Population(negatives=fp + tn, positives=tp + fn),
        precision=0.0,
        recall=0.0,
        f1=0.0,
        speed=None,
        f_latency=0.0,
        n_near_positives=0,
        n_near_negatives=0,
    )


def test_review_load_counts_one_review_per_flag_and_a_second_per_catch():
    """1,000 conversations: 30 caught, 20 false alarms, 10 missed. Every flag is reviewed once (50),
    and each catch again before a report (30): 80 reviews (decision-92)."""
    row = a_row(tp=30, fp=20, fn=10, tn=940)
    assert first_reviews(row) == Rate(50, 1000)
    assert second_reviews(row) == Rate(30, 1000)
    assert reviews_per_thousand(row) == 80.0
    assert missed(row) == Rate(10, 40)


def test_review_load_is_per_thousand_conversations_not_per_thousand_flags():
    row = a_row(tp=3, fp=2, fn=1, tn=1994)
    assert reviews_per_thousand(row) == 4.0  # (5 first + 3 second) of 2,000


def subset_of(row):
    return replace(row, evaluation=COMPARISON, population=Population(negatives=9400, positives=40))


@pytest.mark.parametrize(
    ("helper", "corrected"),
    [
        (precision, "row.precision"),
        (first_reviews, "first_reviews_per_thousand"),
        (second_reviews, "second_reviews_per_thousand"),
        (reviews_per_thousand, "first_reviews_per_thousand"),
    ],
)
def test_count_based_helpers_refuse_a_subset_row_and_name_the_estimate(helper, corrected):
    """decision-115: on a subset row these counts would be uncorrected, about a third positive
    against 2.4% on test, so the helper refuses and names the corrected function."""
    full = a_row(tp=30, fp=20, fn=10, tn=940)
    helper(full)  # the same counts on a full-split row are fine
    with pytest.raises(ValueError, match=re.escape(corrected)):
        helper(subset_of(full))


@pytest.mark.parametrize("helper", [caught, false_alarms, missed])
def test_rates_within_one_label_take_a_subset_row_as_it_is(helper):
    """Recall and the false-alarm rate need no weight: each counts within one label."""
    full = a_row(tp=30, fp=20, fn=10, tn=940)
    assert helper(subset_of(full)) == helper(full)


def test_the_review_budget_is_decision_57s():
    """The page compares review load with these; this pins them to the decision."""
    assert (REVIEW_BUDGET, REVIEW_BUDGET_RANGE) == (25, (10, 50))


def test_targets_that_choose_one_threshold_share_a_row_in_grid_order():
    thresholds = {0.01: 0.3, 0.025: 0.2, 0.05: 0.1, 0.10: 0.1}
    rows = tuple(
        a_row(tp=t, fp=10 * t, fn=10 - t, tn=100, max_fpr=f, threshold=thresholds[f])
        for t, f in enumerate(thresholds, start=1)
    )
    sweep = SweepFile(
        schema=3,
        grid=Grid(
            max_fprs=tuple(thresholds), p_anchors=(15,), max_messages=10, slices=(Slice.FULL,)
        ),
        evaluation=FULL_SPLIT,
        sampling=None,
        meta=SweepMeta(
            dataset="synthetic",
            pins={},
            settings={},
            carve_out=CarveOutCounts(
                share=0.2,
                salt="s",
                n_groups=(1, 1),
                n_validation_groups=(1, 1),
                n_index_side=(1, 1),
                n_validation=(1, 1),
                largest_group=(1, 1),
            ),
            leakage=None,
            reported=(),
        ),
        rows=rows,
        curves=(),
    )
    groups = targets_by_threshold(sweep, CONFIG, Slice.FULL)
    assert [targets for targets, _ in groups] == [(0.01,), (0.025,), (0.05, 0.10)]
    assert [row for _, row in groups] == [rows[0], rows[1], rows[2]]  # a group's first target
