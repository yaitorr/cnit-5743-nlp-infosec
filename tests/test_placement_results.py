"""TASK-28's committed result: rows rebuilt from a sweep input and its committed sweep, checked
against the committed confusion counts, and read back. Every record and conversation is
synthetic (``subset_world``). The hand examples run as d1, which can flag from message 1.

The subset world's thresholds, read off its sweeps: on the capped subset 0.9 at 10% and 0.8 at
20%; on the uncapped full split 0.9 and 0.7. Test positives, with ``P1_EARLY`` replacing p1 on the
subset so the cap leaves a catch whose first marked line it cannot reach:

    id   scores                          length  flagged slice
    p0   0.9 at message 3, else 0         6      yes
    p1   0.85 at message 51 (P1_EARLY: 5) 55     yes (50 messages after the cap)
    p2   0.95                             1      no
    p3   0.1                              1      no
"""

import re
from dataclasses import replace
from fractions import Fraction
from types import SimpleNamespace

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    META,
    NEGATIVES,
    OTHER,
    REALIZED_VALIDATION,
    SMALL_BOTH,
    TEST,
    UNCAPPED,
    an_input,
    comparison_sampling,
    spike,
)

from grooming_eval import placement_results, report
from grooming_eval.data import Conversation, Message, Split
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    COMPARISON,
    FULL_SPLIT,
    Configuration,
    ReportedPoint,
    Slice,
    sweep_all,
)
from grooming_eval.metrics import FlagPlacement
from grooming_eval.placement_results import (
    PLACEMENT_SCHEMA,
    PlacementFile,
    PlacementInputs,
    PlacementRow,
    check_recorded,
    earliest_flag,
    placement_inputs,
    placement_rows,
    read_placement,
    write_placement,
)
from grooming_eval.report import Rate
from grooming_eval.subset_check import sweep_digest

D1 = Configuration(detector="d1", score="main", aggregator="max")
REPORTED = replace(
    META, reported=tuple(ReportedPoint(configuration=D1, max_fpr=f) for f in (0.1, 0.2))
)
P1_EARLY = replace(TEST[1], scores=tuple(spike(5, 0.85, 55)))
SUBSET_TEST = [TEST[0], P1_EARLY, *TEST[2:]]
LENGTHS = {r.id: len(r.scores) for r in TEST}
GROUPS = {"p0": "g", "p1": "g", "p2": "h", "p3": "i"} | {r.id: r.id for r in NEGATIVES}
SHA = "d" * 64


def subset_case():
    entry = an_input(REALIZED_VALIDATION, SUBSET_TEST, configuration=D1)
    sweep = sweep_all(
        [entry], meta=REPORTED, grid=SMALL_BOTH, evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )  # fmt: skip
    return entry, sweep


def full_case():
    entry = an_input(CARVE_OUT, TEST, configuration=D1)
    sweep = sweep_all([entry], meta=REPORTED, grid=UNCAPPED, evaluation=FULL_SPLIT, sampling=None)
    return entry, sweep


def inputs(first_suspicious, *, lengths=LENGTHS, groups=GROUPS):
    return PlacementInputs(
        first_suspicious=dict.fromkeys(LENGTHS) | first_suspicious, lengths=lengths, groups=groups
    )


def rows(entry, sweep, *, first_suspicious, **change):
    return placement_rows(entry, sweep, inputs(first_suspicious, **change))


def keyed(result):
    return {(r.max_fpr, r.slice): r.placement for r in result}


