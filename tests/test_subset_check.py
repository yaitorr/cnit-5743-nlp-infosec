"""The full-versus-subset check (TASK-39 AC #3, decision-124), on tests/subset_world.py's sweep
files and on hand-built cells whose intervals can be checked on paper. Every id is synthetic."""

import copy
import json
from dataclasses import replace

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    META,
    REALIZED,
    REALIZED_VALIDATION,
    SMALL_BOTH,
    TEST,
    UNCAPPED_BOTH,
    UNREADABLE,
    an_input,
    comparison_sampling,
    counts_file,
)

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    FULL_SPLIT,
    ReportedPoint,
    Slice,
    read_sweep,
    subset_sampling,
    sweep_all,
    write_sweep,
)
from grooming_eval.report import Rate
from grooming_eval.subset_check import (
    PointCheck,
    Z,
    check_document,
    check_from_document,
    sample_check,
    subset_check,
    sweep_digest,
)

REPORTED = replace(META, reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.1),))
EVERY_TEST = [*TEST, UNREADABLE]  # step 1 keeps what d1 could not read (decision-116)
IDS = {r.id for r in [*EVERY_TEST, *CARVE_OUT]}


def check_sampling(counts=None):
    return subset_sampling(counts or counts_file(), REALIZED, unreadable=set(), failed=set())


def full(test=EVERY_TEST, validation=CARVE_OUT):
    return sweep_all(
        [an_input(validation, test)],
        meta=REPORTED,
        grid=UNCAPPED_BOTH,
        evaluation=FULL_SPLIT,
        sampling=None,
    )


def sample(test=EVERY_TEST, sampling=None):
    return sweep_all(
        [an_input(CARVE_OUT, test)],
        meta=REPORTED,
        grid=UNCAPPED_BOTH,
        evaluation=CHECK_SAMPLE,
        sampling=sampling or check_sampling(),
    )


def capped(sampling=None, test=TEST):
    return sweep_all(
        [an_input(CARVE_OUT, test)],
        meta=REPORTED,
        grid=SMALL_BOTH,
        evaluation=CHECK_CAP,
        sampling=sampling or comparison_sampling(),
    )


def comparison(sampling=None, test=TEST, validation=REALIZED_VALIDATION):
    return sweep_all(
        [an_input(validation, test)],
        meta=REPORTED,
        grid=SMALL_BOTH,
        evaluation=COMPARISON,
        sampling=sampling or comparison_sampling(),
    )


def with_scores(records, cid, scores):
    return [replace(r, scores=tuple(scores)) if r.id == cid else r for r in records]


def point(**counts):
    """A step-1 cell built by hand; ``counts`` override a cell that passes."""
    base = dict(
        configuration=CONFIG,
        max_fpr=0.05,
        slice=Slice.FULL,
        reported=True,
        all_positives_reached=False,
        full_tp=900,
        full_n_positives=1000,
        full_fp=50,
        full_n_negatives=1000,
        sample_tp=90,
        sample_n_positives=100,
        sample_fp=5,
        sample_n_negatives=100,
        full_precision=0.9,
        sample_precision=0.9,
    )
    return PointCheck(**(base | counts))


# --- One cell (decision-124) --------------------------------------------------------------------


def test_with_every_positive_reached_the_true_positives_must_be_equal():
    assert point(all_positives_reached=True, full_tp=90, full_n_positives=100).tp_equal is True
    assert point(all_positives_reached=True, full_tp=91, full_n_positives=100).tp_equal is False


def test_a_run_that_stopped_short_of_the_positives_has_no_exact_criterion():
    assert point(all_positives_reached=False).tp_equal is None


def test_the_full_splits_rate_must_lie_in_the_samples_wilson_interval():
    """50 of 100 has a 95% Wilson interval of about 0.40 to 0.60: the full split's 0.9 lies
    outside it, its 0.55 inside. The bounds are report.Rate.wilson's."""
    low, high = Rate(k=50, n=100).wilson(Z)
    assert low < 0.55 < high and not low < 0.9 < high  # the paper check of the claim above
    assert point(sample_tp=50).recall_in_interval is False
    assert point(sample_tp=50, full_tp=550).recall_in_interval is True
    assert point(sample_fp=20).fpr_in_interval is False
    assert point(sample_fp=5).fpr_in_interval is True


