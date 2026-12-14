"""The sweep's evaluation-set dimension and its prevalence correction (TASK-39 AC #2; decisions
114, 115 and 116).

The records, counts and thresholds are ``subset_world``'s, described there so each expected value
below can be checked on paper. Synthetic only.
"""

import json
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    HASH,
    META,
    NEGATIVES,
    OTHER,
    POSITIVES,
    REALIZED,
    REALIZED_VALIDATION,
    SMALL,
    SMALL_BOTH,
    TEST,
    UNCAPPED,
    UNCAPPED_BOTH,
    UNREADABLE,
    an_input,
    at,
    check_sampling,
    comparison_sampling,
    counts_file,
    full_file,
    rec,
    run,
    subset_file,
)

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, Group, ids_sha256
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    FULL_SPLIT,
    GRID,
    GRIDS,
    SUBSET_GRID,
    SWEEP_SCHEMA,
    Evaluation,
    EvaluationSet,
    GroupCounts,
    Population,
    Sampling,
    Slice,
    ThresholdSource,
    first_reviews_per_thousand,
    read_sweep,
    sampling_fractions,
    second_reviews_per_thousand,
    subset_sampling,
    sweep_all,
    uncorrected_precision,
    write_sweep,
)
from grooming_eval.harness import first_flag
from grooming_eval.metrics import latency_f1
from grooming_eval.report import first_reviews, second_reviews

# --- The four evaluations ----------------------------------------------------------------------

NAMED = {FULL_SPLIT, COMPARISON, CHECK_SAMPLE, CHECK_CAP}


@pytest.mark.parametrize("evaluation_set", list(EvaluationSet))
@pytest.mark.parametrize("source", list(ThresholdSource))
@pytest.mark.parametrize("cap", [None, PREFIX_CAP, 10])
def test_only_the_four_named_evaluations_build(evaluation_set, source, cap):
    fields = dict(evaluation_set=evaluation_set, threshold_source=source, prefix_cap=cap)
    key = (evaluation_set, source, cap)
    named = [e for e in NAMED if (e.evaluation_set, e.threshold_source, e.prefix_cap) == key]
    if named:
        assert Evaluation(**fields) == named[0]
    else:
        with pytest.raises(ValueError):
            Evaluation(**fields)


def test_the_full_split_is_not_called_full():
    """``full`` is a slice; one row would hold it in two meanings (decision-114)."""
    assert EvaluationSet.FULL_SPLIT.value == "full-split"
    assert {e.value for e in EvaluationSet}.isdisjoint({s.value for s in Slice})


def test_each_evaluation_s_grid_runs_its_curves_to_its_cap():
    assert SUBSET_GRID == replace(GRID, max_messages=PREFIX_CAP)
    assert set(GRIDS) == NAMED
    for evaluation, grid in GRIDS.items():
        assert grid.max_messages == (evaluation.prefix_cap or GRID.max_messages)
        assert (grid.max_fprs, grid.p_anchors, grid.slices) == (
            GRID.max_fprs,
            GRID.p_anchors,
            GRID.slices,
        )


# --- Counts that describe a sample -------------------------------------------------------------


@pytest.mark.parametrize(
    "counts",
    [
        pytest.param(dict(negatives=-1, positives=0), id="negative-negatives"),
        pytest.param(dict(negatives=0, positives=-1), id="negative-positives"),
    ],
)
def test_a_population_below_zero_is_refused(counts):
    with pytest.raises(ValueError):
        Population(**counts)


@pytest.mark.parametrize(
    "counts",
    [
        pytest.param(
            dict(population=10, realized=11, unreadable=0, failed=0), id="past-population"
        ),
        pytest.param(dict(population=10, realized=2, unreadable=2, failed=1), id="more-left-out"),
        pytest.param(dict(population=10, realized=2, unreadable=-1, failed=0), id="negative"),
        pytest.param(dict(population=10, realized=2, unreadable=0, failed=-1), id="negative-fail"),
    ],
)
def test_group_counts_that_cannot_happen_are_refused(counts):
    with pytest.raises(ValueError):
        GroupCounts(**counts, realized_ids_sha256=HASH)


@pytest.mark.parametrize("digest", ["0" * 63, "0" * 65, "g" * 64, "A" * 64, ""])
def test_a_hash_that_is_not_64_lowercase_hex_digits_is_refused(digest):
    with pytest.raises(ValueError):
        GroupCounts(population=1, realized=1, unreadable=0, failed=0, realized_ids_sha256=digest)


def test_scored_is_realized_less_what_was_left_out():
    counts = GroupCounts(
        population=10, realized=7, unreadable=2, failed=1, realized_ids_sha256=HASH
    )
    assert counts.scored == 4


def hand_parts(*, full=(60, 4), flagged=(20, 2), realized=(4, 7, 11)):
    """A consistent sampling's two mappings, (negatives, positives) pairs per slice."""
    populations = {
        Slice.FULL: Population(negatives=full[0], positives=full[1]),
        Slice.FLAGGED: Population(negatives=flagged[0], positives=flagged[1]),
    }
    sizes = dict(zip(Group, (4, 60, 20), strict=True))
    groups = {
        g: GroupCounts(
            population=sizes[g], realized=n, unreadable=0, failed=0, realized_ids_sha256=HASH
        )
        for g, n in zip(Group, realized, strict=True)
    }
    return populations, groups