# --- By hand -------------------------------------------------------------------------------------
#
# Subset, capped at 50, earliest flag 1; first marked lines p0 2, p1 52, p2 1, p3 None.
# At 20% (threshold 0.8) p0 flags at 3, P1_EARLY at 5, p2 at 1; p3 is missed.
#   full slice:    p0 measured, at or after, chance (6 - 2 + 1) / 6 = 5/6
#                  p1 read to message 50, its marked line at 52: beyond reach
#                  p2 measured and forced (1 <= 1), chance 1
#                  tp 3 = 0 unmarked + 1 beyond reach + 2 measured; expected 11/6;
#                  groups g, h; median flag (3 + 1) / 2, median marked line (2 + 1) / 2
#   flagged slice: p0 and p1 only (p2 has one message): tp 2, 1 beyond reach, p0 measured
# At 10% (threshold 0.9) only p2 is caught: measured and forced on the full slice, none on the
# flagged one.
SUBSET_SUSPICIOUS = {"p0": 2, "p1": 52, "p2": 1}
SUBSET_METRIC = {
    (0.2, Slice.FULL): FlagPlacement(
        tp=3, n_unmarked=0, n_beyond_reach=1, n_measured=2, n_at_or_after=2, n_forced=1,
        expected_at_or_after=float(Fraction(5, 6) + 1), n_groups_measured=2,
        median_first_flag_measured=2.0, median_first_suspicious_measured=1.5,
        earliest_flag=1, prefix_cap=50,
    ),
    (0.2, Slice.FLAGGED): FlagPlacement(
        tp=2, n_unmarked=0, n_beyond_reach=1, n_measured=1, n_at_or_after=1, n_forced=0,
        expected_at_or_after=5 / 6, n_groups_measured=1,
        median_first_flag_measured=3.0, median_first_suspicious_measured=2.0,
        earliest_flag=1, prefix_cap=50,
    ),
    (0.1, Slice.FULL): FlagPlacement(
        tp=1, n_unmarked=0, n_beyond_reach=0, n_measured=1, n_at_or_after=1, n_forced=1,
        expected_at_or_after=1.0, n_groups_measured=1,
        median_first_flag_measured=1.0, median_first_suspicious_measured=1.0,
        earliest_flag=1, prefix_cap=50,
    ),
    (0.1, Slice.FLAGGED): FlagPlacement(
        tp=0, n_unmarked=0, n_beyond_reach=0, n_measured=0, n_at_or_after=0, n_forced=0,
        expected_at_or_after=0.0, n_groups_measured=0,
        median_first_flag_measured=None, median_first_suspicious_measured=None,
        earliest_flag=1, prefix_cap=50,
    ),
}  # fmt: skip
WITHHELD = dict(median_first_flag_measured=None, median_first_suspicious_measured=None)
SUBSET_EXPECTED = {key: replace(p, **WITHHELD) for key, p in SUBSET_METRIC.items()}
"""Every hand row measures fewer than ``MIN_N``, so the committed rows withhold their medians."""


def test_subset_rows_by_hand():
    """Coverage: all four positives are on the full slice, three marked (p3 is not); p0 and p1
    are on the flagged slice, both marked."""
    entry, sweep = subset_case()
    result = rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS)
    assert keyed(result) == SUBSET_EXPECTED
    assert {(r.configuration, r.evaluation, r.sweep_sha256) for r in result} == {
        (D1, COMPARISON, sweep_digest(sweep))
    }
    assert {(r.slice, r.n_positives, r.n_positives_marked) for r in result} == {
        (Slice.FULL, 4, 3),
        (Slice.FLAGGED, 2, 2),
    }


def test_a_flag_only_past_the_cap_is_a_miss_on_the_subset():
    """With p1 as it is (0.85 at message 51 only), the capped sweep misses it, and so do the rows:
    at 20% only p0 and p2 are caught, so nothing is beyond reach."""
    entry = an_input(REALIZED_VALIDATION, TEST, configuration=D1)
    sweep = sweep_all(
        [entry], meta=REPORTED, grid=SMALL_BOTH, evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )  # fmt: skip
    result = keyed(rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS))
    full, flagged = result[(0.2, Slice.FULL)], result[(0.2, Slice.FLAGGED)]
    assert (full.tp, full.n_beyond_reach, full.n_measured) == (2, 0, 2)
    assert (flagged.tp, flagged.n_beyond_reach, flagged.n_measured) == (1, 0, 1)


