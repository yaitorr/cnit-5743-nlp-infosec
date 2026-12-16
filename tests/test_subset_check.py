"""The full-versus-subset check (TASK-39 AC #3, decision-124), on tests/subset_world.py's records
and on hand-built cells whose intervals can be checked on paper. Every id is synthetic.

The full split here holds three test negatives the subset never realized (``n7``..``n9``, scoring
0.1), as the real full split holds thousands, so the full and the sample differ in every
negative count and a check that read one side twice, or swapped them, would be caught. With the
world's thresholds (subset_world's docstring) the cell at 10%, full slice, is:

* full split: 1 of 4 positives (p2), 3 of 10 negatives (n0, n2, n6);
* step 1: 1 of 4 positives, 3 of 7 negatives.
"""

import copy
import hashlib
import json
import re
from dataclasses import asdict, replace
from statistics import NormalDist

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    META,
    OTHER,
    REALIZED,
    REALIZED_VALIDATION,
    SMALL_BOTH,
    TEST,
    UNCAPPED_BOTH,
    UNREADABLE,
    comparison_sampling,
    counts_file,
    rec,
)

from grooming_eval import evaluation
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import SUBSET_VERSION, Group
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    EARLY_ANCHOR,
    FULL_SPLIT,
    HIGHEST_SCORE,
    NearRule,
    ReportedPoint,
    Slice,
    SweepInput,
    read_sweep,
    subset_sampling,
    sweep_all,
    write_sweep,
)
from grooming_eval.report import Z_95, Rate
from grooming_eval.subset_check import (
    ALPHA,
    CHECK_KIND,
    CHECK_SCHEMA,
    INTERVAL,
    PointCheck,
    bonferroni_z,
    check_document,
    check_from_document,
    sample_check,
    step_rows,
    subset_check,
    sweep_digest,
)

ANCHORS = (15, 90)
UNCAPPED = replace(UNCAPPED_BOTH, p_anchors=ANCHORS)
CAPPED = replace(SMALL_BOTH, p_anchors=ANCHORS)
REPORTED = replace(META, reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.1),))
EVERY_TEST = [*TEST, UNREADABLE]  # step 1 keeps what d1 could not read (decision-116)
UNREALIZED = [rec(f"n{k}", [0.1]) for k in range(7, 10)]  # in the full split only
IDS = {r.id for r in [*EVERY_TEST, *UNREALIZED, *CARVE_OUT]}


def sweep_input(validation, test, *, configuration=CONFIG, near_tolerance=0.0, near=HIGHEST_SCORE):
    return SweepInput(
        configuration=configuration,
        validation=validation,
        test=test,
        near_tolerance=near_tolerance,
        near=near,
    )


def check_sampling(counts=None, realized=REALIZED):
    return subset_sampling(counts or counts_file(), realized, unreadable=set(), failed=set())


def full(validation=CARVE_OUT, meta=REPORTED, **changes):
    return sweep_all(
        [sweep_input(validation, [*EVERY_TEST, *UNREALIZED], **changes)],
        meta=meta,
        grid=UNCAPPED,
        evaluation=FULL_SPLIT,
        sampling=None,
    )


def sample(test=EVERY_TEST, sampling=None, grid=UNCAPPED, meta=REPORTED, **changes):
    return sweep_all(
        [sweep_input(CARVE_OUT, test, **changes)],
        meta=meta,
        grid=grid,
        evaluation=CHECK_SAMPLE,
        sampling=sampling or check_sampling(),
    )


def capped():
    return sweep_all(
        [sweep_input(CARVE_OUT, TEST)],
        meta=REPORTED,
        grid=CAPPED,
        evaluation=CHECK_CAP,
        sampling=comparison_sampling(),
    )


def comparison(sampling=None, test=TEST):
    return sweep_all(
        [sweep_input(REALIZED_VALIDATION, test)],
        meta=REPORTED,
        grid=CAPPED,
        evaluation=COMPARISON,
        sampling=sampling or comparison_sampling(),
    )


def with_scores(records, cid, scores):
    return [replace(r, scores=tuple(scores)) if r.id == cid else r for r in records]


def cell(check, max_fpr, slice_=Slice.FULL):
    (match,) = [p for p in check.points if (p.max_fpr, p.slice) == (max_fpr, slice_)]
    return match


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
        z=Z_95,
    )
    return PointCheck(**(base | counts))


# --- One cell (decision-124) --------------------------------------------------------------------