def test_without_every_positive_a_cell_passes_on_both_intervals():
    assert point().passed is True
    assert point(sample_tp=50).passed is False  # recall outside
    assert point(sample_fp=20).passed is False  # false-positive rate outside


def test_with_every_positive_a_cell_passes_on_exact_true_positives_and_the_fpr_interval():
    """The exact test replaces the recall interval, which it implies."""
    reached = dict(all_positives_reached=True, full_tp=90, full_n_positives=100)
    assert point(**reached).passed is True
    assert point(**(reached | {"full_tp": 89})).passed is False
    assert point(**(reached | {"sample_fp": 20})).passed is False


def test_precision_never_decides_a_cell():
    """Corrected precision has no interval yet (TASK-37 AC #5): reported, never gating."""
    assert point(sample_precision=0.1).passed is True


# --- Step 1 against the full split --------------------------------------------------------------


def test_step_1_on_the_same_conversations_and_thresholds_passes():
    check = sample_check(full(), sample())
    assert check.differences == ()
    assert all(p.all_positives_reached for p in check.points)  # 4 of 4 realized
    assert all(p.tp_equal for p in check.points)
    assert check.passed is True


def test_step_1_has_a_cell_for_every_configuration_rate_and_slice():
    check = sample_check(full(), sample())
    cells = {(p.configuration, p.max_fpr, p.slice) for p in check.points}
    assert cells == {
        (CONFIG, rate, slice_) for rate in (0.1, 0.2) for slice_ in (Slice.FULL, Slice.FLAGGED)
    }
    assert {p.max_fpr for p in check.points if p.reported} == {0.1}


def test_a_threshold_that_differs_from_the_full_split_fails_as_itself():
    """A cache or noise-floor drift since the full split shows as a named setting, not as an
    unexplained gap in true positives (decision-124, point 3)."""
    drifted = with_scores(CARVE_OUT, "v9", [0.75])  # 1.0 -> 0.75: the 10% threshold moves to 0.8
    check = sample_check(full(validation=drifted), sample())
    assert ("threshold", 0.1) in {(d.setting, d.max_fpr) for d in check.differences}
    assert check.passed is False


def test_a_gap_at_a_reported_point_fails_the_check():
    """p3 scores 0.1 in the full split; a sample where it flags has one more true positive."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.99])))
    reported = [p for p in check.points if p.reported and p.slice is Slice.FULL]
    assert [p.tp_equal for p in reported] == [False]
    assert check.passed is False


def test_a_gap_only_at_a_point_that_is_not_reported_does_not_fail_the_check():
    """Only decision-76's points gate (decision-124, point 2). p3 at 0.85 flags under the 20%
    threshold (just above 0.7) but not the reported 10% one (just above 0.9): the 20% cells
    differ from the full split, and the check still passes."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.85])))
    failing = {(p.max_fpr, p.reported) for p in check.points if not p.passed}
    assert failing == {(0.2, False)}
    assert check.passed is True


def test_a_run_short_of_the_positives_is_judged_on_intervals():
    counts = copy.deepcopy(counts_file())
    counts["groups"][Group.TEST_POSITIVES.value]["population"]["full"]["conversations"] = 5
    check = sample_check(full(), sample(sampling=check_sampling(counts)))
    assert not any(p.all_positives_reached for p in check.points)
    assert all(p.tp_equal is None for p in check.points)


def test_step_1_refuses_files_in_the_wrong_places():
    with pytest.raises(ValueError):
        sample_check(sample(), sample())
    with pytest.raises(ValueError):
        sample_check(full(), full())


def test_the_check_carries_the_samples_floor_label():
    """decision-106: a sample below the floor is labelled as such wherever it is reported."""
    check = sample_check(full(), sample())
    assert check.below_floor == sample().below_floor


# --- Inputs, digests and the document -----------------------------------------------------------


def test_a_sweeps_digest_is_the_same_for_the_file_written_and_read_back(tmp_path):
    path = tmp_path / "check_sample_sweep.json"
    sweep_file = sample()
    write_sweep(sweep_file, path)
    assert sweep_digest(read_sweep(path)) == sweep_digest(sweep_file)
    assert len(sweep_digest(sweep_file)) == 64