# Full split, no cap, earliest flag 1; first marked lines p0 2, p1 52, p2 None, p3 1.
# At 20% (threshold 0.7) p0 flags at 3, p1 at 51 (read past 50: no cap), p2 at 1.
#   p0 at or after, chance 5/6; p1 before its marked line, chance (55 - 52 + 1) / 55 = 4/55;
#   p2 unmarked. tp 3 = 1 + 0 + 2; expected 5/6 + 4/55 = 299/330; medians (3 + 51) / 2 and
#   (2 + 52) / 2. At 10% (threshold 0.9) only p2: unmarked, nothing measured.
FULL_SUSPICIOUS = {"p0": 2, "p1": 52, "p3": 1}


def test_full_split_rows_by_hand():
    entry, sweep = full_case()
    result = keyed(rows(entry, sweep, first_suspicious=FULL_SUSPICIOUS))
    assert set(result) == {(0.1, Slice.FULL), (0.2, Slice.FULL)}  # the grid's one slice
    assert result[(0.2, Slice.FULL)] == FlagPlacement(
        tp=3, n_unmarked=1, n_beyond_reach=0, n_measured=2, n_at_or_after=1, n_forced=0,
        expected_at_or_after=float(Fraction(299, 330)), n_groups_measured=1,
        median_first_flag_measured=None, median_first_suspicious_measured=None,
        earliest_flag=1, prefix_cap=None,
    )  # fmt: skip
    assert (result[(0.1, Slice.FULL)].tp, result[(0.1, Slice.FULL)].n_unmarked) == (1, 1)


def test_the_threshold_for_medians_is_the_reports():
    """The medians are withheld where the page greys shares: one constant, not a copy."""
    assert placement_results.MIN_N is report.MIN_N


def test_medians_are_kept_from_min_n_measured(monkeypatch):
    """With ``MIN_N`` at 1 every measured row keeps the metric's medians: the subset's full slice
    at 20% has (3 + 1) / 2 and (2 + 1) / 2; nothing measured still has none."""
    monkeypatch.setattr(placement_results, "MIN_N", 1)
    entry, sweep = subset_case()
    assert keyed(rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS)) == SUBSET_METRIC


def test_uncapped_medians_read_past_message_50(monkeypatch):
    """On the full split p1's flag at 51 counts: medians (3 + 51) / 2 and (2 + 52) / 2."""
    monkeypatch.setattr(placement_results, "MIN_N", 1)
    entry, sweep = full_case()
    row = keyed(rows(entry, sweep, first_suspicious=FULL_SUSPICIOUS))[(0.2, Slice.FULL)]
    assert (row.median_first_flag_measured, row.median_first_suspicious_measured) == (27.0, 27.0)


def test_medians_are_withheld_below_min_n_measured(monkeypatch):
    """At ``MIN_N`` 2 the full slice at 20% (2 measured) keeps them; 1 measured does not."""
    monkeypatch.setattr(placement_results, "MIN_N", 2)
    entry, sweep = subset_case()
    result = keyed(rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS))
    assert result[(0.2, Slice.FULL)].median_first_flag_measured == 2.0
    assert result[(0.2, Slice.FLAGGED)].median_first_flag_measured is None
    assert result[(0.1, Slice.FULL)].median_first_flag_measured is None


def test_full_split_coverage_by_hand():
    """Four positives on the full split, three marked (p2 is not)."""
    entry, sweep = full_case()
    result = rows(entry, sweep, first_suspicious=FULL_SUSPICIOUS)
    assert {(r.n_positives, r.n_positives_marked) for r in result} == {(4, 3)}


# --- Refusals ------------------------------------------------------------------------------------


def test_records_that_do_not_reproduce_the_committed_tp_are_refused():
    """At 10%, the first point checked, the committed (tp, fp, fn, tn) is (1, 2, 3, 4)."""
    entry, sweep = subset_case()
    without_p0 = replace(entry, test=entry.test[1:])  # another record set, same threshold
    with pytest.raises(ValueError, match=r"\(1, 2, 2, 4\), committed \(1, 2, 3, 4\)"):
        rows(without_p0, sweep, first_suspicious=SUBSET_SUSPICIOUS)


