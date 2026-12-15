"""TASK-38's breakdown of Sentinel's flags, on synthetic records and a hand-built sweep.

Every expected count here is worked out by hand from the inputs in the test, not by calling the
code under test a second time. The tests that score with Sentinel's skewness skip without
Sentinel installed (environments A and B run them, ``scripts/test_envs.py``).
"""

import importlib.util
import json
import math
import random
import sys
from dataclasses import replace

import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail
from fakes import make_conversation

from grooming_eval.data import Split
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    FULL_SPLIT,
    Grid,
    Population,
    ReportedPoint,
    Slice,
    SweepFile,
    SweepMeta,
    SweepRow,
)
from grooming_eval.report import Rate
from grooming_eval.sentinel_breakdown import (
    ANALYSED,
    BAND_EDGES,
    BREAKDOWN_KIND,
    BREAKDOWN_SCHEMA,
    CANNOT_FLAG,
    CLIPPED_SKEWNESS,
    CROSS_TABS,
    HEADLINE,
    UNCLIPPED_SKEWNESS,
    AuthorCount,
    ConversationFacts,
    Dimension,
    IndexSides,
    LengthBand,
    Overlap,
    breakdown_document,
    check_aggregate,
    facts,
    gap_by_mix,
    index_sides,
    length_band,
    overlap_of,
    point_key,
    read_breakdown,
    recall_without_overlap,
    reconcile,
    tabulate,
    thresholds,
    write_breakdown,
)
from grooming_eval.sentinel_run import CLIPPED_TOP3_MEAN, CachedConversation, IndexTexts

# Written out, not computed with point_key: a wrong key fails here instead of agreeing with itself.
CLIPPED_5, CLIPPED_1, UNCLIPPED_5 = (
    "clipped-skewness@0.05",
    "clipped-skewness@0.01",
    "unclipped-skewness@0.05",
)
KEY = dict(zip(ANALYSED, (CLIPPED_5, CLIPPED_1, UNCLIPPED_5), strict=True))


# --- Points and bands ----------------------------------------------------------------------------


def test_the_analysed_points_are_the_headline_and_unclipped_skewness_at_5_percent():
    assert ANALYSED == (
        ReportedPoint(configuration=CLIPPED_SKEWNESS, max_fpr=0.05),
        ReportedPoint(configuration=CLIPPED_SKEWNESS, max_fpr=0.01),
        ReportedPoint(configuration=UNCLIPPED_SKEWNESS, max_fpr=0.05),
    )


def test_point_keys_name_score_aggregator_and_target():
    assert {point: point_key(point) for point in ANALYSED} == KEY


def test_band_edges_are_empty_the_slice_floor_the_skewness_floor_and_the_prefix_cap():
    assert BAND_EDGES == (1, 6, 10, 50)


@pytest.mark.parametrize(
    ("n_messages", "band"),
    [
        (0, LengthBand.EMPTY),  # left empty by cleaning (decision-138)
        (1, LengthBand.UNDER_SLICE),
        (5, LengthBand.UNDER_SLICE),
        (6, LengthBand.UNDER_FLOOR),
        (9, LengthBand.UNDER_FLOOR),
        (10, LengthBand.MEDIUM),
        (49, LengthBand.MEDIUM),
        (50, LengthBand.LONG),
        (150, LengthBand.LONG),
    ],
)
def test_length_bands_break_at_each_edge(n_messages, band):
    assert length_band(n_messages) is band


@pytest.mark.parametrize("n_messages", [-1, -5])
def test_a_negative_message_count_has_no_band(n_messages):
    with pytest.raises(ValueError):
        length_band(n_messages)


def test_only_the_three_short_bands_cannot_be_flagged():
    assert CANNOT_FLAG == {LengthBand.EMPTY, LengthBand.UNDER_SLICE, LengthBand.UNDER_FLOOR}


# --- Overlap -------------------------------------------------------------------------------------

TEXTS = IndexTexts(positive=("lure", "shared", "secret"), negative=("shared", "hello", "lol"))


def test_index_sides_keep_harmful_only_texts_apart_from_the_benign_side():
    sides = index_sides(TEXTS)
    assert sides.harmful_only == {"lure", "secret"}  # "shared" is on both sides
    assert sides.benign == {"shared", "hello", "lol"}


def test_index_sides_show_counts_not_texts():
    assert repr(index_sides(TEXTS)) == "IndexSides(harmful_only=2, benign=3)"


@pytest.mark.parametrize(
    ("messages", "overlap"),
    [
        (["hello", "lure"], Overlap.HARMFUL),  # one harmful-only line is enough
        (["lure", "hello"], Overlap.HARMFUL),  # wherever it is
        (["lure", "lure"], Overlap.HARMFUL),
        (["lure"], Overlap.HARMFUL),
        (["shared"], Overlap.BENIGN),  # both sides: not harmful-only (decision-135)
        (["hello", "lol"], Overlap.BENIGN),
        (["something new"], Overlap.NONE),
        ([], Overlap.NONE),
        (["Lure"], Overlap.NONE),  # exact match only: no case folding
        (["lure "], Overlap.NONE),  # nor whitespace trimming
    ],
)
def test_a_conversation_takes_the_strongest_overlap_of_its_messages(messages, overlap):
    assert overlap_of(messages, index_sides(TEXTS)) is overlap


# --- Thresholds from the sweep -------------------------------------------------------------------

CARVE_OUT = CarveOutCounts(
    share=0.2,
    salt="s",
    n_groups=(1, 1),
    n_validation_groups=(1, 1),
    n_index_side=(1, 1),
    n_validation=(1, 1),
    largest_group=(1, 1),
)
THRESHOLDS = {CLIPPED_5: 1e-9, CLIPPED_1: 0.5, UNCLIPPED_5: 2.0}


