"""The sweep's evaluation-set dimension and its prevalence correction (TASK-39 AC #2; decisions
114, 115 and 116).

One small synthetic world, built by hand so every count can be checked on paper:

* Test positives, population 4 (2 in the flagged slice), all realized:
  ``p0`` long, 0.9 at message 3; ``p1`` long, 5.0 at message 51 only (past the cap);
  ``p2`` short, 0.95; ``p3`` short, 0.1.
* Test negatives, population 60 (20 flagged), 7 realized, of which ``n6`` is unreadable:
  ``n0`` long, 0.95 throughout; ``n1`` long, 0.1; ``n2`` short, 0.92; ``n3``..``n5`` short, 0.1.
* Validation negatives, population 20 (the whole carve-out), the first 11 realized:
  ``v0``..``v9`` short, highest score (k + 1) / 10; ``v10`` long, 5.0 at message 52 only;
  ``v11``..``v19`` short, 0.0.

Under ``COMPARISON`` (thresholds on ``v0``..``v10`` capped at 50) ``v10`` scores 0, so at a 20%
target 2 of 11 may be flagged (1.0 and 0.9) and the threshold sits just above 0.8. Uncapped,
``v10``'s 5.0 would take one of the two places and push the threshold above 0.9, unflagging
``p0``: that is how the tests see the cap reach validation.

Nothing here is a real conversation; every id is synthetic.
"""

import json
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, SUBSET_VERSION, Group, ids_sha256
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    FULL_SPLIT,
    GRID,
    GRIDS,
    HIGHEST_SCORE,
    SUBSET_GRID,
    SWEEP_SCHEMA,
    Configuration,
    Evaluation,
    EvaluationSet,
    Grid,
    GroupCounts,
    Population,
    Sampling,
    Slice,
    SweepInput,
    SweepMeta,
    ThresholdSource,
    first_reviews_per_thousand,
    read_sweep,
    sampling_fractions,
    second_reviews_per_thousand,
    subset_sampling,
    sweep,
    sweep_all,
    uncorrected_precision,
    write_sweep,
)
from grooming_eval.harness import ScoredConversation
from grooming_eval.report import first_reviews, second_reviews

CONFIG = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
LONG = 6
HASH = "0" * 64  # a well-formed hash for counts built by hand


def rec(cid, scores, *, label=False, split=Split.TEST, authors=True):
    return ScoredConversation(
        id=cid, split=split, label=label, has_multiple_authors=authors, scores=tuple(scores)
    )


def spike(at, value, length):
    """``length`` scores of 0.0 with ``value`` at message ``at``."""
    return [value if i == at else 0.0 for i in range(1, length + 1)]


POSITIVES = [
    rec("p0", [0.0, 0.0, 0.9, 0.0, 0.0, 0.0], label=True),
    rec("p1", spike(51, 5.0, 55), label=True),
    rec("p2", [0.95], label=True),
    rec("p3", [0.1], label=True),
]
NEGATIVES = [
    rec("n0", [0.95] * LONG),
    rec("n1", [0.1] * LONG),
    rec("n2", [0.92]),
    *(rec(f"n{k}", [0.1]) for k in range(3, 6)),
]
UNREADABLE = rec("n6", [0.99])  # Sentinel has a score; d1 could not read it (decision-110)
CARVE_OUT = [
    *(rec(f"v{k}", [(k + 1) / 10], split=Split.VALIDATION) for k in range(10)),
    rec("v10", spike(52, 5.0, 60), split=Split.VALIDATION),
    *(rec(f"v{k}", [0.0], split=Split.VALIDATION) for k in range(11, 20)),
]
REALIZED_VALIDATION = CARVE_OUT[:11]

REALIZED = [
    *((Group.TEST_POSITIVES, r.id) for r in POSITIVES),
    *((Group.TEST_NEGATIVES, r.id) for r in [*NEGATIVES, UNREADABLE]),
    *((Group.VALIDATION_NEGATIVES, r.id) for r in REALIZED_VALIDATION),
]