def test_a_consistent_sampling_builds():
    populations, groups = hand_parts()
    Sampling(populations=populations, groups=groups)


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(dict(full=(61, 4)), id="full-negatives-disagree-with-their-group"),
        pytest.param(dict(full=(60, 5)), id="full-positives-disagree-with-their-group"),
        pytest.param(dict(flagged=(61, 2)), id="slice-negatives-past-the-whole"),
        pytest.param(dict(flagged=(20, 5)), id="slice-positives-past-the-whole"),
    ],
)
def test_a_sampling_that_contradicts_itself_is_refused(changes):
    populations, groups = hand_parts(**changes)
    with pytest.raises(ValueError):
        Sampling(populations=populations, groups=groups)


def test_a_sampling_missing_a_slice_is_refused():
    populations, groups = hand_parts()
    del populations[Slice.FLAGGED]
    with pytest.raises(ValueError):
        Sampling(populations=populations, groups=groups)


def test_a_sampling_missing_a_group_is_refused():
    populations, groups = hand_parts()
    del groups[Group.VALIDATION_NEGATIVES]
    with pytest.raises(ValueError):
        Sampling(populations=populations, groups=groups)


def test_a_sampling_holds_read_only_copies():
    """The file is checked when built and when written; a mapping that changed in between would
    slip past the first, so the sampling refuses assignment and does not follow the caller's
    dicts."""
    populations, groups = hand_parts()
    sampling = Sampling(populations=populations, groups=groups)
    with pytest.raises(TypeError):
        sampling.populations[Slice.FULL] = Population(negatives=0, positives=0)
    with pytest.raises(TypeError):
        sampling.groups[Group.TEST_POSITIVES] = groups[Group.TEST_NEGATIVES]
    populations[Slice.FULL] = Population(negatives=0, positives=0)
    del groups[Group.TEST_POSITIVES]
    assert sampling.populations[Slice.FULL] == Population(negatives=60, positives=4)
    assert Group.TEST_POSITIVES in sampling.groups


def floor_sampling(test_negatives, validation_negatives, *, left_out=0):
    def counts(realized, population=10_000, unreadable=0):
        return GroupCounts(
            population=population,
            realized=realized,
            unreadable=unreadable,
            failed=0,
            realized_ids_sha256=HASH,
        )

    return Sampling(
        populations={
            Slice.FULL: Population(negatives=10_000, positives=4),
            Slice.FLAGGED: Population(negatives=0, positives=0),
        },
        groups={
            Group.TEST_POSITIVES: counts(1, population=4),
            Group.TEST_NEGATIVES: counts(test_negatives, unreadable=left_out),
            Group.VALIDATION_NEGATIVES: counts(validation_negatives),
        },
    )


@pytest.mark.parametrize(
    ("test_negatives", "validation_negatives", "below"),
    [
        pytest.param(FLOOR, FLOOR, False, id="both-at-the-floor"),
        pytest.param(FLOOR - 1, FLOOR, True, id="test-one-short"),
        pytest.param(FLOOR, FLOOR - 1, True, id="validation-one-short"),
        pytest.param(7_300, 7_300, False, id="at-the-target"),
    ],
)
def test_below_the_floor_is_judged_on_each_negative_group(
    test_negatives, validation_negatives, below
):
    """decision-106 item 2 and decision-77's floor; positives play no part (here 1 of 4)."""
    assert floor_sampling(test_negatives, validation_negatives).below_floor is below


def test_below_the_floor_counts_realized_not_scored():
    """decision-77 counts what the run finished; left-out conversations were finished too."""
    assert floor_sampling(FLOOR, FLOOR, left_out=5).below_floor is False


# --- Building a run's sampling -----------------------------------------------------------------


def test_subset_sampling_counts_and_hashes_each_group():
    sampling = comparison_sampling()
    assert sampling.populations == {
        Slice.FULL: Population(negatives=60, positives=4),
        Slice.FLAGGED: Population(negatives=20, positives=2),
    }
    positives, negatives, validation = (sampling.groups[g] for g in Group)
    assert (positives.population, positives.realized, positives.scored) == (4, 4, 4)
    assert (negatives.population, negatives.realized, negatives.unreadable) == (60, 7, 1)
    assert negatives.scored == 6
    assert (validation.population, validation.realized, validation.scored) == (20, 11, 11)
    assert positives.realized_ids_sha256 == ids_sha256(r.id for r in POSITIVES)
    # n6 is left out of the rows but in the hash: the hash says nothing about who failed.
    assert negatives.realized_ids_sha256 == ids_sha256(r.id for r in [*NEGATIVES, UNREADABLE])
    assert validation.realized_ids_sha256 == ids_sha256(r.id for r in REALIZED_VALIDATION)
    assert sampling.left_out[Group.TEST_NEGATIVES] == {"n6"}
    assert sampling.left_out[Group.TEST_POSITIVES] == frozenset()