def test_a_missing_negative_is_refused_though_tp_is_unchanged():
    """n1 is never flagged, so dropping it leaves tp as it was and changes only tn."""
    entry, sweep = subset_case()
    without_n1 = replace(entry, test=[r for r in entry.test if r.id != "n1"])
    with pytest.raises(ValueError, match=r"\(1, 2, 3, 3\), committed \(1, 2, 3, 4\)"):
        rows(without_n1, sweep, first_suspicious=SUBSET_SUSPICIOUS)


def test_scores_that_are_not_one_per_message_read_are_refused():
    entry, sweep = subset_case()
    with pytest.raises(ValueError, match="conversation p0: 6 scores for 7 messages"):
        rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS, lengths=LENGTHS | {"p0": 7})


@pytest.mark.parametrize(
    "scores", [[0.0] * 7, [0.0] * 50], ids=["one more than the messages", "the cap's worth"]
)
def test_more_scores_than_messages_are_refused(scores):
    """p0 has 6 messages: neither its whole length nor the cap can explain 7 or 50 scores."""
    entry, sweep = subset_case()
    longer = replace(entry, test=[replace(entry.test[0], scores=tuple(scores)), *entry.test[1:]])
    with pytest.raises(ValueError, match=f"conversation p0: {len(scores)} scores for 6 messages"):
        rows(longer, sweep, first_suspicious=SUBSET_SUSPICIOUS)


def test_an_empty_conversation_is_read_as_zero_messages():
    """decision-3 keeps empty conversations: n3 emptied changes no placement count."""
    entry, _ = subset_case()
    with_empty = replace(
        entry, test=[replace(r, scores=()) if r.id == "n3" else r for r in entry.test]
    )
    sweep = sweep_all(
        [with_empty], meta=REPORTED, grid=SMALL_BOTH, evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )  # fmt: skip
    empty = inputs(SUBSET_SUSPICIOUS, lengths=LENGTHS | {"n3": 0})
    assert keyed(placement_rows(with_empty, sweep, empty)) == SUBSET_EXPECTED


def test_scores_already_capped_are_accepted():
    """d1's records hold scores up to the cap only; capping them again changes nothing."""
    entry, sweep = subset_case()
    capped = replace(entry, test=[replace(r, scores=r.scores[:50]) for r in entry.test])
    assert keyed(rows(capped, sweep, first_suspicious=SUBSET_SUSPICIOUS)) == SUBSET_EXPECTED


def test_a_configuration_the_sweep_does_not_report_is_refused():
    entry, sweep = subset_case()
    with pytest.raises(ValueError, match="reports no point"):
        rows(replace(entry, configuration=CONFIG), sweep, first_suspicious=SUBSET_SUSPICIOUS)


def test_only_the_entrys_own_configuration_is_computed():
    """A sweep reporting two configurations: the other's points and thresholds are not applied
    to this entry's records."""
    entry = an_input(REALIZED_VALIDATION, SUBSET_TEST, configuration=D1)
    other = an_input(REALIZED_VALIDATION, SUBSET_TEST, configuration=OTHER)
    both = replace(
        REPORTED, reported=(*REPORTED.reported, ReportedPoint(configuration=OTHER, max_fpr=0.1))
    )
    sweep = sweep_all(
        [entry, other], meta=both, grid=SMALL_BOTH, evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )  # fmt: skip
    result = rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS)
    assert keyed(result) == SUBSET_EXPECTED
    assert {r.configuration for r in result} == {D1}


def test_sentinels_floor_is_applied_and_refuses_flags_below_it():
    """The same records under Sentinel's skewness: p2 flags at message 1, which it cannot."""
    entry = an_input(REALIZED_VALIDATION, SUBSET_TEST, configuration=CONFIG)
    meta = replace(META, reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.2),))
    sweep = sweep_all(
        [entry], meta=meta, grid=SMALL_BOTH, evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )  # fmt: skip
    with pytest.raises(ValueError, match="flag"):
        rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS)