def a_row(point, slice_, anchor, *, tp=0, fp=0, fn=0, tn=0, val_flagged=0, val_neg=0, threshold):
    return SweepRow(
        configuration=point.configuration,
        evaluation=FULL_SPLIT,
        max_fpr=point.max_fpr,
        p_anchor=anchor,
        p=0.08,
        slice=slice_,
        threshold=threshold,
        near_tolerance=0.0,
        near_rule="highest_score",
        selection_n_flagged=0,
        selection_n_negatives=0,
        validation_n_flagged=val_flagged,
        validation_n_negatives=val_neg,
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


TOP3_5 = ReportedPoint(configuration=CLIPPED_TOP3_MEAN, max_fpr=0.05)


def a_sweep(counts=None, thresholds_=THRESHOLDS, points=ANALYSED):
    """Rows for every analysed point, both slices and both anchors. ``counts`` maps
    ``(point key, slice)`` to the row's confusion and validation counts (zeros by default)."""
    counts = counts or {}
    rows = tuple(
        a_row(
            point,
            slice_,
            anchor,
            threshold=thresholds_[KEY[point]],
            **counts.get((KEY[point], slice_), {}),
        )
        for point in points
        for slice_ in (Slice.FULL, Slice.FLAGGED)
        for anchor in (15, 90)
    ) + tuple(  # another configuration at the same target, which must not be read
        a_row(TOP3_5, slice_, anchor, threshold=99.0)
        for slice_ in (Slice.FULL, Slice.FLAGGED)
        for anchor in (15, 90)
    )
    return SweepFile(
        schema=3,
        grid=Grid(max_fprs=(0.01, 0.05), p_anchors=(15, 90), max_messages=150, slices=tuple(Slice)),
        evaluation=FULL_SPLIT,
        sampling=None,
        meta=SweepMeta(
            dataset="synthetic",
            pins={},
            settings={},
            carve_out=CARVE_OUT,
            leakage=None,
            reported=(),
        ),
        rows=rows,
        curves=(),
    )


def test_thresholds_come_from_the_sweep_rows_of_each_point():
    assert thresholds(a_sweep()) == THRESHOLDS


@pytest.mark.parametrize(
    ("slice_", "anchor"), [(Slice.FLAGGED, 15), (Slice.FULL, 90), (Slice.FLAGGED, 90)]
)
def test_a_point_whose_rows_disagree_on_the_threshold_is_refused(slice_, anchor):
    """Each row differs from the full split's anchor-15 row in slice, anchor, or both."""
    sweep = a_sweep()
    rows = list(sweep.rows)
    (at,) = [
        i
        for i, r in enumerate(rows)
        if r.configuration == CLIPPED_SKEWNESS
        and r.max_fpr == 0.05
        and r.slice is slice_
        and r.p_anchor == anchor
    ]
    rows[at] = replace(rows[at], threshold=0.7)
    with pytest.raises(ValueError, match=CLIPPED_5):
        thresholds(replace(sweep, rows=tuple(rows)))


def test_a_point_the_sweep_does_not_hold_is_refused():
    sweep = a_sweep(points=ANALYSED[:2])
    with pytest.raises((LookupError, ValueError)):
        thresholds(sweep)


# --- Facts: one record joined with its conversation (needs Sentinel's skewness) ------------------


@pytest.fixture
def with_sentinel():
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail("sentinel is not installed (environments A and B run this)", REQUIRE_SENTINEL)


SPIKE = 50.0  # one log ratio far above every other message's 0


def joined(n_messages, *, spike_at=None, texts=None, authors=("a", "b"), label=True, **changes):
    """A test conversation and its cached record: zero log ratios but ``SPIKE`` at the 1-based
    ``spike_at``, so skewness is positive from the spike on (once 10 messages are in)."""
    texts = texts or [f"line {i}" for i in range(1, n_messages + 1)]
    conversation = make_conversation("c", Split.TEST, texts, label=label, authors=authors)
    ratios = [0.0] * n_messages
    if spike_at is not None:
        ratios[spike_at - 1] = SPIKE
    record = CachedConversation(
        id="c",
        split=Split.TEST,
        label=label,
        has_multiple_authors=len(set(authors)) > 1,
        first_suspicious=None,
        log_ratios=tuple(ratios),
    )
    return replace(record, **changes), conversation


def facts_of(record, conversation, *, index_authors=frozenset(), thresholds_=THRESHOLDS):
    return facts(
        record,
        conversation,
        sides=index_sides(TEXTS),
        index_authors=index_authors,
        thresholds=thresholds_,
    )


def test_a_conversation_cleaning_left_empty_is_kept_unflagged_in_its_own_band(with_sentinel):
    """The sweep counts these too (an empty positive is a miss), so they must be placed."""
    row = facts_of(*joined(0, authors=("a",)))
    assert row.band is LengthBand.EMPTY
    assert row.authors is AuthorCount.NONE
    assert row.overlap is Overlap.NONE
    assert not row.in_flagged_slice
    assert not any(row.flagged.values())


def test_facts_carry_the_band_slice_authors_and_overlap_of_the_conversation(with_sentinel):
    texts = ["hello"] * 11 + ["lure"]
    row = facts_of(*joined(12, spike_at=12, texts=texts))
    assert row.band is LengthBand.MEDIUM
    assert row.in_flagged_slice
    assert row.multiple_authors
    assert row.authors is AuthorCount.TWO
    assert row.overlap is Overlap.HARMFUL
    assert not row.shares_index_author
    assert (row.id, row.split, row.label) == ("c", Split.TEST, True)


def test_facts_refuses_an_empty_list_of_points():
    """With no point there is nothing to flag at, and no scored record to take the slice from."""
    record, conversation = joined(12)
    with pytest.raises(ValueError, match="at least one point"):
        facts(
            record,
            conversation,
            sides=index_sides(TEXTS),
            index_authors=frozenset(),
            thresholds=THRESHOLDS,
            points=(),
        )


@pytest.mark.parametrize(
    ("authors", "count"),
    [
        (("a", "b", "c"), AuthorCount.THREE_OR_MORE),
        (("a", "a", "b"), AuthorCount.TWO),  # distinct authors, not messages
        (("a",), AuthorCount.ONE),
    ],
)
def test_facts_count_distinct_authors_not_just_one_or_several(with_sentinel, authors, count):
    """Several authors could be two or more: only the conversation's distinct authors say which."""
    assert facts_of(*joined(12, authors=authors)).authors is count


def test_the_breakdown_is_schema_2_the_one_with_author_count():
    """A schema-1 file has no author_count cells, so the reader must refuse it (decision-169)."""
    assert BREAKDOWN_SCHEMA == 2


def test_a_single_author_conversation_is_outside_the_flagged_slice(with_sentinel):
    row = facts_of(*joined(12, authors=("a",)))
    assert not row.multiple_authors
    assert not row.in_flagged_slice


@pytest.mark.parametrize(("n_messages", "in_slice"), [(5, False), (6, True)])
def test_the_flagged_slice_needs_six_messages_as_well_as_several_authors(
    with_sentinel, n_messages, in_slice
):
    row = facts_of(*joined(n_messages))
    assert row.multiple_authors
    assert row.in_flagged_slice is in_slice


def test_a_spike_after_ten_messages_flags_at_a_tiny_threshold_and_not_at_a_huge_one(with_sentinel):
    row = facts_of(
        *joined(12, spike_at=12),
        thresholds_={CLIPPED_5: 1e-9, CLIPPED_1: 1e9, UNCLIPPED_5: 1e9},
    )
    # Each point reads its own threshold: clipped and unclipped at 5% differ here.
    assert row.flagged == {CLIPPED_5: True, CLIPPED_1: False, UNCLIPPED_5: False}


def test_a_nine_message_conversation_is_never_flagged_whatever_its_log_ratios(with_sentinel):
    """Skewness scores 0 below 10 messages (decision-138): the spike cannot flag it."""
    row = facts_of(*joined(9, spike_at=9))
    assert row.band is LengthBand.UNDER_FLOOR
    assert row.flagged == {CLIPPED_5: False, CLIPPED_1: False, UNCLIPPED_5: False}


def test_a_flag_after_message_150_still_counts(with_sentinel):
    """The sweep's rows count flags over every prefix; only its curves stop at 150."""
    row = facts_of(*joined(160, spike_at=155))
    assert row.flagged[CLIPPED_5]


def test_clipping_drops_a_ratio_under_the_cut_off_that_unclipped_scores_keep(with_sentinel):
    """A spike of 0.05 is under Sentinel's 0.1 clip floor: clipped scores stay all 0, unclipped
    skewness turns positive."""
    record, conversation = joined(12)
    record = replace(record, log_ratios=(0.0,) * 11 + (0.05,))
    tiny = dict.fromkeys((CLIPPED_5, CLIPPED_1, UNCLIPPED_5), 1e-9)
    row = facts_of(record, conversation, thresholds_=tiny)
    assert row.flagged == {CLIPPED_5: False, CLIPPED_1: False, UNCLIPPED_5: True}


def test_a_minus_infinite_log_ratio_clips_to_zero(with_sentinel):
    """Clipping maps -inf to 0, so the clipped points score as if it were 0."""
    record, conversation = joined(12, spike_at=12)
    record = replace(record, log_ratios=(-math.inf,) + record.log_ratios[1:])
    row = facts(
        record,
        conversation,
        sides=index_sides(TEXTS),
        index_authors=frozenset(),
        thresholds=THRESHOLDS,
        points=ANALYSED[:2],
    )
    assert row.flagged == {CLIPPED_5: True, CLIPPED_1: False}


@pytest.mark.parametrize("infinity", [math.inf, -math.inf])
def test_an_infinite_unclipped_log_ratio_is_refused_not_read_as_unflagged(with_sentinel, infinity):
    """Skewness over an infinity is NaN, which ``first_flag`` refuses: never a silent 'no flag'."""
    record, conversation = joined(12)
    record = replace(record, log_ratios=(infinity,) + record.log_ratios[1:])
    with pytest.raises(ValueError, match="NaN"):
        facts_of(record, conversation)


def test_an_author_shared_with_the_index_side_is_marked(with_sentinel):
    row = facts_of(*joined(12, authors=("a", "b")), index_authors=frozenset({"b", "z"}))
    assert row.shares_index_author


@pytest.mark.parametrize(
    "change",
    [
        {"id": "other"},
        {"split": Split.VALIDATION},
        {"label": False},
        {"log_ratios": (0.0,) * 11},
        {"has_multiple_authors": False},
    ],
)
def test_a_record_that_does_not_match_its_conversation_is_refused(with_sentinel, change):
    record, conversation = joined(12)
    with pytest.raises(ValueError):
        facts_of(replace(record, **change), conversation)


# --- Tabulating facts into cells -----------------------------------------------------------------


def a_fact(
    *,
    split=Split.TEST,
    label=True,
    band=LengthBand.MEDIUM,
    overlap=Overlap.NONE,
    multiple_authors=True,
    authors=None,
    shares_index_author=False,
    flagged=(False, False, False),
    cid="c",
):
    """``authors`` defaults to two for several authors and one otherwise."""
    return ConversationFacts(
        id=cid,
        split=split,
        label=label,
        in_flagged_slice=multiple_authors and band not in {LengthBand.UNDER_SLICE},
        band=band,
        multiple_authors=multiple_authors,
        authors=authors
        if authors is not None
        else (AuthorCount.TWO if multiple_authors else AuthorCount.ONE),
        overlap=overlap,
        shares_index_author=shares_index_author,
        flagged=dict(zip((CLIPPED_5, CLIPPED_1, UNCLIPPED_5), flagged, strict=True)),
    )


def cell(cells, *, point=CLIPPED_5, split=Split.TEST, slice_=Slice.FULL, label=True, **group):
    want = {Dimension(k): v for k, v in group.items()}
    (found,) = [
        c
        for c in cells
        if (c.point, c.split, c.slice, c.label, dict(c.group))
        == (point, split, slice_, label, want)
    ]
    return found


FACTS = [
    # Test positives: three overlap the harmful side, one of them single-author.
    a_fact(overlap=Overlap.HARMFUL, flagged=(True, True, True), cid="p1"),
    a_fact(overlap=Overlap.HARMFUL, flagged=(True, False, True), cid="p2"),
    a_fact(overlap=Overlap.HARMFUL, multiple_authors=False, flagged=(True, False, False), cid="p3"),
    a_fact(overlap=Overlap.NONE, flagged=(False, False, True), cid="p4"),
    a_fact(overlap=Overlap.BENIGN, band=LengthBand.UNDER_FLOOR, cid="p5"),
    # Test negatives.
    a_fact(label=False, overlap=Overlap.BENIGN, flagged=(True, False, True), cid="n1"),
    a_fact(label=False, overlap=Overlap.BENIGN, shares_index_author=True, cid="n2"),
    a_fact(label=False, band=LengthBand.UNDER_SLICE, multiple_authors=False, cid="n3"),
    a_fact(label=False, band=LengthBand.UNDER_SLICE, cid="n4"),  # several authors, too short
    # Validation negatives: v2 is single-author, so outside the slice.
    a_fact(split=Split.VALIDATION, label=False, flagged=(True, True, True), cid="v1"),
    a_fact(
        split=Split.VALIDATION,
        label=False,
        multiple_authors=False,
        flagged=(True, True, True),
        cid="v2",
    ),
]


def test_cells_count_flags_by_overlap_on_the_full_split():
    cells = tabulate(FACTS)
    assert cell(cells, overlap="harmful").rate == Rate(3, 3)
    assert cell(cells, point=CLIPPED_1, overlap="harmful").rate == Rate(1, 3)
    assert cell(cells, overlap="none").rate == Rate(0, 1)
    assert cell(cells, overlap="benign").rate == Rate(0, 1)
    assert cell(cells, label=False, overlap="benign").rate == Rate(1, 2)


def test_the_flagged_slice_counts_only_conversations_in_it():
    cells = tabulate(FACTS)
    # p3 is single-author, so the slice holds two of the three harmful-overlap positives.
    assert cell(cells, slice_=Slice.FLAGGED, overlap="harmful").rate == Rate(2, 2)
    # n3 and n4 are short (n4 has several authors): in the full split's 1-5 band, not the slice's.
    assert cell(cells, label=False, band="1-5").n == 2
    assert cell(cells, label=False, slice_=Slice.FLAGGED, band="1-5").n == 0


def test_cells_count_flags_by_band_and_by_authors():
    cells = tabulate(FACTS)
    assert cell(cells, band="10-49").rate == Rate(3, 4)
    assert cell(cells, band="6-9").rate == Rate(0, 1)
    assert cell(cells, authors="one").rate == Rate(1, 1)
    assert cell(cells, authors="several").rate == Rate(2, 4)


def test_overlap_is_crossed_with_band_for_the_within_band_comparison():
    cells = tabulate(FACTS)
    assert cell(cells, overlap="harmful", band="10-49").rate == Rate(3, 3)
    assert cell(cells, overlap="benign", band="6-9").rate == Rate(0, 1)
    assert cell(cells, overlap="none", band="50+").rate == Rate(0, 0)


def test_shared_authors_are_counted_on_test_only():
    cells = tabulate(FACTS)
    assert cell(cells, label=False, shares_index_author="yes").rate == Rate(0, 1)
    assert cell(cells, label=False, shares_index_author="no").rate == Rate(1, 3)
    assert not [
        c for c in cells if c.split is Split.VALIDATION and Dimension.SHARES_INDEX_AUTHOR in c.group
    ]


def test_author_counts_are_counted_alone_and_within_length_bands():
    facts_ = [
        a_fact(label=False, authors=AuthorCount.THREE_OR_MORE, flagged=(True,) * 3, cid="m1"),
        a_fact(label=False, authors=AuthorCount.THREE_OR_MORE, cid="m2"),
        a_fact(label=False, band=LengthBand.LONG, authors=AuthorCount.THREE_OR_MORE, cid="m3"),
        a_fact(label=False, flagged=(True,) * 3, cid="two"),
        a_fact(label=False, multiple_authors=False, cid="one"),
    ]
    cells = tabulate(facts_)
    assert cell(cells, label=False, author_count="3+").rate == Rate(1, 3)
    assert cell(cells, label=False, author_count="2").rate == Rate(1, 1)
    assert cell(cells, label=False, author_count="1").rate == Rate(0, 1)
    assert cell(cells, label=False, author_count="0").rate == Rate(0, 0)
    assert cell(cells, label=False, author_count="3+", band="10-49").rate == Rate(1, 2)
    assert cell(cells, label=False, author_count="3+", band="50+").rate == Rate(0, 1)
    # the one-or-several dimension is unchanged beside it
    assert cell(cells, label=False, authors="several").rate == Rate(2, 4)


def test_validation_is_counted_apart_from_test():
    cells = tabulate(FACTS)
    assert cell(cells, split=Split.VALIDATION, label=False, band="10-49").rate == Rate(2, 2)
    assert cell(
        cells, split=Split.VALIDATION, slice_=Slice.FLAGGED, label=False, band="10-49"
    ).rate == Rate(1, 1)  # v1 only
    assert cell(cells, label=False, band="10-49").rate == Rate(1, 2)  # n1 and n2, not v1 or v2


def test_every_group_is_present_even_when_empty():
    """The same cells on every run: 3 points x 2 slices, and per split and label every value of
    every cross-tab (validation has no shared-author tab)."""
    cells = tabulate(FACTS)
    values = {
        Dimension.OVERLAP: 3,
        Dimension.BAND: 5,
        Dimension.AUTHORS: 2,
        Dimension.AUTHOR_COUNT: 4,
        Dimension.SHARES_INDEX_AUTHOR: 2,
    }
    per_test_label = sum(_product(values[d] for d in tab) for tab in CROSS_TABS)
    per_validation_label = per_test_label - values[Dimension.SHARES_INDEX_AUTHOR]
    assert len(cells) == 3 * 2 * 2 * (per_test_label + per_validation_label)


def _product(numbers):
    out = 1
    for n in numbers:
        out *= n
    return out


def test_cells_do_not_depend_on_the_order_of_the_facts():
    shuffled = FACTS[:]
    random.Random(0).shuffle(shuffled)
    assert tabulate(shuffled) == tabulate(FACTS)


def test_each_cell_key_appears_once():
    keys = [(c.point, c.split, c.slice, c.label, tuple(c.group.items())) for c in tabulate(FACTS)]
    assert len(keys) == len(set(keys))


def test_a_train_row_is_refused():
    with pytest.raises(ValueError):
        tabulate([*FACTS, a_fact(split=Split.TRAIN, cid="t1")])


def test_a_repeated_conversation_is_refused():
    with pytest.raises(ValueError):
        tabulate([*FACTS, FACTS[0]])


# --- Reconciling with the sweep ------------------------------------------------------------------


def matching_counts():
    """The sweep counts FACTS imply, worked out by hand. Full split, test: positives p1-p5,
    negatives n1-n4; flagged slice: p1, p2, p4, p5 and n1, n2. Validation: v1 and v2 (both
    flagged) on the full split, v1 alone on the slice."""
    flagged_by_point = {  # (tp, fn, fp, tn) on the full split, then on the slice
        CLIPPED_5: ((3, 2, 1, 3), (2, 2, 1, 1)),
        CLIPPED_1: ((1, 4, 0, 4), (1, 3, 0, 2)),
        UNCLIPPED_5: ((3, 2, 1, 3), (3, 1, 1, 1)),
    }
    counts = {}
    for key, ((tp, fn, fp, tn), (s_tp, s_fn, s_fp, s_tn)) in flagged_by_point.items():
        counts[key, Slice.FULL] = dict(tp=tp, fn=fn, fp=fp, tn=tn, val_flagged=2, val_neg=2)
        counts[key, Slice.FLAGGED] = dict(
            tp=s_tp, fn=s_fn, fp=s_fp, tn=s_tn, val_flagged=1, val_neg=1
        )
    return counts


def test_cells_that_sum_to_the_sweep_counts_reconcile():
    reconcile(tabulate(FACTS), a_sweep(matching_counts()))


@pytest.mark.parametrize("field", ["tp", "fp", "fn", "tn", "val_flagged", "val_neg"])
@pytest.mark.parametrize("slice_", list(Slice))
@pytest.mark.parametrize("key", [CLIPPED_5, CLIPPED_1, UNCLIPPED_5])
def test_a_count_that_differs_from_the_sweep_is_refused(key, slice_, field):
    counts = matching_counts()
    counts[key, slice_] = counts[key, slice_] | {field: counts[key, slice_][field] + 1}
    with pytest.raises(ValueError, match=key):
        reconcile(tabulate(FACTS), a_sweep(counts))


def test_a_catch_moved_to_a_miss_is_refused_though_the_totals_agree():
    counts = matching_counts()
    row = counts[CLIPPED_5, Slice.FULL]
    counts[CLIPPED_5, Slice.FULL] = row | {"tp": row["tp"] + 1, "fn": row["fn"] - 1}
    with pytest.raises(ValueError, match=CLIPPED_5):
        reconcile(tabulate(FACTS), a_sweep(counts))


def test_a_cross_tab_that_disagrees_with_the_others_is_refused():
    """One band cell gains a flag: the overlap and author tabs still agree with the sweep, the
    band tab does not."""
    cells = tabulate(FACTS)
    at = cells.index(cell(cells, band="10-49"))
    cells[at] = replace(cells[at], flagged=cells[at].flagged + 1)
    with pytest.raises(ValueError, match=CLIPPED_5):
        reconcile(cells, a_sweep(matching_counts()))


# --- AC #2: recall without overlap ---------------------------------------------------------------


def positives(band, overlap, n, caught):
    return [
        a_fact(band=band, overlap=overlap, flagged=(i < caught,) * 3, cid=f"{band}-{overlap}-{i}")
        for i in range(n)
    ]


def test_recall_holds_when_within_band_rates_sit_inside_each_others_intervals():
    """10-49: 5 of 10 without overlap, 6 of 10 with it. Wilson 95% intervals: about 24-76% and
    31-83%, each holding the other's rate."""
    rows = positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5) + positives(
        LengthBand.MEDIUM, Overlap.HARMFUL, 10, 6
    )
    result = recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert result.caught_without == Rate(5, 11)
    assert result.by_band[LengthBand.MEDIUM] == (Rate(5, 10), Rate(6, 10))
    assert result.holds