def test_failed_conversations_are_left_out_like_unreadable_ones():
    sampling = subset_sampling(counts_file(), REALIZED, unreadable=set(), failed={"p3", "v0"})
    positives = sampling.groups[Group.TEST_POSITIVES]
    assert (positives.failed, positives.scored) == (1, 3)
    assert positives.realized_ids_sha256 == ids_sha256(r.id for r in POSITIVES)
    assert sampling.left_out[Group.TEST_POSITIVES] == {"p3"}
    assert sampling.groups[Group.VALIDATION_NEGATIVES].failed == 1


def test_keeping_everything_hashes_every_realized_id():
    """Step 1 of the check passes no exclusions (decision-116)."""
    negatives = check_sampling().groups[Group.TEST_NEGATIVES]
    assert (negatives.unreadable, negatives.scored) == (0, 7)
    assert (
        negatives.realized_ids_sha256
        == comparison_sampling().groups[Group.TEST_NEGATIVES].realized_ids_sha256
    )  # one sample, whatever each run leaves out


@pytest.mark.parametrize("left_out", ["unreadable", "failed"])
def test_an_excluded_id_the_run_never_reached_is_refused(left_out):
    exclusions = {"unreadable": set(), "failed": set()} | {left_out: {"n99"}}
    with pytest.raises(ValueError, match="not among the run's realized"):
        subset_sampling(counts_file(), REALIZED, **exclusions)


def test_an_id_both_unreadable_and_failed_is_refused():
    """It would be subtracted twice from the group's scored count."""
    with pytest.raises(ValueError, match="both unreadable and failed") as raised:
        subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed={"n6"})
    assert "n6" not in str(raised.value)  # left-out ids are private (decision-122)


@pytest.mark.parametrize(
    "stale",
    [
        pytest.param(dict(version="pan2012-eval-subset-v0"), id="another-version"),
        pytest.param(dict(cap=40), id="another-cap"),
    ],
)
def test_a_counts_file_for_another_subset_is_refused(stale):
    with pytest.raises(ValueError):
        subset_sampling(counts_file(**stale), REALIZED, unreadable=set(), failed=set())


def test_the_committed_counts_file_gives_the_subset_s_populations():
    """TASK-35's committed aggregate (counts only), not data/."""
    path = Path(__file__).resolve().parents[1] / "results" / "pan2012_eval_subset_counts.json"
    counts = json.loads(path.read_text(encoding="utf-8"))
    sampling = subset_sampling(counts, [], unreadable=set(), failed=set())
    assert sampling.populations == {
        Slice.FULL: Population(negatives=151_391, positives=3_737),
        Slice.FLAGGED: Population(negatives=37_671, positives=1_727),
    }
    assert sampling.groups[Group.VALIDATION_NEGATIVES].population == 8_995
    assert sampling.below_floor is True  # nothing realized yet


# --- Sweeping the comparison -------------------------------------------------------------------


@pytest.fixture(scope="module")
def comparison():
    return run(COMPARISON, REALIZED_VALIDATION, TEST, comparison_sampling(), SMALL_BOTH)


def test_comparison_rows_cap_test_and_validation_at_50(comparison):
    """At 20%: p0 (0.9) and p2 (0.95) caught; p1's only flag, at message 51, is past the cap; p3
    never. n0 (0.95) and n2 (0.92) flagged. Had v10's 5.0 at message 52 counted, the threshold
    would sit above 0.9 and p0 would be missed."""
    rows, _ = comparison
    row = at(rows, 0.2)
    assert (row.tp, row.fn, row.fp, row.tn) == (2, 2, 2, 4)
    assert (row.selection_n_flagged, row.selection_n_negatives) == (2, 11)
    assert (row.validation_n_flagged, row.validation_n_negatives) == (2, 11)
    assert row.evaluation == COMPARISON


def test_the_slice_s_validation_counts_use_capped_scores(comparison):
    """v10 is the only long validation negative; capped it scores 0, uncapped its 5.0 would flag."""
    rows, _ = comparison
    row = at(rows, 0.2, Slice.FLAGGED)
    assert (row.validation_n_flagged, row.validation_n_negatives) == (0, 1)


def test_comparison_curves_stop_at_the_cap_and_are_not_corrected(comparison):
    """p2 at message 1, p0 at 3, p1 never (its flag is at 51); n0 and n2 at message 1. Curves
    count within one label, so their denominators are the scored counts, not the population."""
    _, curves = comparison
    curve = at(curves, 0.2)
    assert curve.messages_seen == tuple(range(1, 51))
    assert curve.positives_flagged == (1, 1) + (2,) * 48
    assert curve.negatives_flagged == (2,) * 50
    assert (curve.n_positives, curve.n_negatives) == (4, 6)
    assert curve.evaluation == COMPARISON


def test_near_counts_use_capped_scores():
    """At 20% the threshold is just above 0.8. Uncapped, p1's 0.85 would be within 0.06 of it;
    capped, p1 scores 0, and nothing else is that close (p0 0.9, n2 0.92, n0 0.95)."""
    rows, _ = run(COMPARISON, REALIZED_VALIDATION, TEST, comparison_sampling(), near_tolerance=0.06)
    row = at(rows, 0.2)
    assert (row.n_near_positives, row.n_near_negatives) == (0, 0)