def test_with_every_positive_reached_the_true_positives_must_be_equal():
    assert point(all_positives_reached=True, full_tp=90, full_n_positives=100).tp_equal is True
    assert point(all_positives_reached=True, full_tp=91, full_n_positives=100).tp_equal is False


def test_equal_true_positives_out_of_different_positives_are_not_equal():
    """decision-124 asks for equal recall too: a positive dropped from the cache shows here."""
    reached = dict(all_positives_reached=True, full_tp=90, sample_tp=90, sample_n_positives=100)
    assert point(**reached, full_n_positives=101).tp_equal is False


def test_a_run_that_stopped_short_of_the_positives_has_no_exact_criterion():
    assert point(all_positives_reached=False).tp_equal is None


def test_the_full_splits_rate_must_lie_in_the_samples_wilson_interval():
    """50 of 100 has a 95% Wilson interval of about 0.40 to 0.60: the full split's 0.9 lies
    outside it, its 0.55 inside. The bounds are report.Rate.wilson's."""
    low, high = Rate(k=50, n=100).wilson(Z_95)
    assert low < 0.55 < high and not low < 0.9 < high  # the paper check of the claim above
    assert point(sample_tp=50).recall_in_interval is False
    assert point(sample_tp=50, full_tp=550).recall_in_interval is True
    assert point(sample_fp=20).fpr_in_interval is False
    assert point(sample_fp=5).fpr_in_interval is True


def test_the_interval_is_wilsons_at_the_edges_where_a_normal_interval_collapses():
    """At 0 of 100 a normal (Wald) interval is [0, 0], so any full-split rate above 0 would fail;
    Wilson's reaches about 0.037, so 1% passes. Likewise at 100 of 100 for recall."""
    assert Rate(k=0, n=100).wilson(Z_95)[1] > 0.01
    assert point(sample_fp=0, full_fp=10, full_n_negatives=1000).fpr_in_interval is True
    assert point(sample_tp=100, full_tp=990, full_n_positives=1000).recall_in_interval is True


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


# The failing cell of the first real step-1 run (decision-151): counts only.
FIRST_RUN_FPR = dict(sample_fp=65, sample_n_negatives=6289, full_fp=1200, full_n_negatives=151391)


def test_a_cell_is_judged_at_the_width_it_is_given():
    """The first real run's failing cell: the full split's 0.0079 lies below the sample's 95%
    interval (about 0.0081 to 0.0132) but inside it at the corrected width for 8 tests."""
    assert point(**FIRST_RUN_FPR).fpr_in_interval is False
    assert point(**FIRST_RUN_FPR, z=bonferroni_z(8)).fpr_in_interval is True


def test_recall_is_judged_at_the_width_it_is_given_too():
    """82 of 100 has a 95% Wilson interval reaching about 0.883, below the full split's 0.9; at
    the corrected width for 8 tests it reaches about 0.902."""
    assert point(sample_tp=82).recall_in_interval is False
    assert point(sample_tp=82, z=bonferroni_z(8)).recall_in_interval is True


def test_one_test_needs_no_correction():
    assert bonferroni_z(1) == pytest.approx(Z_95)


def test_the_corrected_width_leaves_alpha_over_m_outside_each_interval():
    """Two-sided: each of m intervals misses with probability ALPHA / m, so the family's chance
    of any miss is at most ALPHA (Bonferroni)."""
    for m in (2, 4, 8):
        z = bonferroni_z(m)
        assert 2 * (1 - NormalDist().cdf(z)) == pytest.approx(ALPHA / m)
    assert bonferroni_z(8) == pytest.approx(2.734, abs=5e-4)


@pytest.mark.parametrize("m", [0, -1])
def test_a_family_of_no_tests_has_no_width(m):
    with pytest.raises(ValueError, match="family"):
        bonferroni_z(m)


def test_precision_never_decides_a_cell():
    """Corrected precision has no interval yet (TASK-37 AC #5): reported, never gating."""
    assert point(sample_precision=0.1).passed is True


# --- Step 1 against the full split --------------------------------------------------------------


def test_step_1_on_the_same_thresholds_passes_and_reads_each_side_from_its_own_file():
    check = sample_check(full(), sample())
    assert check.differences == ()
    one = cell(check, 0.1)
    assert (one.full_tp, one.full_n_positives, one.full_fp, one.full_n_negatives) == (1, 4, 3, 10)
    assert (one.sample_tp, one.sample_n_positives) == (1, 4)
    assert (one.sample_fp, one.sample_n_negatives) == (3, 7)
    assert all(p.all_positives_reached and p.tp_equal for p in check.points)  # 4 of 4 realized
    assert check.passed is True


