"""Which files may be read as one Sentinel versus d1 comparison (TASK-42 AC #3).

``check_paired`` is tested on ``subset_world``'s synthetic files; ``check_sources`` on the committed
results themselves, each broken in one place, since those are the files the page and the report
figures pair.
"""

import json
from dataclasses import fields, replace

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    META,
    OTHER,
    REALIZED,
    REALIZED_VALIDATION,
    SMALL,
    SMALL_BOTH,
    TEST,
    an_input,
    counts_file,
    full_file,
    subset_file,
)

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import (
    CHECK_CAP,
    COMPARISON,
    FULL_SPLIT,
    Committed,
    Grid,
    NotPaired,
    ReportedPoint,
    Slice,
    check_paired,
    describe,
    first_reviews_per_thousand,
    parse_sweep,
    second_reviews_per_thousand,
    subset_sampling,
    sweep_all,
    sweep_text,
)
from grooming_eval.pairing import (
    SOURCES,
    by_detector,
    check_sources,
    detector_of,
    read_sources,
)
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.report import Z_95, Rate, one_step_below
from grooming_eval.subset_check import check_from_document, step_rows, sweep_digest
from grooming_eval.uncertainty import Estimand

RESULTS = REPO_ROOT / "results"


def comparison(*, sampling=None, grid=SMALL_BOTH, evaluation=COMPARISON, validation=None):
    """A comparison file like ``subset_world.subset_file``, with one part swapped."""
    if sampling is None:
        sampling = subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed=set())
    return sweep_all(
        [an_input(validation or REALIZED_VALIDATION, TEST)],
        meta=META,
        grid=grid,
        evaluation=evaluation,
        sampling=sampling,
    )


def refusal(first, second):
    """``check_paired``'s problems, one string each."""
    with pytest.raises(NotPaired) as caught:
        check_paired(first, second)
    assert str(caught.value) == "not one comparison: " + "; ".join(caught.value.problems)
    return caught.value.problems


# --- check_paired -----------------------------------------------------------------------------


def test_two_detectors_files_on_one_sample_and_grid_pair():
    """What a real pair differs in is allowed: the detector's configuration, its pins and
    settings, its rows; and one side read back from disk, with no left-out ids."""
    meta = replace(META, pins={"environment": "A"}, settings={"questions": 4})
    other = sweep_all(
        [an_input(REALIZED_VALIDATION, TEST, configuration=OTHER)],
        meta=meta,
        grid=SMALL_BOTH,
        evaluation=COMPARISON,
        sampling=subset_file().sampling,
    )
    read_back = parse_sweep(json.loads(sweep_text(other)))
    check_paired(subset_file(), read_back)


@pytest.mark.parametrize("group", list(Group))
def test_the_same_counts_from_different_conversations_do_not_pair(group):
    """As a file read back carries it: a sweep checks its records against the hash when built,
    and a file on disk has only the hash. Each group: validation's decides the thresholds."""
    file = subset_file()
    groups = dict(file.sampling.groups)
    groups[group] = replace(groups[group], realized_ids_sha256="f" * 64)
    other = replace(file, sampling=replace(file.sampling, groups=groups, left_out=None))
    assert refusal(file, other) == (f"the {group} group differs",)


def test_samples_with_different_slice_populations_do_not_pair():
    """Every group agrees, but the longer-chats slice's population, which weights its subset rows
    (decision-115), does not."""
    counts = counts_file()
    counts["groups"][Group.TEST_NEGATIVES.value]["population"]["flagged"]["conversations"] = 19
    other = subset_sampling(counts, REALIZED, unreadable={"n6"}, failed=set())
    assert refusal(subset_file(), comparison(sampling=other)) == ("the slices' populations differ",)


def test_a_chat_left_out_for_another_reason_does_not_pair():
    """n6 failed rather than unreadable: the same conversations are scored, but the group's counts
    say a different thing about why one is missing."""
    failed = subset_sampling(counts_file(), REALIZED, unreadable=set(), failed={"n6"})
    assert refusal(subset_file(), comparison(sampling=failed)) == (
        "the test-negatives group differs",
    )


def test_files_swept_over_different_grids_do_not_pair():
    """One grid has no longer-chats slice: its twin's cells there would have nothing beside them."""
    assert refusal(subset_file(), comparison(grid=SMALL)) == (
        "the grids differ in their slices: [full, flagged] and [full]",
    )