def counts_file(*, version=SUBSET_VERSION, cap=PREFIX_CAP):
    """The parts of ``results/pan2012_eval_subset_counts.json`` a sampling is built from."""

    def group(full, flagged):
        return {
            "population": {"full": {"conversations": full}, "flagged": {"conversations": flagged}}
        }

    return {
        "subset_version": version,
        "prefix_cap": cap,
        "floor": FLOOR,
        "groups": {
            Group.TEST_POSITIVES.value: group(4, 2),
            Group.TEST_NEGATIVES.value: group(60, 20),
            Group.VALIDATION_NEGATIVES.value: group(20, 0),
        },
    }


def comparison_sampling():
    return subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed=set())


def check_sampling():
    """Step 1 keeps what d1 could not read (decision-116)."""
    return subset_sampling(counts_file(), REALIZED, unreadable=set(), failed=set())


SMALL = Grid(max_fprs=(0.1, 0.2), p_anchors=(15,), max_messages=50, slices=(Slice.FULL,))
SMALL_BOTH = replace(SMALL, slices=(Slice.FULL, Slice.FLAGGED))


def run(evaluation, validation, test, sampling, grid=SMALL):
    return sweep(
        CONFIG,
        validation,
        test,
        grid,
        near_tolerance=0.0,
        near=HIGHEST_SCORE,
        evaluation=evaluation,
        sampling=sampling,
    )


def at(rows, max_fpr, slice_=Slice.FULL):
    (match,) = [r for r in rows if (r.max_fpr, r.slice) == (max_fpr, slice_)]
    return match


@pytest.fixture(scope="module")
def comparison():
    rows, curves = run(
        COMPARISON, REALIZED_VALIDATION, [*POSITIVES, *NEGATIVES], comparison_sampling(), SMALL_BOTH
    )
    return rows, curves


# --- The four evaluations ----------------------------------------------------------------------


def test_the_four_named_evaluations_are_the_ones_that_build():
    named = {FULL_SPLIT, COMPARISON, CHECK_SAMPLE, CHECK_CAP}
    for evaluation_set in EvaluationSet:
        for source in ThresholdSource:
            for cap in (None, PREFIX_CAP, 10):
                fields = dict(
                    evaluation_set=evaluation_set, threshold_source=source, prefix_cap=cap
                )
                matches = [
                    e
                    for e in named
                    if (e.evaluation_set, e.threshold_source, e.prefix_cap)
                    == (evaluation_set, source, cap)
                ]
                if matches:
                    assert Evaluation(**fields) == matches[0]
                else:
                    with pytest.raises(ValueError):
                        Evaluation(**fields)


def test_the_full_split_is_not_called_full():
    """``full`` is a slice; one row would hold it in two meanings (decision-114)."""
    assert EvaluationSet.FULL_SPLIT.value == "full-split"
    assert {e.value for e in EvaluationSet}.isdisjoint({s.value for s in Slice})


def test_each_evaluation_s_grid_runs_its_curves_to_its_cap():
    assert SUBSET_GRID == replace(GRID, max_messages=PREFIX_CAP)
    for evaluation, grid in GRIDS.items():
        assert grid.max_messages == (evaluation.prefix_cap or GRID.max_messages)
        assert (grid.max_fprs, grid.p_anchors, grid.slices) == (
            GRID.max_fprs,
            GRID.p_anchors,
            GRID.slices,
        )
    assert set(GRIDS) == {FULL_SPLIT, COMPARISON, CHECK_SAMPLE, CHECK_CAP}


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
        GroupCounts(**counts, scored_ids_sha256=HASH)


@pytest.mark.parametrize("digest", ["0" * 63, "0" * 65, "G" * 64, "A" * 64, ""])
def test_a_hash_that_is_not_64_lowercase_hex_digits_is_refused(digest):
    with pytest.raises(ValueError):
        GroupCounts(population=1, realized=1, unreadable=0, failed=0, scored_ids_sha256=digest)


def test_scored_is_realized_less_what_was_left_out():
    counts = GroupCounts(population=10, realized=7, unreadable=2, failed=1, scored_ids_sha256=HASH)
    assert counts.scored == 4


def hand_sampling(*, test_negatives=60, flagged_negatives=20, realized=(4, 7, 11), drop=None):
    populations = {
        Slice.FULL: Population(negatives=test_negatives, positives=4),
        Slice.FLAGGED: Population(negatives=flagged_negatives, positives=2),
    }
    sizes = dict(zip(Group, (4, 60, 20), strict=True))
    groups = {
        g: GroupCounts(
            population=sizes[g], realized=n, unreadable=0, failed=0, scored_ids_sha256=HASH
        )
        for g, n in zip(Group, realized, strict=True)
    }
    if drop is not None:
        populations.pop(drop, None)
        groups.pop(drop, None)
    return Sampling(populations=populations, groups=groups)