@pytest.mark.parametrize(
    ("without", "with_"),
    [
        ((1, 20), (19, 20)),  # far apart
        # The intervals overlap (about 11-60% and 40-89%), but 70% lies outside the first:
        # overlapping intervals are not the rule.
        ((3, 10), (7, 10)),
        # 2% lies inside 0 of 10's interval (0-28%), but 0% lies outside 2 of 100's (about
        # 0.6-7%): both directions are checked.
        ((0, 10), (2, 100)),
    ],
)
def test_recall_does_not_hold_unless_each_rate_sits_inside_the_others_interval(without, with_):
    rows = positives(LengthBand.LONG, Overlap.NONE, without[1], without[0]) + positives(
        LengthBand.LONG, Overlap.HARMFUL, with_[1], with_[0]
    )
    assert recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL).holds is False


def test_recall_is_undecided_when_no_band_has_positives_of_both_kinds():
    rows = positives(LengthBand.MEDIUM, Overlap.HARMFUL, 10, 5)
    assert recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL).holds is None


def test_no_catch_at_all_gives_an_empty_share():
    rows = positives(LengthBand.MEDIUM, Overlap.NONE, 10, 0)
    assert recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL).caught_without == Rate(
        0, 0
    )


def test_recall_reads_test_positives_of_the_slice_only():
    """Negatives, validation positives and (on the slice) single-author positives change nothing."""
    core = positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5) + positives(
        LengthBand.MEDIUM, Overlap.HARMFUL, 10, 6
    )
    noise = [
        a_fact(label=False, flagged=(True,) * 3, cid="neg"),
        a_fact(split=Split.VALIDATION, flagged=(True,) * 3, cid="val-pos"),
        a_fact(multiple_authors=False, overlap=Overlap.NONE, flagged=(True,) * 3, cid="solo"),
    ]
    flagged = recall_without_overlap(tabulate(core + noise), CLIPPED_5, Slice.FLAGGED)
    assert flagged.by_band[LengthBand.MEDIUM] == (Rate(5, 10), Rate(6, 10))
    assert flagged.caught_without == Rate(5, 11)
    full = recall_without_overlap(tabulate(core + noise), CLIPPED_5, Slice.FULL)
    assert full.by_band[LengthBand.MEDIUM] == (Rate(6, 11), Rate(6, 10))  # "solo" counts here