def test_different_sweeps_have_different_digests():
    assert sweep_digest(sample()) != sweep_digest(full())


def test_the_check_records_what_it_checked():
    """So a check of a rehearsal or a stale cache cannot pass for the real one (decision-118's
    gate file attests a check document)."""
    full_file, sample_file = full(), sample()
    inputs = sample_check(full_file, sample_file).inputs
    assert inputs.full_sha256 == sweep_digest(full_file)
    assert inputs.sample_sha256 == sweep_digest(sample_file)
    assert inputs.capped_sha256 is None and inputs.comparison_sha256 is None
    groups = sample_file.sampling.groups
    assert dict(inputs.realized) == {g: c.realized for g, c in groups.items()}
    assert dict(inputs.realized_ids_sha256) == {g: c.realized_ids_sha256 for g, c in groups.items()}


def test_a_check_document_reads_back_to_the_same_check():
    check = sample_check(full(), sample())
    document = json.loads(json.dumps(check_document(check)))
    assert check_from_document(document) == check


def test_a_check_document_whose_verdict_contradicts_its_counts_is_refused():
    """The verdict is recomputed on reading, so a hand-edited "passed" cannot stand."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.99])))
    document = json.loads(json.dumps(check_document(check)))
    assert document["passed"] is False
    document["passed"] = True
    with pytest.raises(ValueError, match="passed"):
        check_from_document(document)


def test_a_check_document_of_another_kind_or_schema_is_refused():
    document = check_document(sample_check(full(), sample()))
    for key, value in (("kind", "sweep"), ("schema", 999)):
        with pytest.raises(ValueError):
            check_from_document(document | {key: value})


def test_a_check_document_holds_no_conversation_id():
    """Counts and digests only (decision-122): no id appears anywhere in it."""
    check = subset_check(full(), sample(), capped(), comparison())

    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for k, v in value.items():
                yield from strings(k)
                yield from strings(v)
        elif isinstance(value, list | tuple):
            for v in value:
                yield from strings(v)

    found = set(strings(json.loads(json.dumps(check_document(check)))))
    assert found.isdisjoint(IDS)


# --- Steps 2 and 3 ------------------------------------------------------------------------------


def test_steps_2_and_3_report_what_the_cap_and_the_threshold_change():
    check = subset_check(full(), sample(), capped(), comparison())
    cap = {(c.max_fpr, c.slice): c for c in check.cap_change}
    threshold = {(c.max_fpr, c.slice): c for c in check.threshold_change}
    # Step 2 leaves n6 out (a short conversation, so in the full slice only) and keeps the full
    # split's thresholds.
    full_slice = [c for c in cap.values() if c.slice is Slice.FULL]
    assert all(c.n_negatives_after == c.n_negatives_before - 1 for c in full_slice)
    assert all(c.threshold_after == c.threshold_before for c in cap.values())
    # p1's only high score is at message 51: caught uncapped, lost capped.
    assert cap[0.2, Slice.FULL].tp_before == cap[0.2, Slice.FULL].tp_after + 1
    # Step 3 sets the 20% threshold on 11 capped validation negatives: just above 0.8, where the
    # whole uncapped carve-out puts it just above 0.7 (subset_world's docstring).
    change = threshold[0.2, Slice.FULL]
    assert change.threshold_before < 0.8 < change.threshold_after < 0.9


def test_the_check_reports_the_exclusions_size_per_group():
    check = subset_check(full(), sample(), capped(), comparison())
    assert dict(check.excluded) == {
        Group.TEST_POSITIVES: (0, 0),
        Group.TEST_NEGATIVES: (1, 0),  # n6, unreadable
        Group.VALIDATION_NEGATIVES: (0, 0),
    }


def test_steps_2_and_3_must_share_one_sampling():
    """Different left-out lists would compare different samples."""
    other = comparison_sampling(failed={"n5"})
    test = [r for r in TEST if r.id != "n5"]
    with pytest.raises(ValueError, match="sampling"):
        subset_check(full(), sample(), capped(), comparison(sampling=other, test=test))


def test_the_whole_check_refuses_files_in_the_wrong_places():
    with pytest.raises(ValueError):
        subset_check(full(), sample(), comparison(), capped())
