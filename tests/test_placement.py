"""Where first flags land against the first labelled suspicious message, and chance (TASK-28).

Hand values follow decision-174: a measured true positive with n messages read, first labelled
message s and earliest possible flag f lands at or after s by chance with probability
(n - max(s, f) + 1) / (n - f + 1). Inputs are plain values only, so nothing here touches a dataset.
"""

from dataclasses import asdict, replace
from fractions import Fraction
from statistics import median

import pytest
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.metrics import FlagPlacement, flag_placement, latency_f1

# --- Hand-computed example A: d1-like, can flag from message 1, no cap ----------------------------
#
# row  label  flag  s     n   group  what it is
#  1   pos    3     5     10  "a"    before s;      chance (10 - 5 + 1) / 10 = 6/10
#  2   pos    5     5     8   "a"    at s;          chance (8 - 5 + 1) / 8   = 4/8
#  3   pos    7     2     7   "b"    after s;       chance (7 - 2 + 1) / 7   = 6/7
#  4   pos    4     None  9   "c"    no marked line: unmarked
#  5   pos    None  3     6   "d"    missed: ignored
#  6   neg    2     None  5   "e"    false positive: ignored
#  7   neg    None  None  0   "f"    an empty conversation (decision-3): ignored
#
# tp 4 = 1 unmarked + 0 beyond reach + 3 measured; 2 at or after; none forced (no s <= 1).
# expected = 6/10 + 4/8 + 6/7 = (42 + 35 + 60) / 70 = 137/70. Measured groups: a, b = 2.
A = dict(
    labels=[True, True, True, True, True, False, False],
    flagged_at=[3, 5, 7, 4, None, 2, None],
    first_suspicious=[5, 5, 2, None, 3, None, None],
    lengths=[10, 8, 7, 9, 6, 5, 0],
    groups=["a", "a", "b", "c", "d", "e", "f"],
)
A_EXPECTED = Fraction(137, 70)

# --- Hand-computed example B: Sentinel-like, cannot flag before message 10, cap 50 ----------------
#
# row  label  flag  s   n   what it is
#  1   pos    12    4   20  s <= f: forced, after;   chance (20 - 10 + 1) / 11 = 1
#  2   pos    10    10  15  s == f: forced, at;      chance (15 - 10 + 1) / 6  = 1
#  3   pos    14    15  20  before s;                chance (20 - 15 + 1) / 11 = 6/11
#  4   pos    30    25  40  after s;                 chance (40 - 25 + 1) / 31 = 16/31
#  5   pos    20    60  50  s past the cap: beyond reach
#
# tp 5 = 0 unmarked + 1 beyond reach + 4 measured; 3 at or after (rows 1, 2, 4); 2 forced.
# expected = 1 + 1 + 6/11 + 16/31 = 2 + 362/341 = 1044/341.
# Without the forced rows: share (3 - 2) / (4 - 2) = 1/2, baseline (1044/341 - 2) / 2 = 181/341.
# Row 3 is the example in decision-174: over messages 1..20 its chance would be 6/20, not 6/11.
B = dict(
    labels=[True, True, True, True, True],
    flagged_at=[12, 10, 14, 30, 20],
    first_suspicious=[4, 10, 15, 25, 60],
    lengths=[20, 15, 20, 40, 50],
)
B_EXPECTED = Fraction(1044, 341)


def placement_a(**changes):
    return flag_placement(**{**A, **changes}, earliest_flag=1, prefix_cap=None)


def placement_b(**changes):
    return flag_placement(**{**B, **changes}, earliest_flag=10, prefix_cap=50)


# --- Example A ------------------------------------------------------------------------------------


def test_example_a_sorts_the_true_positives():
    result = placement_a()
    assert (result.tp, result.n_unmarked, result.n_beyond_reach, result.n_measured) == (4, 1, 0, 3)
    assert (result.n_at_or_after, result.n_forced) == (2, 0)


def test_a_flag_at_the_first_marked_message_counts_as_at_or_after():
    """Row 2 alone: flag 5, s 5."""
    result = flag_placement([True], [5], [5], [8], earliest_flag=1, prefix_cap=None)
    assert (result.n_measured, result.n_at_or_after) == (1, 1)


def test_a_flag_one_message_before_counts_as_before():
    result = flag_placement([True], [4], [5], [8], earliest_flag=1, prefix_cap=None)
    assert (result.n_measured, result.n_at_or_after) == (1, 0)


def test_example_a_share_and_baseline():
    result = placement_a()
    assert result.share == 2 / 3
    assert result.expected_at_or_after == float(A_EXPECTED)
    assert result.baseline == float(A_EXPECTED) / 3