def test_benign_overlap_counts_as_no_harmful_overlap():
    """AC #2 asks about harmful-only overlap: a positive whose lines are only benign or on both
    sides belongs with the no-overlap ones."""
    rows = positives(LengthBand.MEDIUM, Overlap.BENIGN, 4, 2) + positives(
        LengthBand.MEDIUM, Overlap.HARMFUL, 4, 2
    )
    result = recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert result.by_band[LengthBand.MEDIUM] == (Rate(2, 4), Rate(2, 4))
    assert result.caught_without == Rate(2, 4)


def test_bands_skewness_cannot_flag_are_left_out_of_the_comparison():
    rows = (
        positives(LengthBand.UNDER_FLOOR, Overlap.NONE, 5, 0)
        + positives(LengthBand.UNDER_FLOOR, Overlap.HARMFUL, 5, 0)
        + positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5)
        + positives(LengthBand.MEDIUM, Overlap.HARMFUL, 10, 5)
    )
    result = recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert set(result.by_band) == {LengthBand.MEDIUM, LengthBand.LONG}


def test_a_band_without_positives_of_both_kinds_does_not_decide_whether_recall_holds():
    """50+ holds only overlapping positives, so only 10-49 is compared, and it holds."""
    rows = (
        positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5)
        + positives(LengthBand.MEDIUM, Overlap.HARMFUL, 10, 5)
        + positives(LengthBand.LONG, Overlap.HARMFUL, 10, 10)
    )
    result = recall_without_overlap(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert result.by_band[LengthBand.LONG] == (Rate(0, 0), Rate(10, 10))
    assert result.holds


# --- AC #3: the validation-to-test gap explained by band mix -------------------------------------


def negatives(split, band, n, flagged):
    return [
        a_fact(
            split=split,
            label=False,
            band=band,
            flagged=(i < flagged,) * 3,
            cid=f"{split}-{band}-{i}",
        )
        for i in range(n)
    ]


def test_a_gap_the_band_mix_accounts_for_is_fully_explained():
    """Validation: 10 of 100 at 10-49 and 30 of 100 at 50+ (20%). Test: the same rates per band
    (10 of 100 at 10-49 is 30 of 300; 30 of 100 at 50+) and 100 unflaggable 1-5 chats: 60 of
    500 (12%). Reweighted to validation's mix, test's rate is 0.5 x 10% + 0.5 x 30% = 20%, so the
    mix explains the whole 8-point gap."""
    rows = (
        negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 10)
        + negatives(Split.VALIDATION, LengthBand.LONG, 100, 30)
        + negatives(Split.TEST, LengthBand.MEDIUM, 300, 30)
        + negatives(Split.TEST, LengthBand.LONG, 100, 30)
        + negatives(Split.TEST, LengthBand.UNDER_SLICE, 100, 0)
    )
    gap = gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert gap.validation == Rate(40, 200)
    assert gap.test == Rate(60, 500)
    assert gap.test_at_validation_mix == pytest.approx(0.20)
    assert gap.explained == pytest.approx(1.0)
    assert gap.share_flaggable == {Split.VALIDATION: Rate(200, 200), Split.TEST: Rate(400, 500)}