def test_a_file_that_is_not_the_comparison_is_named_whichever_side_it_is_on():
    full = full_file()  # its grid differs too, named after the evaluation
    first, second = refusal(full, subset_file())[0], refusal(subset_file(), full)[0]
    assert first == "the first file is not the comparison but the whole test split"
    assert second == "the second file is not the comparison but the whole test split"
    # A grid setting that is not a tuple is shown as itself.
    assert (
        f"the grids differ in their last message: {full.grid.max_messages} and "
        f"{subset_file().grid.max_messages}"
    ) in refusal(full, subset_file())


def test_two_files_neither_the_comparison_name_both():
    first, second = refusal(full_file(), full_file())
    assert first.startswith("the first file is") and second.startswith("the second file is")


def test_a_check_step_on_the_same_sample_is_still_not_the_comparison():
    """Step 2 of TASK-39's check shares the sample and grid but not the thresholds' source."""
    capped = comparison(evaluation=CHECK_CAP, validation=CARVE_OUT)
    assert refusal(subset_file(), capped) == (
        "the second file is not the comparison but step 2 of the subset check",
    )


def test_files_reporting_different_targets_do_not_pair():
    """A 5% column beside a 2.5% one would read as one operating point."""
    file = subset_file()

    def reporting(*rates):
        points = tuple(ReportedPoint(configuration=CONFIG, max_fpr=r) for r in rates)
        return replace(file, meta=replace(file.meta, reported=points))

    check_paired(reporting(0.1, 0.2), reporting(0.2, 0.1))  # order is not a difference
    assert refusal(reporting(0.1, 0.2), reporting(0.2)) == (
        "the reported targets differ: [10%, 20%] and [20%]",
    )


def test_every_difference_is_named_at_once():
    failed = subset_sampling(counts_file(), REALIZED, unreadable=set(), failed={"n6"})
    grids, group = refusal(subset_file(), comparison(sampling=failed, grid=SMALL))
    assert grids.startswith("the grids differ") and group == "the test-negatives group differs"


# --- check_sources, on the committed results --------------------------------------------------


@pytest.fixture(scope="module")
def committed():
    """Every file ``SOURCES`` names, read as the page reads them."""
    return read_sources(RESULTS)


def test_the_committed_results_are_one_comparison(committed):
    """The guard behind the page and the report figures: a result recomputed from other sweeps,
    or a sweep rerun without its dependents, fails here before it can be published. Every file
    is there, so nothing is skipped as missing."""
    assert all(value is not None for value in committed.values())
    check_sources(**committed)


def test_sources_are_read_in_their_roles_and_dependents_may_be_missing(tmp_path):
    for role in ("full", "sentinel"):
        (tmp_path / SOURCES[role]).write_bytes((RESULTS / SOURCES[role]).read_bytes())
    assert read_sources(tmp_path) is None  # no comparison without d1's sweep
    (tmp_path / SOURCES["d1"]).write_bytes((RESULTS / SOURCES["d1"]).read_bytes())
    read = read_sources(tmp_path)
    assert {role: value is None for role, value in read.items()} == {
        "full": False,
        "sentinel": False,
        "d1": False,
        "uncertainty": True,
        "check": True,
        "check_sample_sweep": True,
        "check_cap_sweep": True,
        "placement": True,
    }
    assert read["d1"].sha256 == Committed.read(RESULTS / SOURCES["d1"]).sha256


def test_each_committed_sweeps_bytes_digest_is_its_sweep_digest(committed):
    """The check and placement stored ``sweep_digest`` (of ``sweep_text``); the page hashes file
    bytes. Equal only while ``write_sweep`` writes that text byte for byte, pinned here."""
    for name in ("full", "sentinel", "d1", "check_sample_sweep", "check_cap_sweep"):
        assert committed[name].sha256 == sweep_digest(committed[name].sweep)


def broken(committed, **changes):
    """``check_sources``'s problems with some files swapped."""
    with pytest.raises(NotPaired) as caught:
        check_sources(**committed | changes)
    return caught.value.problems


def placement_problems(committed, evaluation, detector):
    """What a stale sweep should cost: one problem per placement row reproducing it, counted from
    the committed file so the test follows the points and slices TASK-28 writes."""
    rows = [
        r
        for r in committed["placement"].rows
        if (r.evaluation, r.configuration.detector) == (evaluation, detector)
    ]
    assert rows, "the committed placement holds no such rows to check"
    return [
        f"the placement row for {detector} on {describe(evaluation)} at {r.max_fpr:.0%}, "
        f"{r.slice} slice does not reproduce the committed sweep"
        for r in rows
    ]