def test_example_a_with_nothing_forced_has_the_same_unforced_pair():
    result = placement_a()
    assert result.unforced_share == result.share
    assert result.unforced_baseline == result.baseline


def test_example_a_medians_are_over_the_measured_only():
    """Measured flags 3, 5, 7 and s 5, 5, 2: the unmarked row's flag 4 and the missed row's s 3
    are not counted."""
    result = placement_a()
    assert result.median_first_flag_measured == 5
    assert result.median_first_suspicious_measured == 5


def test_example_a_counts_groups_among_the_measured_only():
    """Measured rows are in groups a, a and b; c (unmarked), d (missed) and e, f (negatives) do
    not count."""
    assert placement_a().n_groups_measured == 2


def test_without_group_keys_the_group_count_is_none():
    assert placement_a(groups=None).n_groups_measured is None


def test_the_result_carries_its_floor_and_cap():
    result = placement_a()
    assert (result.earliest_flag, result.prefix_cap) == (1, None)


# --- Example B ------------------------------------------------------------------------------------


def test_example_b_sorts_the_true_positives():
    result = placement_b()
    assert (result.tp, result.n_unmarked, result.n_beyond_reach, result.n_measured) == (5, 0, 1, 4)
    assert (result.n_at_or_after, result.n_forced) == (3, 2)


def test_example_b_baseline_starts_at_the_earliest_possible_flag():
    result = placement_b()
    assert result.expected_at_or_after == float(B_EXPECTED)
    assert result.share == 3 / 4
    assert result.baseline == float(B_EXPECTED) / 4


def test_example_b_unforced_pair_leaves_the_forced_rows_out():
    result = placement_b()
    assert result.unforced_share == 1 / 2
    assert result.unforced_baseline == pytest.approx(181 / 341, rel=1e-15)


def test_example_b_medians_of_an_even_count_end_in_a_half():
    """Measured flags 10, 12, 14, 30 and s 4, 10, 15, 25."""
    result = placement_b()
    assert result.median_first_flag_measured == 13.0
    assert result.median_first_suspicious_measured == 12.5


@pytest.mark.parametrize(
    ("s", "n", "chance"),
    [
        pytest.param(3, 20, Fraction(1), id="s-below-f-is-certain"),
        pytest.param(10, 20, Fraction(1), id="s-at-f-is-certain"),
        pytest.param(11, 20, Fraction(10, 11), id="s-just-past-f"),
        pytest.param(20, 20, Fraction(1, 11), id="s-on-the-last-message"),
        pytest.param(10, 10, Fraction(1), id="only-one-message-can-flag"),
    ],
)
def test_one_conversations_chance_with_a_floor_of_ten(s, n, chance):
    """Flags can land on n - 10 + 1 messages; max(s, 10)..n of them are at or after s."""
    result = flag_placement([True], [n], [s], [n], earliest_flag=10, prefix_cap=None)
    assert result.expected_at_or_after == float(chance)
    assert result.n_forced == (1 if s <= 10 else 0)


def test_a_marked_line_on_the_cap_itself_is_measured_not_beyond_reach():
    result = flag_placement([True], [12], [50], [50], earliest_flag=10, prefix_cap=50)
    assert (result.n_beyond_reach, result.n_measured, result.n_at_or_after) == (0, 1, 0)


def test_the_expectation_is_summed_exactly_and_rounded_once():
    """1/2 + 1/2 + 2/3 = 5/3 exactly, 1.6666666666666667; summing the floats, with sum() or
    math.fsum alike, gives 1.6666666666666665."""
    result = flag_placement(
        [True, True, True], [2, 2, 3], [2, 2, 2], [2, 2, 3], earliest_flag=1, prefix_cap=None
    )
    assert result.expected_at_or_after == float(Fraction(5, 3))


# --- Nothing measured -----------------------------------------------------------------------------


def test_no_true_positives_gives_no_share_baseline_or_medians():
    result = flag_placement(
        [True, False], [None, 3], [2, None], [5, 5], earliest_flag=1, prefix_cap=None
    )
    assert result.tp == 0
    assert result.n_measured == 0
    assert result.share is None
    assert result.baseline is None
    assert result.median_first_flag_measured is None
    assert result.median_first_suspicious_measured is None
    assert result.unforced_share is None
    assert result.unforced_baseline is None


def test_only_unmarked_true_positives_are_counted_but_not_measured():
    result = flag_placement(
        [True, True], [2, 3], [None, None], [4, 4], earliest_flag=1, prefix_cap=None
    )
    assert (result.tp, result.n_unmarked, result.n_measured) == (2, 2, 0)
    assert result.share is None