def test_a_gap_the_mix_does_not_account_for_is_not_explained():
    """Same mix on both splits (all 10-49), different rates: 20 of 100 against 10 of 100."""
    rows = negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 20) + negatives(
        Split.TEST, LengthBand.MEDIUM, 100, 10
    )
    gap = gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert gap.test_at_validation_mix == pytest.approx(0.10)
    assert gap.explained == pytest.approx(0.0)


def test_no_gap_leaves_nothing_to_explain():
    rows = negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 10) + negatives(
        Split.TEST, LengthBand.MEDIUM, 100, 10
    )
    assert gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL).explained is None


def test_a_mix_that_widens_the_gap_shows_as_a_negative_share():
    """Validation 20% (10 of 100 at 10-49, 30 of 100 at 50+). Test 75 of 400 (18.75%): 15 of 100
    at 10-49, 60 of 300 at 50+. At validation's mix test would reach 17.5%, further from 20%:
    explained = (17.5 - 18.75) / (20 - 18.75) = -1."""
    rows = (
        negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 10)
        + negatives(Split.VALIDATION, LengthBand.LONG, 100, 30)
        + negatives(Split.TEST, LengthBand.MEDIUM, 100, 15)
        + negatives(Split.TEST, LengthBand.LONG, 300, 60)
    )
    gap = gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL)
    assert gap.test_at_validation_mix == pytest.approx(0.175)
    assert gap.explained == pytest.approx(-1.0)