def test_comparison_rows_carry_the_slice_s_population(comparison):
    rows, curves = comparison
    for r in rows:
        assert r.population == comparison_sampling().populations[r.slice]
    assert {c.evaluation for c in curves} == {COMPARISON}


def test_comparison_precision_and_f1_are_corrected_to_the_population(comparison):
    """f_pos = 4/4, f_neg = 6/60: the 2 false alarms stand for 20. Precision 2 / (2 + 20) = 1/11;
    F1 = 2·2 / (2·2 + 20 + 2) = 2/13; recall is unweighted, 1/2."""
    rows, _ = comparison
    row = at(rows, 0.2)
    assert row.recall == 0.5
    assert row.precision == float(Fraction(1, 11))
    assert row.f1 == float(Fraction(2, 13))
    assert row.f_latency == row.f1 * row.speed
    assert uncorrected_precision(row) == 0.5  # what the subset alone would say


def test_the_flagged_slice_is_corrected_with_its_own_population(comparison):
    """Slice: p0, p1 (2 of 2) and n0, n1 (2 of 20). At 20%: p0 caught, n0 flagged. f_neg = 2/20,
    so the 1 false alarm stands for 10: precision 1/11."""
    rows, _ = comparison
    row = at(rows, 0.2, Slice.FLAGGED)
    assert (row.tp, row.fn, row.fp, row.tn) == (1, 1, 1, 1)
    assert row.precision == float(Fraction(1, 11))
    assert sampling_fractions(row) == (0.1, 1.0)


def test_reviews_per_thousand_are_estimated_for_the_population(comparison):
    """(2 + 20) first reviews and 2 second reviews of 64 conversations (decision-92)."""
    rows, _ = comparison
    row = at(rows, 0.2)
    assert sampling_fractions(row) == (0.1, 1.0)
    assert first_reviews_per_thousand(row) == pytest.approx(1000 * 22 / 64)
    assert second_reviews_per_thousand(row) == pytest.approx(1000 * 2 / 64)


def test_a_failed_positive_weights_the_positives_too():
    """p3 failed: 3 of 4 positives scored, f_pos = 3/4, so each stands for 4/3. At 20%: tp 2,
    fn 1 (p1), fp 2, tn 4. TP stands for 8/3: precision (8/3) / (8/3 + 20) = 2/17; recall 2/3;
    F1 = (16/3) / (16/3 + 20 + 4/3) = 1/5."""
    sampling = comparison_sampling(failed={"p3"})
    rows, _ = run(COMPARISON, REALIZED_VALIDATION, [*POSITIVES[:3], *NEGATIVES], sampling)
    row = at(rows, 0.2)
    assert (row.tp, row.fn, row.fp, row.tn) == (2, 1, 2, 4)
    assert sampling_fractions(row) == (0.1, 0.75)
    assert row.recall == float(Fraction(2, 3))
    assert row.precision == float(Fraction(2, 17))
    assert row.f1 == float(Fraction(1, 5))
    assert first_reviews_per_thousand(row) == pytest.approx(1000 * (8 / 3 + 20) / 64)
    assert second_reviews_per_thousand(row) == pytest.approx(1000 * (8 / 3) / 64)


# --- The check's steps (decision-116) and the full split ---------------------------------------


@pytest.fixture(scope="module")
def full_split():
    return run(FULL_SPLIT, CARVE_OUT, TEST, None, UNCAPPED_BOTH)


@pytest.fixture(scope="module")
def check_sample():
    return run(CHECK_SAMPLE, CARVE_OUT, [*TEST, UNREADABLE], check_sampling(), UNCAPPED_BOTH)


def test_full_split_rows_are_uncapped_and_latency_f1_s_own(full_split):
    """Threshold just above 0.7 (4 of 20). Uncapped, p1's 0.85 at message 51 counts: tp 3."""
    rows, _ = full_split
    row = at(rows, 0.2)
    assert (row.tp, row.fn, row.fp, row.tn) == (3, 1, 2, 4)
    flags = [first_flag(r.scores, row.threshold) for r in TEST]
    expected = latency_f1([r.label for r in TEST], flags, p=row.p)
    assert (row.precision, row.f1, row.f_latency) == (
        expected.precision,
        expected.f1,
        expected.f_latency,
    )
    for r in rows:
        assert r.evaluation == FULL_SPLIT
        assert r.population == Population(negatives=r.fp + r.tn, positives=r.tp + r.fn)
        assert sampling_fractions(r) == (1.0, 1.0)
        assert first_reviews_per_thousand(r) == pytest.approx(1000 * first_reviews(r).value)
        assert second_reviews_per_thousand(r) == pytest.approx(1000 * second_reviews(r).value)