def test_every_measured_one_forced_leaves_no_unforced_pair():
    result = flag_placement([True], [12], [3], [20], earliest_flag=10, prefix_cap=None)
    assert result.share == 1.0
    assert result.baseline == 1.0
    assert result.unforced_share is None
    assert result.unforced_baseline is None


def test_empty_inputs_are_allowed():
    result = flag_placement([], [], [], [], earliest_flag=1, prefix_cap=None)
    assert result.tp == 0


def test_an_empty_positive_is_a_miss():
    result = flag_placement([True], [None], [None], [0], earliest_flag=1, prefix_cap=None)
    assert result.tp == 0


# --- Labels ---------------------------------------------------------------------------------------


def test_labels_are_read_by_truth_value():
    result = placement_a(labels=[1, 1, 1, 1, 1, 0, 0])
    assert result == placement_a()


def test_tp_matches_latency_f1_on_the_same_flags():
    assert placement_a().tp == latency_f1(A["labels"], A["flagged_at"]).tp


# --- Refused inputs -------------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["labels", "flagged_at", "first_suspicious", "lengths", "groups"])
def test_sequences_of_different_lengths_are_refused(field):
    with pytest.raises(ValueError):
        placement_a(**{field: A[field][:-1]})


BAD_POSITIONS = pytest.mark.parametrize(
    "bad", [0, -2, 2.0, True], ids=["zero", "negative", "float", "bool"]
)
# Every row is checked, not only true positives: refusals are tried on rows of each kind.
# FLAGGED_ROWS gives the label of a flagged row; ANY_ROW gives (label, flag) for all four kinds.
FLAGGED_ROWS = pytest.mark.parametrize("label", [True, False], ids=["true-pos", "false-pos"])
ANY_ROW = pytest.mark.parametrize(
    ("label", "flag"),
    [(True, 3), (True, None), (False, 3), (False, None)],
    ids=["true-pos", "missed-pos", "false-pos", "true-neg"],
)


@BAD_POSITIONS
@FLAGGED_ROWS
def test_flag_positions_must_be_integers_of_at_least_one(bad, label):
    with pytest.raises(ValueError):
        flag_placement([label], [bad], [None], [5], earliest_flag=1, prefix_cap=None)


@BAD_POSITIONS
@ANY_ROW
def test_first_suspicious_positions_must_be_integers_of_at_least_one(bad, label, flag):
    with pytest.raises(ValueError):
        flag_placement([label], [flag], [bad], [5], earliest_flag=1, prefix_cap=None)


@pytest.mark.parametrize("bad", [-1, 5.0, True], ids=["negative", "float", "bool"])
def test_lengths_must_be_integers_of_at_least_zero(bad):
    with pytest.raises(ValueError):
        flag_placement([False], [None], [None], [bad], earliest_flag=1, prefix_cap=None)


@pytest.mark.parametrize("bad", [0, -1, 1.0, True], ids=["zero", "negative", "float", "bool"])
def test_earliest_flag_must_be_an_integer_of_at_least_one(bad):
    with pytest.raises(ValueError):
        flag_placement([True], [3], [2], [5], earliest_flag=bad, prefix_cap=None)


@pytest.mark.parametrize("bad", [0, -1, 50.0, True], ids=["zero", "negative", "float", "bool"])
def test_prefix_cap_must_be_an_integer_of_at_least_one_or_none(bad):
    """An empty row, so no length can exceed the cap: only the cap's own check can refuse it."""
    with pytest.raises(ValueError):
        flag_placement([False], [None], [None], [0], earliest_flag=1, prefix_cap=bad)


def test_a_cap_below_the_earliest_possible_flag_is_refused():
    """Nothing could ever be flagged: the wrong floor or cap was passed."""
    with pytest.raises(ValueError):
        flag_placement([], [], [], [], earliest_flag=10, prefix_cap=5)


@ANY_ROW
def test_a_length_past_the_cap_is_refused(label, flag):
    """The caller cut the scores but not the lengths: a silent error without this check. The
    first suspicious message (20) and any flag (12) lie inside the cap, so no other check (the
    result's median bounds included) can refuse the row."""
    with pytest.raises(ValueError):
        flag_placement(
            [label], [None if flag is None else 12], [20], [60], earliest_flag=10, prefix_cap=50
        )


@FLAGGED_ROWS
def test_a_flag_past_its_length_is_refused_on_every_row(label):
    with pytest.raises(ValueError):
        flag_placement([label], [6], [None], [5], earliest_flag=1, prefix_cap=None)