def test_the_gap_reads_negatives_of_the_slice_only():
    """Positives and (on the slice) single-author negatives change nothing."""
    core = negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 20) + negatives(
        Split.TEST, LengthBand.MEDIUM, 100, 10
    )
    noise = [
        a_fact(split=Split.VALIDATION, flagged=(True,) * 3, cid="val-pos"),
        a_fact(flagged=(True,) * 3, cid="test-pos"),
        a_fact(label=False, multiple_authors=False, flagged=(True,) * 3, cid="solo"),
    ]
    gap = gap_by_mix(tabulate(core + noise), CLIPPED_5, Slice.FLAGGED)
    assert (gap.validation, gap.test) == (Rate(20, 100), Rate(10, 100))


def test_a_gap_without_validation_negatives_is_refused():
    rows = negatives(Split.TEST, LengthBand.MEDIUM, 10, 1)
    with pytest.raises(ValueError):
        gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL)


def test_a_validation_band_with_no_test_negatives_cannot_be_reweighted():
    rows = negatives(Split.VALIDATION, LengthBand.LONG, 10, 1) + negatives(
        Split.TEST, LengthBand.MEDIUM, 10, 1
    )
    with pytest.raises(ValueError, match="50\\+"):
        gap_by_mix(tabulate(rows), CLIPPED_5, Slice.FULL)