def test_check_sample_keeps_every_prefix_the_whole_carve_out_and_n6(check_sample):
    """Step 1: uncapped, threshold from all 20 carve-out negatives (just above 0.7). n6 is kept, so
    the false alarms are n0, n2 and n6, and f_neg = 7/60: the 3 stand for 180/7, so precision is
    3 / (3 + 180/7) = 7/67."""
    rows, _ = check_sample
    row = at(rows, 0.2)
    assert (row.tp, row.fn, row.fp, row.tn) == (3, 1, 3, 4)
    assert (row.selection_n_flagged, row.selection_n_negatives) == (4, 20)
    assert row.precision == float(Fraction(7, 67))
    assert row.evaluation == CHECK_SAMPLE


def test_step_1_matches_the_full_split_on_positives_exactly(check_sample, full_split):
    """decision-116: every positive scored, so tp and recall equal the full split's, not merely
    within an interval."""
    sample = at(check_sample[0], 0.2)
    full = at(full_split[0], 0.2)
    assert (sample.tp, sample.recall, sample.threshold) == (full.tp, full.recall, full.threshold)


def test_check_sample_curves_reach_past_50(check_sample):
    _, curves = check_sample
    curve = at(curves, 0.2)
    assert curve.messages_seen == tuple(range(1, 61))
    assert curve.positives_flagged[49:52] == (2, 3, 3)  # p1 at message 51
    assert curve.n_negatives == 7


def test_check_cap_caps_test_but_not_validation(check_sample):
    """Step 2: the same full-carve-out threshold as step 1, but test is capped (p1's flag at 51 is
    gone) and n6 is left out. Validation stays uncapped, so v10 still counts in the slice."""
    rows, _ = run(CHECK_CAP, CARVE_OUT, TEST, comparison_sampling(), SMALL_BOTH)
    row = at(rows, 0.2)
    assert row.threshold == at(check_sample[0], 0.2).threshold
    assert (row.tp, row.fn, row.fp, row.tn) == (2, 2, 2, 4)
    flagged = at(rows, 0.2, Slice.FLAGGED)
    assert (flagged.tp, flagged.fn) == (1, 1)  # p1 lost to the cap
    assert (flagged.validation_n_flagged, flagged.validation_n_negatives) == (1, 1)  # v10 uncapped


def test_a_validation_positive_stays_out_of_the_carve_out_count():
    """Under ``validation`` the 20 negatives are counted; a validation positive is not one."""
    vp = rec("vp", [9.0], label=True, split=Split.VALIDATION)
    rows, _ = run(CHECK_CAP, [*CARVE_OUT, vp], TEST, comparison_sampling())
    base, _ = run(CHECK_CAP, CARVE_OUT, TEST, comparison_sampling())
    assert rows == base


# --- What sweep refuses ------------------------------------------------------------------------


def test_a_subset_needs_a_sampling():
    with pytest.raises(ValueError, match="sampling"):
        run(COMPARISON, REALIZED_VALIDATION, TEST, None)


def test_the_full_split_refuses_a_sampling():
    with pytest.raises(ValueError, match="sampling"):
        run(FULL_SPLIT, CARVE_OUT, TEST, comparison_sampling(), UNCAPPED)


def test_a_cap_needs_curves_that_end_at_it():
    grid = replace(SMALL, max_messages=49)
    with pytest.raises(ValueError, match="max_messages"):
        run(COMPARISON, REALIZED_VALIDATION, TEST, comparison_sampling(), grid)


def test_test_records_must_be_the_sample_not_just_as_many():
    """n5 swapped for n7: the same counts, another sample. Only the hash tells them apart."""
    swapped = [*POSITIVES, *NEGATIVES[:-1], rec("n7", [0.1])]
    with pytest.raises(ValueError, match="test-negatives"):
        run(COMPARISON, REALIZED_VALIDATION, swapped, comparison_sampling())


def test_test_positives_are_checked_too():
    swapped = [*POSITIVES[:-1], rec("p9", [0.1], label=True), *NEGATIVES]
    with pytest.raises(ValueError, match="test-positives"):
        run(COMPARISON, REALIZED_VALIDATION, swapped, comparison_sampling())


def test_an_excluded_conversation_passed_anyway_is_refused():
    """n6 was left out of the sampling, so a sweep given it is not on that sample."""
    with pytest.raises(ValueError, match="test-negatives: records for conversations the sampling"):
        run(COMPARISON, REALIZED_VALIDATION, [*TEST, UNREADABLE], comparison_sampling())


def test_subset_validation_must_be_the_realized_validation_negatives():
    swapped = [*REALIZED_VALIDATION[:-1], CARVE_OUT[11]]
    with pytest.raises(ValueError, match="validation-negatives"):
        run(COMPARISON, swapped, TEST, comparison_sampling())


def test_validation_positives_do_not_count_against_the_validation_sample():
    """Thresholds use negatives only; a validation positive passed along changes nothing."""
    with_positive = [*REALIZED_VALIDATION, rec("vp", [9.0], label=True, split=Split.VALIDATION)]
    rows, _ = run(COMPARISON, with_positive, TEST, comparison_sampling())
    base, _ = run(COMPARISON, REALIZED_VALIDATION, TEST, comparison_sampling())
    assert rows == base


def test_a_full_carve_out_threshold_needs_the_whole_carve_out():
    """Under ``validation`` the threshold is the full split's: every carve-out negative counts."""
    with pytest.raises(ValueError, match="validation-negatives"):
        run(CHECK_CAP, CARVE_OUT[:-1], TEST, comparison_sampling())