def test_a_flag_on_an_empty_conversation_is_refused():
    with pytest.raises(ValueError):
        flag_placement([False], [1], [None], [0], earliest_flag=1, prefix_cap=None)


@FLAGGED_ROWS
def test_a_flag_before_the_earliest_possible_flag_is_refused_on_every_row(label):
    """Sentinel cannot flag before message 10: a flag at 9 means the wrong detector or floor."""
    with pytest.raises(ValueError):
        flag_placement([label], [9], [None], [20], earliest_flag=10, prefix_cap=None)


@ANY_ROW
def test_a_marked_line_past_the_length_is_refused_without_a_cap(label, flag):
    with pytest.raises(ValueError):
        flag_placement([label], [flag], [8], [5], earliest_flag=1, prefix_cap=None)


@ANY_ROW
def test_a_marked_line_past_a_length_below_the_cap_is_refused(label, flag):
    """Past the end of a 30-message conversation, not past the cap: misaligned rows."""
    with pytest.raises(ValueError):
        flag_placement([label], [flag], [35], [30], earliest_flag=1, prefix_cap=50)


@pytest.mark.parametrize("label", [True, False], ids=["missed-pos", "true-neg"])
def test_a_marked_line_on_an_empty_conversation_is_refused(label):
    with pytest.raises(ValueError):
        flag_placement([label], [None], [1], [0], earliest_flag=1, prefix_cap=None)


def test_a_negative_with_a_marked_line_is_not_refused():
    """Whether labelled lines imply a positive is the dataset's rule, not this module's."""
    result = flag_placement([False], [None], [2], [5], earliest_flag=1, prefix_cap=None)
    assert result.tp == 0


# --- FlagPlacement checks itself ------------------------------------------------------------------


def test_a_result_survives_a_round_trip_through_a_dict():
    for result in (placement_a(), placement_b()):
        assert FlagPlacement(**asdict(result)) == result


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"n_unmarked": 2}, id="groups-do-not-add-up-to-tp"),
        # Sums to tp (-1 + 0 + 5 = 4) and keeps every bound, so only the sign check refuses it.
        pytest.param({"n_unmarked": -1, "n_measured": 5}, id="negative-count"),
        pytest.param({"tp": 4.0}, id="float-count"),  # 4.0 == 4, so only the type check
        pytest.param({"n_forced": True}, id="bool-count"),  # True == 1 keeps every bound
        pytest.param({"n_at_or_after": 4}, id="more-at-or-after-than-measured"),
        pytest.param({"expected_at_or_after": 3.5}, id="expectation-above-measured"),
        # NaN fails a range check written with <=, so this also covers the finiteness check.
        pytest.param({"expected_at_or_after": float("nan")}, id="expectation-not-finite"),
        pytest.param({"n_groups_measured": 4}, id="more-groups-than-measured"),
        pytest.param({"n_groups_measured": 0}, id="no-group-for-measured-rows"),
        pytest.param({"median_first_flag_measured": None}, id="flag-median-alone-withheld"),
        pytest.param(
            {"median_first_suspicious_measured": None}, id="suspicious-median-alone-withheld"
        ),
        pytest.param({"median_first_suspicious_measured": 0.5}, id="suspicious-median-below-one"),
        pytest.param({"n_unmarked": 0, "n_beyond_reach": 1}, id="beyond-reach-without-a-cap"),
        pytest.param({"earliest_flag": 0}, id="floor-below-one"),
        pytest.param({"earliest_flag": True}, id="floor-a-bool"),  # True == 1, so only the type
    ],
)
def test_an_inconsistent_example_a_is_refused(changes):
    with pytest.raises(ValueError):
        replace(placement_a(), **changes)


@pytest.mark.parametrize(
    "changes",
    [
        # Forced 2 > 1 at or after, while 2 <= 3.06 expected <= 4 measured: only that rule breaks.
        pytest.param({"n_at_or_after": 1}, id="more-forced-than-at-or-after"),
        pytest.param({"prefix_cap": 5}, id="cap-below-floor"),
        pytest.param({"prefix_cap": 50.0}, id="cap-a-float"),
        pytest.param({"median_first_flag_measured": 50.5}, id="flag-median-past-the-cap"),
    ],
)
def test_an_inconsistent_example_b_is_refused(changes):
    with pytest.raises(ValueError):
        replace(placement_b(), **changes)


def test_forced_rows_cannot_exceed_the_expectation():
    """Each forced row adds exactly 1 to the expectation, so it is at least n_forced."""
    with pytest.raises(ValueError):
        replace(placement_b(), expected_at_or_after=1.5)