def test_a_consistent_sampling_builds():
    hand_sampling()


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(dict(drop=Slice.FLAGGED), id="a-slice-missing"),
        pytest.param(dict(drop=Group.VALIDATION_NEGATIVES), id="a-group-missing"),
        pytest.param(dict(test_negatives=61), id="full-slice-disagrees-with-its-group"),
        pytest.param(dict(flagged_negatives=61), id="a-slice-larger-than-the-whole"),
    ],
)
def test_a_sampling_that_contradicts_itself_is_refused(changes):
    with pytest.raises(ValueError):
        hand_sampling(**changes)


def test_a_sampling_is_read_only():
    """The file's checks run when it is built and written; a mapping changed in between would
    slip past the first, so the sampling holds read-only views."""
    sampling = hand_sampling()
    with pytest.raises(TypeError):
        sampling.populations[Slice.FULL] = Population(negatives=0, positives=0)
    with pytest.raises(TypeError):
        sampling.groups[Group.TEST_POSITIVES] = sampling.groups[Group.TEST_NEGATIVES]


def floor_sampling(test_negatives, validation_negatives):
    populations = {
        Slice.FULL: Population(negatives=10_000, positives=4),
        Slice.FLAGGED: Population(negatives=0, positives=0),
    }
    groups = {
        Group.TEST_POSITIVES: GroupCounts(
            population=4, realized=1, unreadable=0, failed=0, scored_ids_sha256=HASH
        ),
        Group.TEST_NEGATIVES: GroupCounts(
            population=10_000,
            realized=test_negatives,
            unreadable=0,
            failed=0,
            scored_ids_sha256=HASH,
        ),
        Group.VALIDATION_NEGATIVES: GroupCounts(
            population=10_000,
            realized=validation_negatives,
            unreadable=0,
            failed=0,
            scored_ids_sha256=HASH,
        ),
    }
    return Sampling(populations=populations, groups=groups)


@pytest.mark.parametrize(
    ("test_negatives", "validation_negatives", "below"),
    [
        pytest.param(FLOOR, FLOOR, False, id="both-at-the-floor"),
        pytest.param(FLOOR - 1, FLOOR, True, id="test-one-short"),
        pytest.param(FLOOR, FLOOR - 1, True, id="validation-one-short"),
        pytest.param(7_300, 7_300, False, id="at-the-target"),
    ],
)
def test_below_the_floor_is_judged_on_each_negative_group_s_realized_count(
    test_negatives, validation_negatives, below
):
    """decision-106 item 2 and decision-77's floor; positives play no part (here 1 of 4)."""
    assert floor_sampling(test_negatives, validation_negatives).below_floor is below


def test_below_the_floor_counts_realized_not_scored():
    """decision-77 counts what the run finished; left-out conversations were finished too."""
    sampling = floor_sampling(FLOOR, FLOOR)
    groups = dict(sampling.groups)
    groups[Group.TEST_NEGATIVES] = replace(groups[Group.TEST_NEGATIVES], unreadable=3, failed=2)
    assert Sampling(populations=sampling.populations, groups=groups).below_floor is False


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
    assert positives.scored_ids_sha256 == ids_sha256(r.id for r in POSITIVES)
    assert negatives.scored_ids_sha256 == ids_sha256(r.id for r in NEGATIVES)  # n6 left out
    assert validation.scored_ids_sha256 == ids_sha256(r.id for r in REALIZED_VALIDATION)


def test_failed_conversations_are_left_out_like_unreadable_ones():
    sampling = subset_sampling(counts_file(), REALIZED, unreadable=set(), failed={"p3", "v0"})
    assert sampling.groups[Group.TEST_POSITIVES].failed == 1
    assert sampling.groups[Group.TEST_POSITIVES].scored_ids_sha256 == ids_sha256(["p0", "p1", "p2"])
    assert sampling.groups[Group.VALIDATION_NEGATIVES].failed == 1