def test_with_every_positive_reached_only_the_fpr_intervals_count_in_the_family():
    """Two reported cells (10%, both slices), each with one interval test: exact true positives
    are not a statistical test (decision-151)."""
    check = sample_check(full(), sample())
    assert (check.family, check.z) == (2, bonferroni_z(2))


def test_short_of_the_positives_both_intervals_of_each_reported_cell_count():
    counts = copy.deepcopy(counts_file())
    counts["groups"][Group.TEST_POSITIVES.value]["population"]["full"]["conversations"] = 5
    check = sample_check(full(), sample(sampling=check_sampling(counts)))
    assert (check.family, check.z) == (4, bonferroni_z(4))


def short_of_the_positives():
    counts = copy.deepcopy(counts_file())
    counts["groups"][Group.TEST_POSITIVES.value]["population"]["full"]["conversations"] = 5
    return check_sampling(counts)


def test_each_reported_point_adds_its_cells_tests():
    """Two reported rates in the grid, both slices: 4 cells, so 4 tests with every positive and 8
    without, as in the first real run. (A reported rate the grid lacks never reaches a check:
    sweep_all refuses it.)"""
    meta = replace(
        META,
        reported=tuple(ReportedPoint(configuration=CONFIG, max_fpr=r) for r in (0.1, 0.2)),
    )
    assert sample_check(full(meta=meta), sample(meta=meta)).family == 4
    short = sample_check(full(meta=meta), sample(meta=meta, sampling=short_of_the_positives()))
    assert (short.family, short.z) == (8, bonferroni_z(8))


def test_a_check_refuses_cells_at_a_width_other_than_its_family_s():
    check = sample_check(full(), sample())
    with pytest.raises(ValueError, match="width"):
        replace(check, points=(replace(check.points[0], z=Z_95), *check.points[1:]))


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


@pytest.mark.parametrize(
    ("changes", "setting"),
    [
        pytest.param({"near_tolerance": 1e-6}, "near_tolerance", id="near-tolerance"),
        pytest.param(
            {"near": NearRule(name="another_rule", build=HIGHEST_SCORE.build)},
            "near_rule",
            id="near-rule",
        ),
    ],
)
def test_a_near_setting_that_differs_from_the_full_split_fails_as_itself(changes, setting):
    check = sample_check(full(), sample(**changes))
    assert setting in {d.setting for d in check.differences}
    assert check.passed is False


def test_a_selection_count_that_differs_from_the_full_split_fails_as_itself():
    """One more carve-out negative scoring 0 leaves the thresholds where they were but changes
    how many negatives they were chosen on."""
    larger = [*CARVE_OUT, rec("v20", [0.0], split=Split.VALIDATION)]
    check = sample_check(full(validation=larger), sample())
    assert "selection_n_negatives" in {d.setting for d in check.differences}
    assert "threshold" not in {d.setting for d in check.differences}


def test_record_counts_in_the_settings_are_not_compared():
    """Step 1 drops validation positives the full split keeps: n_validation_records differs by
    design, and the rows do not."""
    with_positive = [*CARVE_OUT, rec("vp", [5.0], label=True, split=Split.VALIDATION)]
    full_file = full(validation=with_positive)
    n_full = full_file.meta.settings["n_validation_records"]
    assert n_full != sample().meta.settings["n_validation_records"]
    assert sample_check(full_file, sample()).differences == ()


def test_a_gap_at_a_reported_point_fails_the_check():
    """p3 scores 0.1 in the full split; a sample where it scores 0.99 has one more true positive
    at 10%, the reported point."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.99])))
    assert cell(check, 0.1).tp_equal is False
    assert check.passed is False


def test_a_gap_only_at_a_point_that_is_not_reported_does_not_fail_the_check():
    """Only decision-76's points gate (decision-124, point 2). p3 at 0.85 flags under the 20%
    threshold (just above 0.7) but not the reported 10% one (just above 0.9). p3 is one message
    long, so it is in the full slice only: one cell differs."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.85])))
    failing = {(p.max_fpr, p.slice, p.reported) for p in check.points if not p.passed}
    assert failing == {(0.2, Slice.FULL, False)}
    assert check.passed is True