# --- The file ------------------------------------------------------------------------------------


def test_sweep_all_holds_one_evaluation_and_its_sampling():
    file = subset_file()
    assert file.schema == SWEEP_SCHEMA == 3
    assert (file.evaluation, file.sampling) == (COMPARISON, comparison_sampling())
    assert {r.evaluation for r in file.rows} == {COMPARISON}
    settings = file.meta.settings
    assert (settings["n_validation_records"], settings["n_test_records"]) == (11, 10)


def test_below_the_floor_belongs_to_the_file():
    assert subset_file().below_floor is True  # 7 test and 11 validation negatives realized
    assert full_file().below_floor is False


def test_several_configurations_share_one_subset_file():
    file = sweep_all(
        [an_input(REALIZED_VALIDATION, TEST), an_input(REALIZED_VALIDATION, TEST, OTHER)],
        meta=META,
        grid=SMALL_BOTH,
        evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )
    by_configuration = {
        c: [(r.slice, r.population) for r in file.rows if r.configuration == c]
        for c in (CONFIG, OTHER)
    }
    assert by_configuration[CONFIG] == by_configuration[OTHER] != []
    assert {r.evaluation for r in file.rows} == {COMPARISON}


def test_a_subset_file_round_trips_with_typed_keys(tmp_path):
    file = subset_file()
    path = tmp_path / "subset.json"
    write_sweep(file, path)
    back = read_sweep(path)
    assert back == file
    # StrEnums equal their strings, so equality alone would let plain-string keys through.
    assert all(type(s) is Slice for s in back.sampling.populations)
    assert all(type(g) is Group for g in back.sampling.groups)
    assert type(back.evaluation.evaluation_set) is EvaluationSet
    assert type(back.evaluation.threshold_source) is ThresholdSource
    assert all(type(r.evaluation.evaluation_set) is EvaluationSet for r in back.rows)
    assert all(type(c.evaluation.threshold_source) is ThresholdSource for c in back.curves)


def test_the_written_file_names_every_value_by_its_string(tmp_path):
    path = tmp_path / "subset.json"
    write_sweep(subset_file(), path)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["evaluation"] == {
        "evaluation_set": "subset",
        "threshold_source": "subset-validation",
        "prefix_cap": 50,
    }
    assert set(document["sampling"]["populations"]) == {"full", "flagged"}
    assert set(document["sampling"]["groups"]) == {g.value for g in Group}
    assert document["rows"][0]["population"] == {"negatives": 60, "positives": 4}


def test_a_full_file_round_trips_with_no_sampling(tmp_path):
    path = tmp_path / "full.json"
    write_sweep(full_file(), path)
    assert read_sweep(path) == full_file()
    assert json.loads(path.read_text(encoding="utf-8"))["sampling"] is None


def with_row(file, index=0, **changes):
    rows = list(file.rows)
    rows[index] = replace(rows[index], **changes)
    return tuple(rows)


@pytest.mark.parametrize(
    "breakage",
    [
        pytest.param(
            lambda f: dict(rows=with_row(f, evaluation=CHECK_CAP)), id="row-of-another-evaluation"
        ),
        pytest.param(
            lambda f: dict(curves=(replace(f.curves[0], evaluation=CHECK_CAP), *f.curves[1:])),
            id="curve-of-another-evaluation",
        ),
        pytest.param(lambda f: dict(sampling=None), id="subset-without-sampling"),
        pytest.param(
            lambda f: dict(rows=with_row(f, population=Population(negatives=61, positives=4))),
            id="row-population-not-the-sampling-s",
        ),
        pytest.param(
            # rows[1] is the flagged slice at 10%: 2 and 2 scored, within 60 and 4, so only the
            # rule that a row's population is its slice's catches it.
            lambda f: dict(rows=with_row(f, 1, population=Population(negatives=60, positives=4))),
            id="flagged-row-with-the-full-population",
        ),
        pytest.param(
            # rows[0] is the full slice at 10%: tp 1 (p2), so tp - 1 leaves 3 of 4, within the
            # population but not the 4 scored positives.
            lambda f: dict(rows=with_row(f, tp=f.rows[0].tp - 1)),
            id="full-slice-positives-not-the-scored-count",
        ),
        pytest.param(
            lambda f: dict(rows=with_row(f, tn=f.rows[0].tn - 1)),
            id="full-slice-negatives-not-the-scored-count",
        ),
        pytest.param(
            lambda f: dict(rows=with_row(f, selection_n_negatives=10)),
            id="threshold-not-from-the-realized-validation",
        ),
        pytest.param(lambda f: dict(grid=replace(f.grid, max_messages=49)), id="curves-past-cap"),
        pytest.param(lambda f: dict(meta=replace(f.meta, dataset="conda")), id="not-pan2012"),
    ],
)
def test_a_subset_file_that_contradicts_its_sampling_is_refused(breakage):
    file = subset_file()
    with pytest.raises(ValueError):
        replace(file, **breakage(file))