@pytest.mark.parametrize(
    ("configuration", "expected"),
    [
        (CONFIG, DEFAULT_MIN_SIZE_OF_SCORES),
        (D1, 1),
        (Configuration(detector="d1", score="other", aggregator="mean"), 1),
    ],
)
def test_earliest_flag_by_detector(configuration, expected):
    assert earliest_flag(configuration) == expected


@pytest.mark.parametrize(
    "configuration", [OTHER, Configuration(detector="cascade", score="s", aggregator="a")]
)
def test_an_unknown_floor_is_refused(configuration):
    """Sentinel's top3_mean has another floor, and a new detector has none known here."""
    with pytest.raises(ValueError, match="no known earliest flag"):
        earliest_flag(configuration)


@pytest.mark.parametrize("mapping", ["first_suspicious", "lengths", "groups"])
def test_a_test_record_missing_from_a_mapping_is_refused(mapping):
    """A dropped id must not pass as unmarked: tp would still match, and the share would shrink."""
    entry, sweep = subset_case()
    full = inputs(SUBSET_SUSPICIOUS)
    dropped = {k: v for k, v in getattr(full, mapping).items() if k != "p0"}
    with pytest.raises(KeyError, match="p0"):
        placement_rows(entry, sweep, full._replace(**{mapping: dropped}))


def test_committed_rows_that_disagree_across_anchors_are_refused():
    """A stand-in for the sweep, since ``SweepFile`` itself refuses such rows: the check guards a
    file read some other way."""
    entry, sweep = subset_case()
    (row,) = [r for r in sweep.rows if (r.max_fpr, r.slice) == (0.2, Slice.FULL)]
    doubled = SimpleNamespace(
        evaluation=sweep.evaluation,
        meta=sweep.meta,
        grid=sweep.grid,
        rows=(*sweep.rows, replace(row, p_anchor=row.p_anchor + 1, tp=row.tp - 1)),
    )
    with pytest.raises(ValueError, match="2 \\(threshold, counts\\) pairs"):
        rows(entry, doubled, first_suspicious=SUBSET_SUSPICIOUS)


def test_a_point_with_no_committed_row_is_refused():
    entry, sweep = subset_case()
    missing = SimpleNamespace(
        evaluation=sweep.evaluation,
        meta=sweep.meta,
        grid=sweep.grid,
        rows=tuple(r for r in sweep.rows if (r.max_fpr, r.slice) != (0.2, Slice.FLAGGED)),
    )
    with pytest.raises(ValueError, match="0 \\(threshold, counts\\) pairs"):
        rows(entry, missing, first_suspicious=SUBSET_SUSPICIOUS)


# --- The row, the file, and reading it back ------------------------------------------------------


def a_row(**change):
    values = dict(
        configuration=D1,
        evaluation=COMPARISON,
        max_fpr=0.2,
        slice=Slice.FULL,
        n_positives=4,
        n_positives_marked=3,
        sweep_sha256=SHA,
        placement=SUBSET_EXPECTED[(0.2, Slice.FULL)],
    )
    return PlacementRow(**(values | change))


def test_rates_by_hand():
    """2 of 2 measured at or after, 1 forced: the unforced rate is 1 of 1."""
    row = a_row()
    assert (row.share_rate.k, row.share_rate.n) == (2, 2)
    assert (row.unforced_rate.k, row.unforced_rate.n) == (1, 1)


def test_rates_with_every_measured_one_forced_or_nothing_measured_are_empty():
    """0 of 0, so the page greys them and gives no interval, rather than a confident 0%."""
    all_forced = a_row(max_fpr=0.1, placement=SUBSET_EXPECTED[(0.1, Slice.FULL)])
    nothing = a_row(
        max_fpr=0.1, slice=Slice.FLAGGED, placement=SUBSET_EXPECTED[(0.1, Slice.FLAGGED)]
    )
    assert all_forced.share_rate == Rate(1, 1)
    assert all_forced.unforced_rate == Rate(0, 0)
    assert nothing.share_rate == nothing.unforced_rate == Rate(0, 0)
    assert all_forced.unforced_rate.wilson() is None