def test_a_rerun_sentinel_sweep_without_its_dependents_is_refused_by_each(committed):
    problems = broken(committed, sentinel=replace(committed["sentinel"], sha256="e" * 64))
    assert problems == (
        "the uncertainty result was not computed from Sentinel's comparison sweep",
        "the subset check does not end at Sentinel's comparison sweep",
        *placement_problems(committed, COMPARISON, "sentinel"),
    )


def test_a_rerun_d1_sweep_is_refused_by_the_uncertainty_result_and_placement(committed):
    problems = broken(committed, d1=replace(committed["d1"], sha256="e" * 64))
    assert problems == (
        "the uncertainty result was not computed from d1's comparison sweep",
        *placement_problems(committed, COMPARISON, "d1"),
    )


def test_a_rerun_full_sweep_is_refused_by_the_check_and_the_full_split_placement(committed):
    problems = broken(committed, full=replace(committed["full"], sha256="e" * 64))
    assert problems == (
        "the subset check does not start from the full sweep",
        *placement_problems(committed, FULL_SPLIT, "sentinel"),
    )


@pytest.mark.parametrize("field", ["realized", "realized_ids_sha256"])
@pytest.mark.parametrize("group", list(Group))
def test_a_check_on_another_sample_is_refused_even_with_matching_digests(committed, field, group):
    """As many conversations but not the same ones (the id hash), or not as many."""
    check = committed["check"]
    inputs = check.sample.inputs
    changed = dict(getattr(inputs, field)) | {group: 1 if field == "realized" else "f" * 64}
    other = replace(check, sample=replace(check.sample, inputs=replace(inputs, **{field: changed})))
    assert broken(committed, check=other) == (
        f"the subset check realized a different {group} sample",
    )


def test_the_step_1_check_alone_is_refused_not_crashed_on(committed):
    """The two check documents sit side by side in results/; the step-1 one has no steps 2 and 3."""
    step_1 = check_from_document(
        json.loads((RESULTS / "sentinel_pan2012_check_sample.json").read_text("utf-8"))
    )
    assert broken(committed, check=step_1) == (
        "the check stops at step 1; the page shows all three steps",
    )


def test_sentinels_comparison_sweep_passed_as_the_full_sweep_is_refused(committed):
    assert broken(committed, full=committed["sentinel"], check=None, placement=None) == (
        "the full sweep is not PAN-2012's whole test split",
    )


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"d1": "sentinel"}, "a file passed as d1's holds sentinel"),
        ({"sentinel": "d1"}, "a file passed as sentinel's holds d1"),
        ({"sentinel": "d1", "d1": "sentinel"}, "a file passed as sentinel's holds d1"),
    ],
)
def test_a_file_in_another_detectors_role_is_refused_without_its_dependents(
    committed, changes, problem
):
    """Paired and on one sample, so only the roles give it away: the page would label one
    detector's numbers with the other's name."""
    swapped = {role: committed[source] for role, source in changes.items()}
    problems = broken(committed | swapped, uncertainty=None, check=None, placement=None)
    assert problem in problems


def test_a_placement_row_on_an_evaluation_the_page_does_not_pair_is_named(committed):
    placement = committed["placement"]
    row = next(r for r in placement.rows if r.configuration.detector == "d1")
    stray = replace(row, evaluation=CHECK_CAP)  # step 2 of the check, at the same cap
    other = replace(placement, rows=(stray,))
    assert broken(committed, placement=other) == (
        f"the placement row for d1 on step 2 of the subset check at {row.max_fpr:.0%}, "
        f"{row.slice} slice is on an evaluation the page does not pair",
    )


def test_the_pair_itself_is_checked_first(committed):
    """Sentinel's full sweep in d1's place: not the comparison, named before any digest."""
    problems = broken(committed, d1=committed["full"])
    assert problems[0].startswith("the second file is")


def test_files_not_given_are_not_checked_and_the_rest_still_are(committed):
    rerun = replace(committed["sentinel"], sha256="e" * 64)
    check_sources(full=committed["full"], sentinel=rerun, d1=committed["d1"])
    assert broken({"full": committed["sentinel"], "sentinel": rerun, "d1": committed["d1"]}) == (
        "the full sweep is not PAN-2012's whole test split",
    )


# --- The page's side-by-side is the sweeps' rows ------------------------------------------------