def test_a_run_short_of_the_positives_is_judged_on_intervals():
    """With a population of 5 and 4 realized, no exact criterion applies; the counts agree, so
    every recall and false-positive rate lies in its interval and the check passes."""
    counts = copy.deepcopy(counts_file())
    counts["groups"][Group.TEST_POSITIVES.value]["population"]["full"]["conversations"] = 5
    check = sample_check(full(), sample(sampling=check_sampling(counts)))
    assert not any(p.all_positives_reached for p in check.points)
    assert all(p.tp_equal is None and p.recall_in_interval for p in check.points)
    assert check.passed is True


def test_step_1_refuses_a_file_whose_counts_differ_across_anchors():
    """Counts do not depend on the anchor; a file where they do is broken, and is refused rather
    than read at whichever anchor comes first."""
    sample_file = sample()
    broken_rows = tuple(
        replace(r, tp=r.tp + 1, fn=r.fn - 1) if r.p_anchor == 90 and r.fn > 0 else r
        for r in sample_file.rows
    )
    with pytest.raises(ValueError, match="anchor"):
        sample_check(full(), replace(sample_file, rows=broken_rows))


@pytest.mark.parametrize(
    ("full_file", "sample_file"),
    [
        pytest.param(sample, sample, id="full-is-a-subset-file"),
        pytest.param(full, full, id="sample-is-a-full-file"),
        pytest.param(full, capped, id="sample-is-step-2"),
    ],
)
def test_step_1_refuses_files_in_the_wrong_places(full_file, sample_file):
    with pytest.raises(ValueError, match="evaluation"):
        sample_check(full_file(), sample_file())


def test_step_1_refuses_files_of_different_configurations_or_rates():
    with pytest.raises(ValueError, match="configuration"):
        sample_check(full(), sample(configuration=OTHER))
    with pytest.raises(ValueError, match="rate"):
        sample_check(full(), sample(grid=replace(UNCAPPED, max_fprs=(0.1,))))


def test_step_1_refuses_a_check_that_would_gate_nothing():
    """With no reported point every cell would be ungated, and the check would pass vacuously."""
    unreported = replace(REPORTED, reported=())
    full_file, sample_file = full(), sample()
    with pytest.raises(ValueError, match="nothing would gate"):
        sample_check(replace(full_file, meta=unreported), replace(sample_file, meta=unreported))
    with pytest.raises(ValueError, match="report different points"):
        sample_check(full_file, replace(sample_file, meta=unreported))


def test_the_check_carries_the_samples_floor_label(monkeypatch):
    """decision-106: a sample below the floor is labelled as such wherever it is reported. The
    world's 7 and 11 realized negatives are below the real floor; at a floor of 0 they are not."""
    assert sample_check(full(), sample()).below_floor is True
    monkeypatch.setattr(evaluation, "FLOOR", 0)
    assert sample_check(full(), sample()).below_floor is False


# --- Inputs, digests and the document -----------------------------------------------------------


def test_a_sweeps_digest_is_the_sha256_of_the_bytes_write_sweep_writes(tmp_path):
    path = tmp_path / "check_sample_sweep.json"
    sweep_file = sample()
    write_sweep(sweep_file, path)
    assert sweep_digest(sweep_file) == hashlib.sha256(path.read_bytes()).hexdigest()
    assert sweep_digest(read_sweep(path)) == sweep_digest(sweep_file)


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


def test_the_whole_check_records_every_file_it_checked():
    capped_file, comparison_file = capped(), comparison()
    inputs = subset_check(full(), sample(), capped_file, comparison_file).sample.inputs
    assert inputs.capped_sha256 == sweep_digest(capped_file)
    assert inputs.comparison_sha256 == sweep_digest(comparison_file)


def test_a_check_document_names_its_kind_schema_interval_width_and_gating_points():
    check = sample_check(full(), sample())
    document = check_document(check)
    assert (document["kind"], document["schema"]) == (CHECK_KIND, CHECK_SCHEMA)
    assert (document["interval"], document["alpha"]) == (INTERVAL, ALPHA)
    assert (document["family"], document["z"]) == (2, check.z)
    assert all("z" not in p for p in document["points"])  # one width, stated once
    assert document["reported"] == [{"configuration": asdict(CONFIG), "max_fpr": 0.1}]


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"family": 3}, "stored family contradicts"),
        ({"family": 3, "z": bonferroni_z(3)}, "stored family contradicts"),
        ({"z": Z_95}, "z is"),
        ({"family": 2.0}, "whole number"),
        ({"family": True}, "whole number"),
    ],
)
def test_a_check_document_whose_width_contradicts_its_family_is_refused(changes, message):
    """A family that is not the reported points' is refused even with its own matching width."""
    document = json.loads(json.dumps(check_document(sample_check(full(), sample()))))
    with pytest.raises(ValueError, match=message):
        check_from_document(document | changes)