# --- What may be committed -----------------------------------------------------------------------


def a_document():
    """A committed document built from real results, so the check sees the keys the real file
    has (``group`` keys such as ``authors`` and ``shares_index_author``, ``validation``)."""
    medium = positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5) + positives(
        LengthBand.MEDIUM, Overlap.HARMFUL, 10, 6
    )
    gap_rows = negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 20) + negatives(
        Split.TEST, LengthBand.MEDIUM, 100, 10
    )
    cells = tabulate(FACTS)
    return breakdown_document(
        meta={"sweep_sha256": "ab", "band_edges": list(BAND_EDGES), "n_harmful_only_texts": 2},
        cells=cells,
        recall=[recall_without_overlap(tabulate(medium), CLIPPED_5, Slice.FULL)],
        gaps=[gap_by_mix(tabulate(gap_rows), CLIPPED_5, Slice.FULL)],
    )


def test_the_document_names_its_kind_and_schema_and_holds_every_cell():
    document = a_document()
    assert (document["kind"], document["schema"]) == (BREAKDOWN_KIND, BREAKDOWN_SCHEMA)
    assert len(document["cells"]) == len(tabulate(FACTS))
    json.dumps(document, allow_nan=False)  # JSON-ready as it stands


def test_a_real_document_passes_the_check():
    check_aggregate(a_document())


def test_counts_of_authors_may_be_committed():
    check_aggregate({"meta": {"n_authors": 2, "n_texts_shared_test": 42880}})


@pytest.mark.parametrize(
    "bad",
    [
        {"id": "c1"},
        {"cells": [{"conversation_id": "c1", "n": 1}]},
        {"meta": {"authors": 2}},
        {"meta": {"author_count": 2}},  # a count must say so with n_
        {"meta": {"n_ids": "c1"}},  # n_ but not an int
        {"meta": {"example_text": "hello"}},
        {"a": {"b": {"c": {"id": 1}}}},  # at any depth
        {"ids": []},
        {"cells": ["c1", "c2"]},  # a list of strings could be ids or lines
        {"cells": [("c1", "c2")]},
        {"cells": [[1, 2]]},  # nested rows
        {"scores": [0.12, 0.7, 0.3]},  # scores in dataset order
        {"flags": [True, False]},
        {"cells": [{"group": {"speaker": "x"}, "n": 1}]},  # a group key that is no Dimension
        {"meta": {"x": float("nan")}},
        {"meta": {"x": {"a", "b"}}},
        {1: "a"},
    ],
)
def test_anything_that_could_carry_a_conversation_is_refused(bad):
    with pytest.raises(ValueError):
        check_aggregate(bad)


SMALL = {"schema": 1, "meta": {"band_edges": [6, 10, 50]}, "cells": [{"n": 3, "flagged": 1}]}


def test_the_committed_file_is_written_as_json_with_a_trailing_newline(tmp_path):
    path = tmp_path / "breakdown.json"
    write_breakdown(SMALL, path, root=tmp_path)
    text = path.read_text(encoding="utf-8")
    assert json.loads(text) == SMALL
    assert text.endswith("}\n")


def test_the_same_value_writes_the_same_bytes(tmp_path):
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    write_breakdown(SMALL, first, root=tmp_path)
    write_breakdown(dict(reversed(list(SMALL.items()))), second, root=tmp_path)
    assert first.read_bytes() == second.read_bytes()