def test_both_medians_withheld_on_measured_rows_are_accepted():
    """A reader may withhold the medians of a few conversations (decision-178): both, not one."""
    withheld = replace(
        placement_a(), median_first_flag_measured=None, median_first_suspicious_measured=None
    )
    assert withheld.median_first_flag_measured is None  # built without raising
    assert FlagPlacement(**asdict(withheld)) == withheld  # and survives the dict round trip


def test_a_median_flag_below_the_floor_is_refused():
    with pytest.raises(ValueError):
        replace(placement_b(), median_first_flag_measured=9.5)


@pytest.mark.parametrize(
    "median", ["median_first_flag_measured", "median_first_suspicious_measured"]
)
def test_medians_on_nothing_measured_are_refused(median):
    empty = flag_placement([], [], [], [], earliest_flag=1, prefix_cap=None)
    with pytest.raises(ValueError):
        replace(empty, **{median: 3.0})


# --- Generated inputs against a brute-force count -------------------------------------------------


@st.composite
def evaluations(draw):
    """Rows the contract accepts, for a floor of 1 or 10 and no cap or a cap of 50."""
    floor = draw(st.sampled_from([1, 10]))
    cap = draw(st.sampled_from([None, 50]))
    rows = []
    for _ in range(draw(st.integers(0, 25))):
        n = draw(st.integers(0, 80))
        if cap is not None:
            n = min(n, cap)
        flag = draw(st.one_of(st.none(), st.integers(floor, n))) if n >= floor else None
        reach = n + 20 if cap is not None and n == cap else n  # past n only beyond the cap
        s = draw(st.one_of(st.none(), st.integers(1, reach))) if n else None
        rows.append((draw(st.booleans()), flag, s, n, draw(st.integers(0, 3))))
    return floor, cap, rows, draw(st.booleans())


def brute_force(floor, cap, rows):
    """Count by enumerating every message a chance flag could land on. A row is forced when
    every such message is at or after s: chance placement is certain, derived, not s <= floor."""
    tp = unmarked = beyond = at_or_after = forced = 0
    expected = Fraction(0)
    measured_groups, measured_flags, measured_firsts = set(), [], []
    for label, flag, s, n, group in rows:
        if not label or flag is None:
            continue
        tp += 1
        if s is None:
            unmarked += 1
        elif cap is not None and s > cap:
            beyond += 1
        else:
            places = range(floor, n + 1)
            at_or_after += flag >= s
            forced += all(place >= s for place in places)
            expected += Fraction(sum(place >= s for place in places), len(places))
            measured_groups.add(group)
            measured_flags.append(flag)
            measured_firsts.append(s)
    counts = dict(
        tp=tp,
        n_unmarked=unmarked,
        n_beyond_reach=beyond,
        n_measured=len(measured_flags),
        n_at_or_after=at_or_after,
        n_forced=forced,
        n_groups_measured=len(measured_groups),
        median_first_flag_measured=median(measured_flags) if measured_flags else None,
        median_first_suspicious_measured=median(measured_firsts) if measured_firsts else None,
    )
    return counts, expected


@given(evaluations())
def test_generated_inputs_match_a_brute_force_count(evaluation):
    floor, cap, rows, with_groups = evaluation
    columns = (
        [list(column) for column in zip(*rows, strict=True)] if rows else [[] for _ in range(5)]
    )
    labels, flags, firsts, lengths, groups = columns
    result = flag_placement(
        labels,
        flags,
        firsts,
        lengths,
        earliest_flag=floor,
        prefix_cap=cap,
        groups=groups if with_groups else None,
    )
    oracle, expected = brute_force(floor, cap, rows)
    if not with_groups:
        oracle["n_groups_measured"] = None
    assert {key: getattr(result, key) for key in oracle} == oracle
    assert result.expected_at_or_after == float(expected)
    assert result.tp == latency_f1(labels, flags).tp
    measured, forced, at_or_after = (oracle[k] for k in ("n_measured", "n_forced", "n_at_or_after"))
    if measured:
        assert result.share == pytest.approx(float(Fraction(at_or_after, measured)), rel=1e-12)
        assert result.baseline == pytest.approx(float(expected / measured), rel=1e-12)
    if measured > forced:
        unforced = measured - forced
        assert result.unforced_share == pytest.approx((at_or_after - forced) / unforced, rel=1e-12)
        assert result.unforced_baseline == pytest.approx(
            float((expected - forced) / unforced), rel=1e-12
        )