def test_keeping_everything_hashes_every_realized_id():
    """Step 1 of the check passes no exclusions (decision-116)."""
    negatives = check_sampling().groups[Group.TEST_NEGATIVES]
    assert (negatives.unreadable, negatives.scored) == (0, 7)
    assert negatives.scored_ids_sha256 == ids_sha256(r.id for r in [*NEGATIVES, UNREADABLE])


@pytest.mark.parametrize("left_out", ["unreadable", "failed"])
def test_an_excluded_id_the_run_never_reached_is_refused(left_out):
    exclusions = {"unreadable": set(), "failed": set()} | {left_out: {"n99"}}
    with pytest.raises(ValueError, match="n99"):
        subset_sampling(counts_file(), REALIZED, **exclusions)


def test_an_id_both_unreadable_and_failed_is_refused():
    """It would be subtracted twice from the group's scored count."""
    with pytest.raises(ValueError):
        subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed={"n6"})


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
    """TASK-35's committed aggregate; read here, not data/ (it holds counts only)."""
    counts = json.loads(
        (
            Path(__file__).resolve().parents[1] / "results" / "pan2012_eval_subset_counts.json"
        ).read_text(encoding="utf-8")
    )
    sampling = subset_sampling(counts, [], unreadable=set(), failed=set())
    assert sampling.populations == {
        Slice.FULL: Population(negatives=151_391, positives=3_737),
        Slice.FLAGGED: Population(negatives=37_671, positives=1_727),
    }
    assert sampling.groups[Group.VALIDATION_NEGATIVES].population == 8_995
    assert sampling.below_floor is True  # nothing realized yet


# --- Sweeping a subset --------------------------------------------------------------------------


def test_comparison_rows_cap_test_and_validation_at_50(comparison):
    """At 20%: p0 (0.9) and p2 (0.95) caught; p1's only flag at message 51 is past the cap; p3
    never. n0 (0.95) and n2 (0.92) flagged. Had v10's 5.0 at message 52 counted, the threshold
    would sit above 0.9 and p0 would be missed."""
    rows, _ = comparison
    row = at(rows, 0.2)
    assert (row.tp, row.fn, row.fp, row.tn) == (2, 2, 2, 4)
    assert (row.selection_n_flagged, row.selection_n_negatives) == (2, 11)
    assert row.evaluation == COMPARISON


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
    assert row.f_latency == pytest.approx(row.f1 * row.speed)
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


def test_check_sample_keeps_every_prefix_and_the_whole_carve_out():
    """Step 1 (decision-116): uncapped, so p1's flag at 51 counts, and the threshold comes from all
    20 carve-out negatives, uncapped: at 20%, 4 may be flagged (5.0, 1.0, 0.9, 0.8), so the
    threshold sits above 0.7. n6, which d1 could not read, is kept."""
    rows, _ = run(
        CHECK_SAMPLE,
        CARVE_OUT,
        [*POSITIVES, *NEGATIVES, UNREADABLE],
        check_sampling(),
        GRID_UNCAPPED,
    )
    row = at(rows, 0.2)
    assert (row.tp, row.fn) == (3, 1)
    assert (row.fp, row.tn) == (3, 4)  # n0, n2 and n6
    assert (row.selection_n_flagged, row.selection_n_negatives) == (4, 20)
    assert row.evaluation == CHECK_SAMPLE


GRID_UNCAPPED = replace(SMALL, max_messages=60)


def test_check_cap_caps_test_but_not_validation():
    """Step 2: the same full-carve-out threshold as step 1 (v10 uncapped, so above 0.7), but test
    is capped: p1's flag at 51 is gone."""
    rows, _ = run(CHECK_CAP, CARVE_OUT, [*POSITIVES, *NEGATIVES], comparison_sampling())
    sample, _ = run(
        CHECK_SAMPLE,
        CARVE_OUT,
        [*POSITIVES, *NEGATIVES, UNREADABLE],
        check_sampling(),
        GRID_UNCAPPED,
    )
    assert at(rows, 0.2).threshold == at(sample, 0.2).threshold
    assert (at(rows, 0.2).tp, at(rows, 0.2).fn) == (2, 2)