def test_a_check_document_where_nothing_gates_is_refused_as_such():
    document = json.loads(json.dumps(check_document(sample_check(full(), sample()))))
    for entry in document["points"]:
        entry["reported"] = False
    with pytest.raises(ValueError, match="nothing would gate"):
        check_from_document(document | {"family": 0, "reported": []})


@pytest.mark.parametrize(
    "check",
    [
        pytest.param(lambda: sample_check(full(), sample()), id="step-1"),
        pytest.param(
            lambda: sample_check(full(), sample(sampling=short_of_the_positives())),
            id="step-1-short",
        ),
        pytest.param(lambda: subset_check(full(), sample(), capped(), comparison()), id="whole"),
    ],
)
def test_a_check_document_reads_back_to_the_same_check(check):
    built = check()
    document = json.loads(json.dumps(check_document(built)))
    assert check_from_document(document) == built


def test_a_check_document_whose_verdict_contradicts_its_counts_is_refused():
    """Every verdict is recomputed on reading, so a hand-edited one cannot stand: the overall
    verdict, or one cell's."""
    check = sample_check(full(), sample(test=with_scores(EVERY_TEST, "p3", [0.99])))
    document = json.loads(json.dumps(check_document(check)))
    assert document["passed"] is False
    with pytest.raises(ValueError, match="passed"):
        check_from_document(document | {"passed": True})
    edited = copy.deepcopy(document)
    (reported,) = [p for p in edited["points"] if p["reported"] and p["slice"] == "full"]
    reported["tp_equal"] = True
    with pytest.raises(ValueError, match="tp_equal"):
        check_from_document(edited)


def test_a_check_document_whose_reported_points_contradict_its_cells_is_refused():
    document = json.loads(json.dumps(check_document(sample_check(full(), sample()))))
    with pytest.raises(ValueError, match="reported"):
        check_from_document(document | {"reported": []})


def test_a_malformed_check_document_is_refused_as_such():
    document = json.loads(json.dumps(check_document(sample_check(full(), sample()))))
    del document["points"][0]["full_tp"]
    with pytest.raises(ValueError, match="malformed"):
        check_from_document(document)


@pytest.mark.parametrize(
    ("key", "value"), [("kind", "sweep"), ("schema", 1), ("interval", "wald"), ("alpha", 0.01)]
)
def test_a_check_document_of_another_kind_schema_or_rule_is_refused(key, value):
    document = check_document(sample_check(full(), sample()))
    with pytest.raises(ValueError, match=key):
        check_from_document(document | {key: value})


def test_a_check_document_holds_no_conversation_id():
    """Counts and digests only (decision-122). Digests are hex, and an id here is a letter and a
    number, so a word-bounded search finds an id wherever it is written, inside a longer string
    too; the subset version is the one token allowed to look like one."""
    check = subset_check(full(), sample(), capped(), comparison())
    text = json.dumps(check_document(check)).replace(SUBSET_VERSION, "")
    found = {cid for cid in IDS if re.search(rf"\b{re.escape(cid)}\b", text)}
    assert found == set()


# --- Steps 2 and 3 ------------------------------------------------------------------------------


def test_step_2_reports_what_the_cap_and_the_exclusion_change_from_step_1():
    check = subset_check(full(), sample(), capped(), comparison())
    change = {(c.max_fpr, c.slice): c for c in check.cap_change}[0.2, Slice.FULL]
    # Before is step 1 (7 negatives, n6 kept), not the full split (10): after is step 2 (6).
    assert (change.n_negatives_before, change.n_negatives_after) == (7, 6)
    # The full split's threshold, just above 0.7, on both sides.
    assert change.threshold_before == change.threshold_after
    # p1's only high score is at message 51: caught uncapped (p0, p1, p2), lost capped (p0, p2).
    assert (change.tp_before, change.tp_after) == (3, 2)


def test_step_3_reports_what_the_subset_threshold_changes_from_step_2():
    check = subset_check(full(), sample(), capped(), comparison())
    change = {(c.max_fpr, c.slice): c for c in check.threshold_change}[0.2, Slice.FULL]
    # Before is step 2: capped, 6 negatives, p0 and p2 caught.
    assert (change.tp_before, change.n_negatives_before) == (2, 6)
    # Step 3 sets the 20% threshold on 11 capped validation negatives: just above 0.8, where the
    # whole uncapped carve-out puts it just above 0.7 (subset_world's docstring).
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