def test_a_row_whose_placement_has_another_cap_is_refused():
    with pytest.raises(ValueError, match="capped at 50, but the evaluation at None"):
        a_row(evaluation=FULL_SPLIT)


def test_a_row_showing_medians_below_min_n_is_refused():
    with pytest.raises(ValueError, match="medians shown on 2 measured"):
        a_row(placement=SUBSET_METRIC[(0.2, Slice.FULL)])


def test_a_row_withholding_medians_from_min_n_is_refused(monkeypatch):
    monkeypatch.setattr(placement_results, "MIN_N", 2)
    with pytest.raises(ValueError, match="medians withheld on 2 measured"):
        a_row()


def test_a_row_whose_floor_is_not_its_detectors_is_refused():
    """Sentinel's rows on d1's floor: a floor too low, which no flag would contradict."""
    with pytest.raises(ValueError, match=f"can first flag at {DEFAULT_MIN_SIZE_OF_SCORES}, not 1"):
        a_row(configuration=CONFIG)


@pytest.mark.parametrize("digest", ["d" * 63, "D" * 64, "g" * 64])
def test_a_row_whose_digest_is_not_a_sha256_is_refused(digest):
    with pytest.raises(ValueError, match="not a SHA-256"):
        a_row(sweep_sha256=digest)


@pytest.mark.parametrize(
    ("positives", "marked"),
    [(2, 2), (4, 1), (4, 5)],
    ids=["fewer positives than tp", "fewer marked than marked catches", "more marked than all"],
)
def test_coverage_that_cannot_hold_the_catches_is_refused(positives, marked):
    """The row's placement has tp 3, all marked (2 measured, 1 beyond reach)."""
    with pytest.raises(ValueError, match="does not fit"):
        a_row(n_positives=positives, n_positives_marked=marked)


def test_a_file_holding_a_row_twice_is_refused():
    with pytest.raises(ValueError, match="held twice"):
        PlacementFile(schema=PLACEMENT_SCHEMA, rows=(a_row(), a_row()))


def test_a_file_with_another_schema_is_refused():
    with pytest.raises(ValueError, match="schema"):
        PlacementFile(schema=PLACEMENT_SCHEMA + 1, rows=())


def test_a_written_file_reads_back_equal_and_names_no_conversation(tmp_path):
    (subset_entry, subset), (full_entry, full) = subset_case(), full_case()
    result = PlacementFile(
        schema=PLACEMENT_SCHEMA,
        rows=(
            *rows(subset_entry, subset, first_suspicious=SUBSET_SUSPICIOUS),
            *rows(full_entry, full, first_suspicious=FULL_SUSPICIOUS),
        ),
    )
    path = tmp_path / "first_flag_placement.json"
    write_placement(result, path)
    assert read_placement(path) == result
    assert all(isinstance(r.slice, Slice) for r in read_placement(path).rows)
    text = path.read_text()
    assert not re.search(r'"[pnv]\d+"', text)  # no id (p0, n3, v10, ...) as a value
    assert not any(f'"{g}"' in text for g in set(GROUPS.values()) if len(g) == 1)


# --- From the loader's conversations ------------------------------------------------------------


def chat(cid, *authors, split=Split.TEST, suspicious=None):
    messages = tuple(
        Message(index=i, line=i, author=author, text="synthetic")
        for i, author in enumerate(authors, start=1)
    )
    return Conversation(
        id=cid, split=split, messages=messages, label=suspicious is not None, suspicious=suspicious
    )