FROM_ROW = {
    Estimand.RECALL: lambda row: row.recall,
    Estimand.FALSE_POSITIVE_RATE: lambda row: row.fp / (row.fp + row.tn),
    Estimand.PRECISION: lambda row: row.precision,
    Estimand.F_LATENCY: lambda row: row.f_latency,
    Estimand.FIRST_REVIEWS_PER_THOUSAND: first_reviews_per_thousand,
    Estimand.SECOND_REVIEWS_PER_THOUSAND: second_reviews_per_thousand,
}


def test_every_point_estimate_the_page_shows_is_its_sweep_row(committed):
    """The side-by-side table shows the uncertainty file's estimates; the sweeps behind them are
    what the page's charts read, so each estimate must be its sweep row's (TASK-42 AC #2). Exact,
    since both compute it from the same counts; precision, F1 and reviews are the population
    estimates (decision-115), not the sample's own. Every detector, reported target and slice
    has its points."""
    uncertainty = committed["uncertainty"]
    sweeps = {"sentinel": committed["sentinel"].sweep, "d1": committed["d1"].sweep}
    seen = set()
    for point in uncertainty.points:
        sweep = sweeps[point.configuration.detector]
        row = sweep.row(
            point.configuration,
            max_fpr=point.max_fpr,
            p_anchor=point.p_anchor or sweep.grid.p_anchors[0],
            slice_=point.slice,
        )
        assert point.interval.estimate == FROM_ROW[point.estimand](row), point
        seen.add(point.estimand)
    assert seen == set(Estimand)
    sentinel = sweeps["sentinel"]
    assert {(p.configuration.detector, p.max_fpr, p.slice) for p in uncertainty.points} == {
        (detector, point.max_fpr, slice_)
        for detector in sweeps
        for point in sentinel.meta.reported
        for slice_ in sentinel.grid.slices
    }


# --- A comparison sweep's detector, and the order a chart draws them in -------------------------


def test_every_grid_setting_has_a_name_a_reader_can_read():
    from grooming_eval.evaluation import _GRID_LABELS

    assert list(_GRID_LABELS) == [f.name for f in fields(Grid)]


def test_comparison_sweeps_come_in_detector_order_whatever_order_they_are_given(committed):
    sentinel, d1 = committed["sentinel"].sweep, committed["d1"].sweep
    assert (
        by_detector(d1, sentinel)
        == by_detector(sentinel, d1)
        == [
            ("sentinel", sentinel),
            ("d1", d1),
        ]
    )


def test_by_detector_refuses_files_that_are_not_one_comparison(committed):
    with pytest.raises(NotPaired, match="the first file is not the comparison"):
        by_detector(committed["full"].sweep, committed["d1"].sweep)


def test_by_detector_refuses_fewer_than_two_or_one_detector_twice(committed):
    sentinel = committed["sentinel"].sweep
    with pytest.raises(ValueError, match="two or more sweeps"):
        by_detector(sentinel)
    with pytest.raises(ValueError, match="two sweeps of sentinel"):
        by_detector(sentinel, sentinel)


def test_a_sweep_holding_an_unknown_or_a_second_detector_has_no_one_detector(committed):
    """``detectors`` reads rows and reported points, so a stray row is enough to refuse it."""
    sweep = committed["sentinel"].sweep
    other = replace(sweep.rows[0].configuration, detector="other")
    with pytest.raises(ValueError, match=r"one known detector, not \['other', 'sentinel'\]"):
        detector_of(
            replace(sweep, rows=(replace(sweep.rows[0], configuration=other), *sweep.rows[1:]))
        )
    reported_config = sweep.meta.reported[0].configuration  # one config, so rows stay distinct
    only_other = tuple(
        replace(r, configuration=other) for r in sweep.rows if r.configuration == reported_config
    )
    reported = tuple(replace(p, configuration=other) for p in sweep.meta.reported)
    with pytest.raises(ValueError, match=r"one known detector, not \['other'\]"):
        detector_of(replace(sweep, rows=only_other, meta=replace(sweep.meta, reported=reported)))


def test_a_sweep_reporting_two_configurations_has_no_one_labelled_curve(committed):
    """A chart labels reported points by target alone, so two configurations would be confused."""
    sweep = committed["d1"].sweep
    first = sweep.meta.reported[0]
    second = replace(first, configuration=replace(first.configuration, score="another"))
    two = replace(sweep, meta=replace(sweep.meta, reported=(first, second)))
    with pytest.raises(ValueError, match="reports one configuration"):
        detector_of(two)