def test_the_three_subset_files_must_share_the_realized_sample():
    """A step-1 file from another realized sample (one validation negative fewer) is refused."""
    shorter = check_sampling(realized=REALIZED[:-1])
    with pytest.raises(ValueError, match="realized"):
        subset_check(full(), sample(sampling=shorter), capped(), comparison())


def test_the_whole_check_refuses_files_in_the_wrong_places():
    with pytest.raises(ValueError, match="evaluation"):
        subset_check(full(), sample(), comparison(), capped())


# --- Each step's row, for the results page (TASK-42 AC #4) ---------------------------------------


def files():
    return full(), sample(), capped(), comparison()


def test_each_steps_row_is_the_row_the_check_compared():
    check = subset_check(*files())
    for slice_ in (Slice.FULL, Slice.FLAGGED):
        rows = step_rows(check, *files(), configuration=CONFIG, max_fpr=0.2, slice_=slice_)
        for row, sweep in zip(rows, files(), strict=True):
            assert row == sweep.row(CONFIG, max_fpr=0.2, p_anchor=EARLY_ANCHOR, slice_=slice_)
    # The synthetic world's step 2 loses p1, caught only at message 51 (see step 2's test).
    rows = step_rows(check, *files(), configuration=CONFIG, max_fpr=0.2, slice_=Slice.FULL)
    assert (rows.sample.tp, rows.capped.tp, rows.sample.precision) == (
        3,
        2,
        next(
            p.sample_precision
            for p in check.sample.points
            if (p.configuration, p.max_fpr, p.slice) == (CONFIG, 0.2, Slice.FULL)
        ),
    )


@pytest.mark.parametrize(
    ("position", "name"), [(0, "full-split"), (1, "sample"), (2, "capped"), (3, "comparison")]
)
def test_step_rows_refuses_a_file_of_another_evaluation_in_each_position(position, name):
    """The slip this guards: the page passing the comparison sweep where the full split goes."""
    given = list(files())
    given[position] = given[3] if position != 3 else given[2]
    with pytest.raises(ValueError, match=f"the {name} file has evaluation"):
        step_rows(
            subset_check(*files()), *given, configuration=CONFIG, max_fpr=0.2, slice_=Slice.FULL
        )


def changed(check, field, entry_field, step, slice_=Slice.FULL):
    """``check`` with one recorded count one higher at 0.2 on ``slice_``."""
    entries = getattr(check, field) if field != "points" else check.sample.points
    bumped = tuple(
        replace(e, **{entry_field: getattr(e, entry_field) + 1})
        if (e.max_fpr, e.slice) == (0.2, slice_)
        else e
        for e in entries
    )
    if field == "points":
        return replace(check, sample=replace(check.sample, points=bumped))
    return replace(check, **{field: bumped})


@pytest.mark.parametrize(
    ("field", "entry_field", "row"),
    [
        ("points", "full_tp", "full-split"),
        ("points", "sample_n_negatives", "sample"),
        ("cap_change", "tp_before", "sample"),
        ("cap_change", "fp_after", "capped"),
        ("threshold_change", "n_positives_before", "capped"),
        ("threshold_change", "tp_after", "comparison"),
    ],
)
def test_step_rows_refuses_a_row_the_check_did_not_compare(field, entry_field, row):
    """Each step's row must be the very one the check recorded, so a sweep rerun after the check
    cannot fill the table with numbers the check never judged."""
    check = changed(subset_check(*files()), field, entry_field, row)
    with pytest.raises(ValueError, match=f"the {row} row is not"):
        step_rows(check, *files(), configuration=CONFIG, max_fpr=0.2, slice_=Slice.FULL)


def test_step_rows_names_a_cell_the_check_does_not_hold():
    with pytest.raises(LookupError):
        step_rows(
            subset_check(*files()), *files(), configuration=OTHER, max_fpr=0.3, slice_=Slice.FULL
        )


def test_a_checks_level_is_each_intervals_bonferroni_confidence():
    check = subset_check(*files()).sample
    assert check.level == pytest.approx(1 - ALPHA / check.family)
    assert NormalDist().cdf(check.z) == pytest.approx(1 - (1 - check.level) / 2)