def test_full_split_rows_are_their_own_population():
    """With f = 1 the estimate is latency_f1's, bit for bit (decision-115)."""
    rows, _ = run(FULL_SPLIT, CARVE_OUT, [*POSITIVES, *NEGATIVES], None, GRID_UNCAPPED)
    for r in rows:
        assert r.population == Population(negatives=r.fp + r.tn, positives=r.tp + r.fn)
        assert r.precision == uncorrected_precision(r)
        assert sampling_fractions(r) == (1.0, 1.0)
        assert first_reviews_per_thousand(r) == pytest.approx(1000 * first_reviews(r).value)
        assert second_reviews_per_thousand(r) == pytest.approx(1000 * second_reviews(r).value)


# --- What sweep refuses ------------------------------------------------------------------------


def test_a_subset_needs_a_sampling_and_the_full_split_refuses_one():
    with pytest.raises(ValueError, match="sampling"):
        run(COMPARISON, REALIZED_VALIDATION, [*POSITIVES, *NEGATIVES], None)
    with pytest.raises(ValueError, match="sampling"):
        run(FULL_SPLIT, CARVE_OUT, [*POSITIVES, *NEGATIVES], comparison_sampling(), GRID_UNCAPPED)


def test_a_cap_needs_curves_that_end_at_it():
    with pytest.raises(ValueError, match="max_messages"):
        run(
            COMPARISON,
            REALIZED_VALIDATION,
            [*POSITIVES, *NEGATIVES],
            comparison_sampling(),
            replace(SMALL, max_messages=49),
        )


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
    with pytest.raises(ValueError, match="test-negatives"):
        run(
            COMPARISON,
            REALIZED_VALIDATION,
            [*POSITIVES, *NEGATIVES, UNREADABLE],
            comparison_sampling(),
        )


def test_subset_validation_must_be_the_realized_validation_negatives():
    swapped = [*REALIZED_VALIDATION[:-1], CARVE_OUT[11]]
    with pytest.raises(ValueError, match="validation-negatives"):
        run(COMPARISON, swapped, [*POSITIVES, *NEGATIVES], comparison_sampling())


def test_validation_positives_do_not_count_against_the_validation_sample():
    """Thresholds use negatives only; a validation positive passed along changes nothing."""
    with_positive = [*REALIZED_VALIDATION, rec("vp", [9.0], label=True, split=Split.VALIDATION)]
    rows, _ = run(COMPARISON, with_positive, [*POSITIVES, *NEGATIVES], comparison_sampling())
    base, _ = run(COMPARISON, REALIZED_VALIDATION, [*POSITIVES, *NEGATIVES], comparison_sampling())
    assert rows == base


def test_a_full_carve_out_threshold_needs_the_whole_carve_out():
    """Under ``validation`` the threshold is the full split's: every carve-out negative counts."""
    with pytest.raises(ValueError, match="validation"):
        run(CHECK_CAP, CARVE_OUT[:-1], [*POSITIVES, *NEGATIVES], comparison_sampling())


# --- The file ------------------------------------------------------------------------------------

META = SweepMeta(
    dataset="pan2012",
    pins={"environment": "B"},
    settings={"top_k": 5},
    carve_out=CarveOutCounts(
        share=0.2,
        salt="test-salt",
        n_groups=(20, 10),
        n_validation_groups=(4, 2),
        n_index_side=(16, 8),
        n_validation=(4, 2),
        largest_group=(1, 1),
    ),
    leakage=None,
    reported=(),
)


def subset_file():
    item = SweepInput(
        configuration=CONFIG,
        validation=REALIZED_VALIDATION,
        test=[*POSITIVES, *NEGATIVES],
        near_tolerance=0.0,
        near=HIGHEST_SCORE,
    )
    return sweep_all(
        [item], meta=META, grid=SMALL_BOTH, evaluation=COMPARISON, sampling=comparison_sampling()
    )


def full_file():
    item = SweepInput(
        configuration=CONFIG,
        validation=CARVE_OUT,
        test=[*POSITIVES, *NEGATIVES],
        near_tolerance=0.0,
        near=HIGHEST_SCORE,
    )
    return sweep_all([item], meta=META, grid=GRID_UNCAPPED, evaluation=FULL_SPLIT, sampling=None)


def test_sweep_all_holds_one_evaluation_and_its_sampling():
    file = subset_file()
    assert file.schema == SWEEP_SCHEMA == 3
    assert (file.evaluation, file.sampling) == (COMPARISON, comparison_sampling())
    assert {r.evaluation for r in file.rows} == {COMPARISON}
    assert file.below_floor is True  # 7 test and 11 validation negatives realized
    assert full_file().below_floor is False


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