def test_placement_inputs_by_hand():
    """t1's first marked message is the lowest index, not the first listed; t2 is judged with
    none marked and t3 unjudged, both None. t3 is empty (decision-3). v1 shares an author with
    t1, so validation joins test into one group; t2 stands alone."""
    conversations = {
        c.id: c
        for c in (
            chat("t1", "a", "b", "a", "b", "a", suspicious=frozenset({5, 3})),
            chat("t2", "c", "d", suspicious=frozenset()),
            chat("t3"),
            chat("v1", "e", "b", split=Split.VALIDATION),
            chat("other", "a"),  # not in the entry: ignored, and does not join t1's group
        )
    }
    entry = SimpleNamespace(
        validation=[SimpleNamespace(id="v1")],
        test=[SimpleNamespace(id=i) for i in ("t1", "t2", "t3")],
    )
    result = placement_inputs(entry, conversations)
    assert result.first_suspicious == {"t1": 3, "t2": None, "t3": None}
    assert result.lengths == {"t1": 5, "t2": 2, "t3": 0}
    assert set(result.groups) == {"t1", "t2", "t3", "v1"}
    assert result.groups["t1"] == result.groups["v1"]
    assert len({result.groups[i] for i in ("t1", "t2", "t3")}) == 3


def test_recorded_first_suspicious_messages_equal_to_the_loaders_pass():
    loader = inputs({"p0": 2, "p1": 52})
    check_recorded(loader, dict(loader.first_suspicious) | {"not-in-test": 4})


@pytest.mark.parametrize(
    "change", [{"p0": 3}, {"p0": None}, {"p3": 1}], ids=["moved", "lost", "gained"]
)
def test_a_run_that_recorded_other_first_suspicious_messages_is_refused(change):
    loader = inputs({"p0": 2, "p1": 52})
    (cid,) = change
    with pytest.raises(ValueError, match=f"1 conversations'.*\\['{cid}'\\]"):
        check_recorded(loader, dict(loader.first_suspicious) | change)


def test_several_differences_are_counted_and_three_named():
    loader = inputs({"p0": 2, "p1": 52, "p2": 1, "p3": 4})
    moved = {cid: first + 1 for cid, first in loader.first_suspicious.items() if first}
    with pytest.raises(ValueError, match=r"4 conversations'.*\['p0', 'p1', 'p2'\]$"):
        check_recorded(loader, dict(loader.first_suspicious) | moved)


def test_a_conversation_the_run_did_not_record_is_refused():
    loader = inputs({"p0": 2})
    with pytest.raises(KeyError, match="p0"):
        check_recorded(loader, {k: v for k, v in loader.first_suspicious.items() if k != "p0"})


def test_placement_inputs_refuse_a_record_with_no_conversation():
    entry = SimpleNamespace(validation=[], test=[SimpleNamespace(id="t9")])
    with pytest.raises(KeyError, match="t9"):
        placement_inputs(entry, {})


def test_a_file_with_shown_medians_reads_back_equal(tmp_path, monkeypatch):
    monkeypatch.setattr(placement_results, "MIN_N", 1)
    entry, sweep = subset_case()
    result = PlacementFile(
        schema=PLACEMENT_SCHEMA, rows=tuple(rows(entry, sweep, first_suspicious=SUBSET_SUSPICIOUS))
    )
    path = tmp_path / "first_flag_placement.json"
    write_placement(result, path)
    assert read_placement(path) == result
    assert any(r.placement.median_first_flag_measured == 2.0 for r in read_placement(path).rows)


def test_a_file_showing_medians_below_min_n_is_refused_on_read(tmp_path):
    path = tmp_path / "first_flag_placement.json"
    write_placement(PlacementFile(schema=PLACEMENT_SCHEMA, rows=(a_row(),)), path)
    edited = (
        path.read_text()
        .replace('"median_first_flag_measured": null', '"median_first_flag_measured": 2.0')
        .replace(
            '"median_first_suspicious_measured": null', '"median_first_suspicious_measured": 1.5'
        )
    )
    path.write_text(edited)
    with pytest.raises(ValueError, match="medians shown on 2 measured"):
        read_placement(path)


def test_a_file_read_back_is_checked_again(tmp_path):
    path = tmp_path / "first_flag_placement.json"
    write_placement(PlacementFile(schema=PLACEMENT_SCHEMA, rows=(a_row(),)), path)
    path.write_text(path.read_text().replace('"n_forced": 1', '"n_forced": 3'))
    with pytest.raises(ValueError, match="n_forced"):
        read_placement(path)