# --- The check's step sweeps, which the page's step table reads ---------------------------------

STEP_ROLES = [("check_sample_sweep", "step 1"), ("check_cap_sweep", "step 2")]


@pytest.mark.parametrize(("role", "step"), STEP_ROLES)
def test_a_rerun_step_sweep_the_check_was_not_computed_from_is_refused(committed, role, step):
    rerun = replace(committed[role], sha256="e" * 64)
    assert broken(committed, **{role: rerun}) == (
        f"the subset check was not computed from the committed {step} sweep",
    )


@pytest.mark.parametrize(("role", "step"), STEP_ROLES)
def test_the_whole_check_cannot_be_verified_without_its_step_sweeps(committed, role, step):
    """The check names their digests; without the file the page would show unverified rows."""
    assert broken(committed, **{role: None}) == (f"the subset check's {step} sweep is missing",)


def test_a_step_sweep_passed_in_the_wrong_role_is_named(committed):
    swapped = {
        "check_sample_sweep": committed["check_cap_sweep"],
        "check_cap_sweep": committed["check_sample_sweep"],
    }
    assert broken(committed, **swapped) == (
        "the file passed as step 1's sweep is step 2 of the subset check",
        "the file passed as step 2's sweep is step 1 of the subset check",
    )


def test_without_a_check_the_step_sweeps_are_not_read(committed):
    """Nothing could verify them, and the page shows no step table without the check."""
    check_sources(
        **committed | {"check": None, "check_sample_sweep": committed["sentinel"]},
    )


def committed_steps(committed, point):
    return step_rows(
        committed["check"],
        *(committed[role].sweep for role in ("full", "check_sample_sweep", "check_cap_sweep")),
        committed["sentinel"].sweep,
        configuration=point.configuration,
        max_fpr=point.max_fpr,
        slice_=point.slice,
    )


def test_the_committed_step_rows_are_the_checks_at_every_reported_cell(committed):
    """The page's step table reads these files through ``step_rows``, which refuses a row the
    check did not compare."""
    reported = [p for p in committed["check"].sample.points if p.reported]
    assert len(reported) == 4  # clipped skewness at 5% and 1%, on both slices
    for point in reported:
        rows = committed_steps(committed, point)
        assert (rows.full.tp, rows.sample.tp) == (point.full_tp, point.sample_tp)


def test_the_first_run_decision_151_records_is_what_the_committed_check_fails_at_95(committed):
    """The page states decision-151's history as fixed text: at 95% per test the first run failed
    one, the 1% target's false-alarm rate on all test chats, 65 of 6,289 against 1,200 of
    151,391. The committed check must still reproduce it, or the page and the decision disagree."""
    check = committed["check"].sample
    failing = [
        (p.max_fpr, p.slice, name)
        for p in check.points
        if p.reported
        for at_95 in [replace(p, z=Z_95)]
        for name, passed in (
            ("recall", at_95.recall_in_interval or p.all_positives_reached),
            ("false alarms", at_95.fpr_in_interval),
        )
        if not passed
    ]
    assert failing == [(0.01, Slice.FULL, "false alarms")]
    (point,) = [
        p for p in check.points if p.reported and (p.max_fpr, p.slice) == (0.01, Slice.FULL)
    ]
    assert (point.sample_fp, point.sample_n_negatives) == (65, 6289)
    assert (point.full_fp, point.full_n_negatives) == (1200, 151391)
    sample, whole = Rate(65, 6289), Rate(1200, 151391)
    assert (sample.interval(2), whole.percent(2)) == ("0.81–1.32", "0.79%")
    assert check.passed  # and at the corrected width it passes


def test_what_the_page_says_of_the_committed_steps_still_holds(committed):
    """The page computes these from the files and words them for today's: if a rerun changes
    them, this fails before the page silently says less."""
    excluded = committed["check"].excluded
    (strict,) = [
        p
        for p in committed["check"].sample.points
        if p.reported and (p.max_fpr, p.slice) == (0.01, Slice.FULL)
    ]
    rows = committed_steps(committed, strict)
    assert sum(excluded[Group.TEST_POSITIVES]) == 0  # step 2's drop is all after message 50
    assert rows.full.threshold == rows.sample.threshold == rows.capped.threshold
    assert one_step_below(rows.comparison.threshold, rows.capped.threshold)
    assert (rows.comparison.tp - rows.capped.tp, rows.comparison.fp - rows.capped.fp) == (6, 0)