def rebuilt(file, **changes):
    """``file`` rebuilt with ``changes``: ``replace`` runs ``SweepFile``'s checks again."""
    return replace(file, **changes)


def first_row(file, **changes):
    return (replace(file.rows[0], **changes), *file.rows[1:])


@pytest.mark.parametrize(
    "breakage",
    [
        pytest.param(
            lambda f: dict(rows=first_row(f, evaluation=CHECK_CAP)), id="row-of-another-evaluation"
        ),
        pytest.param(
            lambda f: dict(curves=(replace(f.curves[0], evaluation=CHECK_CAP), *f.curves[1:])),
            id="curve-of-another-evaluation",
        ),
        pytest.param(lambda f: dict(sampling=None), id="subset-without-sampling"),
        pytest.param(
            lambda f: dict(rows=first_row(f, population=Population(negatives=61, positives=4))),
            id="row-population-not-the-sampling-s",
        ),
        pytest.param(
            lambda f: dict(rows=first_row(f, tp=f.rows[0].tp + 1)),
            id="full-slice-positives-not-the-scored-count",
        ),
        pytest.param(
            lambda f: dict(rows=first_row(f, tn=f.rows[0].tn - 1)),
            id="full-slice-negatives-not-the-scored-count",
        ),
        pytest.param(
            lambda f: dict(rows=first_row(f, selection_n_negatives=10)),
            id="threshold-not-from-the-realized-validation",
        ),
        pytest.param(lambda f: dict(grid=replace(f.grid, max_messages=49)), id="curves-past-cap"),
        pytest.param(lambda f: dict(meta=replace(f.meta, dataset="conda")), id="not-pan2012"),
    ],
)
def test_a_subset_file_that_contradicts_its_sampling_is_refused(breakage):
    file = subset_file()
    with pytest.raises(ValueError):
        rebuilt(file, **breakage(file))


@pytest.mark.parametrize(
    "breakage",
    [
        pytest.param(lambda f: dict(sampling=comparison_sampling()), id="full-with-sampling"),
        pytest.param(
            lambda f: dict(rows=first_row(f, population=Population(negatives=60, positives=4))),
            id="full-row-population-not-its-counts",
        ),
    ],
)
def test_a_full_file_that_contradicts_itself_is_refused(breakage):
    file = full_file()
    with pytest.raises(ValueError):
        rebuilt(file, **breakage(file))


def test_a_subset_file_read_back_is_checked_as_one_built(tmp_path):
    """decision-101's rules hold on read: an edited file is refused, not trusted."""
    path = tmp_path / "subset.json"
    write_sweep(subset_file(), path)
    document = json.loads(path.read_text(encoding="utf-8"))
    document["sampling"]["populations"]["full"]["negatives"] = 600
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError):
        read_sweep(path)


def test_a_check_file_s_threshold_counts_the_whole_carve_out():
    """Under ``validation`` the threshold was chosen on the group's population, all 20."""
    item = SweepInput(
        configuration=CONFIG,
        validation=CARVE_OUT,
        test=[*POSITIVES, *NEGATIVES],
        near_tolerance=0.0,
        near=HIGHEST_SCORE,
    )
    file = sweep_all(
        [item], meta=META, grid=SMALL, evaluation=CHECK_CAP, sampling=comparison_sampling()
    )
    assert {r.selection_n_negatives for r in file.rows} == {20}
    with pytest.raises(ValueError):
        rebuilt(file, rows=first_row(file, selection_n_negatives=11))


def test_write_refuses_a_sampling_changed_after_the_file_was_built(tmp_path):
    """The sampling's mappings are read-only, so the only way to change it is to rebuild the
    file, which is checked; write_sweep checks once more before writing."""
    file = subset_file()
    # Self-consistent, but with n6 counted as scored (7 test negatives) where the rows hold 6.
    object.__setattr__(file, "sampling", hand_sampling())  # bypasses the frozen dataclass
    with pytest.raises(ValueError):
        write_sweep(file, tmp_path / "subset.json")
    assert not (tmp_path / "subset.json").exists()


def test_a_schema_2_file_is_refused_with_the_migration_named(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"schema": 2}), encoding="utf-8")
    with pytest.raises(ValueError, match="migrate_sweep_schema_3"):
        read_sweep(path)