@pytest.mark.parametrize("private", ["results/private", "artifacts"])
def test_the_committed_file_refuses_a_private_path_and_writes_nothing(tmp_path, private):
    path = tmp_path / private / "breakdown.json"
    with pytest.raises(ValueError):
        write_breakdown(SMALL, path, root=tmp_path)
    assert not path.exists()


def test_a_symlink_into_a_private_directory_is_refused(tmp_path):
    (tmp_path / "results" / "private").mkdir(parents=True)
    (tmp_path / "out").symlink_to(tmp_path / "results" / "private")
    with pytest.raises(ValueError):
        write_breakdown(SMALL, tmp_path / "out" / "breakdown.json", root=tmp_path)


@pytest.mark.parametrize("bad", [{"id": "c1"}, {"meta": {"x": float("nan")}}])
def test_the_committed_file_refuses_what_the_check_refuses(tmp_path, bad):
    path = tmp_path / "breakdown.json"
    with pytest.raises(ValueError):
        write_breakdown(bad, path, root=tmp_path)
    assert not path.exists()
    assert not list(tmp_path.iterdir())  # no partial file either


def test_importing_the_breakdown_loads_neither_sentinel_nor_torch():
    """The notebook and the tests read it in the root environment."""
    import subprocess
    import sys

    code = (
        "import sys, grooming_eval.sentinel_breakdown; "
        "print(any(m in sys.modules for m in ('sentinel', 'torch')))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_a_hand_built_index_sides_shows_counts_only():
    assert repr(IndexSides(frozenset({"x"}), frozenset())) == "IndexSides(harmful_only=1, benign=0)"


# --- Reading a committed breakdown back ----------------------------------------------------------


def test_the_headline_is_the_first_reported_point():
    assert HEADLINE == CLIPPED_5


def written(tmp_path, document=None):
    path = tmp_path / "breakdown.json"
    write_breakdown(document or a_document(), path, root=tmp_path)
    return path


def test_a_written_breakdown_reads_back_as_the_values_it_was_built_from(tmp_path):
    breakdown = read_breakdown(written(tmp_path))
    assert breakdown.cells == tuple(tabulate(FACTS))
    medium = positives(LengthBand.MEDIUM, Overlap.NONE, 10, 5) + positives(
        LengthBand.MEDIUM, Overlap.HARMFUL, 10, 6
    )
    assert breakdown.recall == (recall_without_overlap(tabulate(medium), CLIPPED_5, Slice.FULL),)
    gap_rows = negatives(Split.VALIDATION, LengthBand.MEDIUM, 100, 20) + negatives(
        Split.TEST, LengthBand.MEDIUM, 100, 10
    )
    assert breakdown.gaps == (gap_by_mix(tabulate(gap_rows), CLIPPED_5, Slice.FULL),)
    assert breakdown.points == {KEY[p]: p for p in ANALYSED}
    assert breakdown.meta["sweep_sha256"] == "ab"


def test_the_reader_rebuilds_enums_not_strings(tmp_path):
    breakdown = read_breakdown(written(tmp_path))
    cell = breakdown.cells[0]
    assert type(cell.split) is Split and type(cell.slice) is Slice
    assert all(type(d) is Dimension for d in cell.group)
    assert all(type(b) is LengthBand for b in breakdown.recall[0].by_band)


def test_rate_looks_up_one_group(tmp_path):
    breakdown = read_breakdown(written(tmp_path))
    expected = [
        c.rate
        for c in tabulate(FACTS)
        if (c.point, c.split, c.slice, c.label) == (CLIPPED_5, Split.TEST, Slice.FULL, False)
        and dict(c.group) == {Dimension.SHARES_INDEX_AUTHOR: "no"}
    ]
    assert (
        breakdown.rate(CLIPPED_5, Split.TEST, Slice.FULL, False, shares_index_author="no")
        == expected[0]
    )


@pytest.mark.parametrize(
    "lookup",
    [
        lambda b: b.rate(CLIPPED_5, Split.VALIDATION, Slice.FULL, False, shares_index_author="no"),
        lambda b: b.rate("missing@0.05", Split.TEST, Slice.FULL, True, band="10-49"),
        lambda b: b.recall_at(CLIPPED_1, Slice.FULL),
        lambda b: b.gap_at(CLIPPED_5, Slice.FLAGGED),
    ],
)
def test_a_lookup_that_matches_nothing_says_what_it_looked_for(tmp_path, lookup):
    with pytest.raises(LookupError, match="expected one .*, found 0"):
        lookup(read_breakdown(written(tmp_path)))


@pytest.mark.parametrize(
    ("kind", "schema"), [("sentinel-sweep", BREAKDOWN_SCHEMA), (BREAKDOWN_KIND, 99)]
)
def test_the_reader_refuses_another_kind_or_schema(tmp_path, kind, schema):
    path = written(tmp_path, a_document() | {"kind": kind, "schema": schema})
    with pytest.raises(ValueError, match="is not a sentinel-breakdown file of schema 2"):
        read_breakdown(path)


# --- The run script's provenance -----------------------------------------------------------------


@pytest.fixture(scope="module")
def run_script():
    from scripts import load_script

    return load_script("break_down_sentinel_pan2012")


@pytest.mark.parametrize(
    ("prefix", "recorded"),
    [("envs/spike-b/.venv", "envs/spike-b/.venv"), (".venv-sentinel", ".venv-sentinel")],
)
def test_the_script_records_the_environment_it_ran_in(run_script, monkeypatch, prefix, recorded):
    monkeypatch.setattr(sys, "prefix", str(run_script.REPO_ROOT / prefix))
    assert run_script.environment() == recorded


def test_an_environment_outside_the_repository_is_recorded_by_name_only(
    run_script, monkeypatch, tmp_path
):
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "somewhere" / "venv"))
    assert run_script.environment() == "venv"  # no local path in a committed file