@pytest.mark.parametrize(
    "breakage",
    [
        pytest.param(lambda f: dict(sampling=comparison_sampling()), id="full-with-sampling"),
        pytest.param(
            lambda f: dict(rows=with_row(f, population=Population(negatives=60, positives=4))),
            id="full-row-population-not-its-counts",
        ),
    ],
)
def test_a_full_file_that_contradicts_itself_is_refused(breakage):
    file = full_file()
    with pytest.raises(ValueError):
        replace(file, **breakage(file))


def test_a_check_file_s_threshold_counts_the_whole_carve_out():
    """Under ``validation`` the threshold was chosen on the group's population, all 20."""
    file = sweep_all(
        [an_input(CARVE_OUT, TEST)],
        meta=META,
        grid=SMALL,
        evaluation=CHECK_CAP,
        sampling=comparison_sampling(),
    )
    assert {r.selection_n_negatives for r in file.rows} == {20}
    with pytest.raises(ValueError):
        replace(file, rows=with_row(file, selection_n_negatives=11))


def edit_first_row(document, **changes):
    document["rows"][0] |= changes


@pytest.mark.parametrize(
    "edit",
    [
        pytest.param(lambda d: edit_first_row(d, tn=d["rows"][0]["tn"] - 1), id="a-row-s-count"),
        pytest.param(
            lambda d: edit_first_row(
                d,
                evaluation={
                    "evaluation_set": "subset",
                    "threshold_source": "validation",
                    "prefix_cap": 50,
                },
            ),
            id="a-row-s-evaluation",
        ),
        pytest.param(lambda d: d.update(sampling=None), id="no-sampling"),
        pytest.param(lambda d: edit_first_row(d, selection_n_negatives=10), id="selection-count"),
        pytest.param(
            lambda d: d["sampling"]["populations"]["full"].update(negatives=600),
            id="sampling-against-itself",
        ),
        pytest.param(lambda d: edit_first_row(d, near_rule="two words"), id="near-rule"),
    ],
)
def test_a_subset_file_read_back_is_checked_as_one_built(tmp_path, edit):
    """decision-101's rules hold on read: an edited file is refused, not trusted."""
    path = tmp_path / "subset.json"
    write_sweep(subset_file(), path)
    document = json.loads(path.read_text(encoding="utf-8"))
    edit(document)
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError):
        read_sweep(path)


def test_values_given_as_their_strings_become_the_enum_members():
    """A progress file or a hand-written call may give strings; downstream checks use ``is``."""
    evaluation = Evaluation(
        evaluation_set="subset", threshold_source="subset-validation", prefix_cap=PREFIX_CAP
    )
    assert type(evaluation.evaluation_set) is EvaluationSet
    assert evaluation == COMPARISON
    populations, groups = hand_parts()
    sampling = Sampling(
        populations={s.value: p for s, p in populations.items()},
        groups={g.value: c for g, c in groups.items()},
    )
    assert all(type(s) is Slice for s in sampling.populations)
    assert all(type(g) is Group for g in sampling.groups)
    as_strings = [(g.value, cid) for g, cid in REALIZED]
    assert (
        subset_sampling(counts_file(), as_strings, unreadable={"n6"}, failed=set())
        == comparison_sampling()
    )


def test_the_committed_hash_does_not_tell_who_was_left_out():
    """decision-122: two runs over one realized sample that leave out different conversations
    write the same hash, so no committed file reveals which conversation d1 failed on."""
    n6_out = subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed=set())
    n5_out = subset_sampling(counts_file(), REALIZED, unreadable={"n5"}, failed=set())
    assert n6_out == n5_out  # left_out takes no part in comparing samplings
    assert n6_out.left_out != n5_out.left_out


def test_a_sampling_read_from_a_file_cannot_be_swept(tmp_path):
    """Its left-out ids were never written, so the records cannot be checked against it."""
    path = tmp_path / "subset.json"
    write_sweep(subset_file(), path)
    read_back = read_sweep(path).sampling
    assert read_back.left_out is None
    with pytest.raises(ValueError, match="subset_sampling"):
        run(COMPARISON, REALIZED_VALIDATION, TEST, read_back)


@pytest.mark.parametrize(
    "ids",
    [
        pytest.param(frozenset(), id="too-few"),
        pytest.param(frozenset({"n5", "n6"}), id="too-many"),
    ],
)
def test_left_out_ids_must_number_the_counts(ids):
    sampling = comparison_sampling()  # one left out of test negatives: n6
    left_out = dict(sampling.left_out) | {Group.TEST_NEGATIVES: ids}
    with pytest.raises(ValueError, match="test-negatives"):
        replace(sampling, left_out=left_out)


def test_left_out_must_cover_every_group_with_sets():
    sampling = comparison_sampling()
    missing = {g: ids for g, ids in sampling.left_out.items() if g is not Group.TEST_POSITIVES}
    with pytest.raises(ValueError, match="every group"):
        replace(sampling, left_out=missing)
    as_string = dict(sampling.left_out) | {Group.TEST_NEGATIVES: "n6"}
    with pytest.raises(ValueError, match="not a string"):
        replace(sampling, left_out=as_string)


def test_left_out_is_a_read_only_copy_keyed_by_group():
    sampling = comparison_sampling()
    ids = {"n6"}
    left_out = {g.value: frozenset() for g in Group} | {Group.TEST_NEGATIVES.value: ids}
    copied = replace(sampling, left_out=left_out)
    ids.add("n5")
    assert copied.left_out[Group.TEST_NEGATIVES] == {"n6"}
    assert all(type(g) is Group for g in copied.left_out)
    with pytest.raises(TypeError):
        copied.left_out[Group.TEST_NEGATIVES] = frozenset()


def test_no_left_out_id_is_written_or_shown(tmp_path):
    """decision-122: the left-out ids stay in memory; no file, repr or diff carries them."""
    path = tmp_path / "subset.json"
    write_sweep(subset_file(), path)
    assert "n6" not in path.read_text(encoding="utf-8")
    assert "n6" not in repr(comparison_sampling())
    assert "n6" not in repr(subset_file())


def test_two_runs_leaving_out_different_ids_write_the_same_bytes(tmp_path):
    """The decision itself: the committed file does not depend on which ids were left out,
    only on how many (n5 and n6 score alike, so the rows agree too)."""

    def written(left_out_id):
        test = [*POSITIVES, *[r for r in [*NEGATIVES, UNREADABLE] if r.id != left_out_id]]
        sampling = subset_sampling(counts_file(), REALIZED, unreadable={left_out_id}, failed=set())
        file = sweep_all(
            [an_input(REALIZED_VALIDATION, test)],
            meta=META,
            grid=SMALL_BOTH,
            evaluation=COMPARISON,
            sampling=sampling,
        )
        path = tmp_path / f"{left_out_id}.json"
        write_sweep(file, path)
        return path.read_text(encoding="utf-8")

    assert written("n4") == written("n5")  # both short negatives at 0.1


def test_a_left_out_validation_negative_is_checked_under_subset_validation():
    """v0 failed: the comparison's threshold is chosen without it, and a record for it is
    refused."""
    sampling = comparison_sampling(failed={"v0"})
    rows, _ = run(COMPARISON, REALIZED_VALIDATION[1:], TEST, sampling)
    assert at(rows, 0.2).selection_n_negatives == 10
    with pytest.raises(ValueError, match="validation-negatives: records for conversations"):
        run(COMPARISON, REALIZED_VALIDATION, TEST, sampling)


def test_a_left_out_validation_negative_stays_in_the_full_carve_out():
    """Under ``validation`` the threshold is the full split's, on all 20 carve-out negatives,
    whatever d1 could not read; the validation group is not hashed there."""
    rows, _ = run(CHECK_CAP, CARVE_OUT, TEST, comparison_sampling(failed={"v0"}))
    assert at(rows, 0.2).selection_n_negatives == 20


def test_records_are_checked_with_the_run_s_own_left_out_ids():
    """A run that left out n5 instead of n6 sweeps n6 and not n5; a record for n5, which it
    left out, is refused."""
    sampling = subset_sampling(counts_file(), REALIZED, unreadable={"n5"}, failed=set())
    n5_out = [*POSITIVES, *NEGATIVES[:-1], UNREADABLE]
    rows, _ = run(COMPARISON, REALIZED_VALIDATION, n5_out, sampling)
    assert at(rows, 0.2).fp == 3  # n0, n2 and n6 (0.99) flagged
    with pytest.raises(ValueError, match="test-negatives: records for conversations"):
        run(COMPARISON, REALIZED_VALIDATION, [*POSITIVES, *NEGATIVES], sampling)


def test_a_cap_that_is_not_an_int_is_refused():
    with pytest.raises(ValueError):
        Evaluation(
            evaluation_set=EvaluationSet.SUBSET,
            threshold_source=ThresholdSource.SUBSET_VALIDATION,
            prefix_cap=50.0,
        )


def test_a_counts_file_missing_a_key_is_a_value_error():
    counts = counts_file()
    del counts["groups"][Group.TEST_NEGATIVES.value]
    with pytest.raises(ValueError, match="counts file"):
        subset_sampling(counts, REALIZED, unreadable=set(), failed=set())


@pytest.mark.parametrize(
    "breakage",
    [
        pytest.param(
            lambda c: replace(c, n_negatives=c.n_negatives - 1), id="full-curve-not-the-scored"
        ),
        pytest.param(
            lambda c: replace(c, n_positives=c.n_positives + 1), id="full-curve-past-population"
        ),
        pytest.param(
            lambda c: replace(
                c,
                messages_seen=c.messages_seen[:-1],
                positives_flagged=c.positives_flagged[:-1],
                negatives_flagged=c.negatives_flagged[:-1],
            ),
            id="curve-short-of-the-cap",
        ),
    ],
)
def test_a_curve_that_contradicts_the_sampling_is_refused(breakage):
    file = subset_file()
    with pytest.raises(ValueError):
        replace(file, curves=(breakage(file.curves[0]), *file.curves[1:]))


def test_a_schema_2_file_is_refused_with_the_migration_named(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"schema": 2}), encoding="utf-8")
    with pytest.raises(ValueError, match="migrate_sweep_schema_3"):
        read_sweep(path)
