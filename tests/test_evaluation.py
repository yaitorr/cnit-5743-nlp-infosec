"""The glue from scored conversations to the committed sweep (TASK-11 AC #3, #5, #6; decision-75).

Every record is built by hand, so each count below can be checked on paper. The metric values
themselves come from ``grooming_eval.metrics``, tested on their own; what is tested here is which
conversations, thresholds and flags reach them.
"""

import json
import math
from dataclasses import asdict, replace

import pytest

from grooming_eval.data import Split
from grooming_eval.data.leakage import LeakageCounts
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    FULL_SPLIT,
    HIGHEST_SCORE,
    ID_LIKE_KEYS,
    SLICES,
    SWEEP_SCHEMA,
    Configuration,
    Grid,
    NearRule,
    ReportedPoint,
    Slice,
    SweepFile,
    SweepInput,
    SweepMeta,
    flag_positions,
    in_flagged_slice,
    near_highest_score,
    read_sweep,
    selection_negatives,
    sweep,
    sweep_all,
    write_sweep,
)
from grooming_eval.harness import ScoredConversation
from grooming_eval.metrics import latency_f1, p_from_anchor

CONFIG = Configuration(detector="sentinel", score="clipped", aggregator="skewness")


def rec(cid, scores, *, label=False, split=Split.TEST, authors=True):
    return ScoredConversation(
        id=cid, split=split, label=label, has_multiple_authors=authors, scores=tuple(scores)
    )


# --- The flagged slice (decision-56) -----------------------------------------------------------


@pytest.mark.parametrize(
    ("n_messages", "authors", "expected"),
    [
        pytest.param(6, True, True, id="six-messages-two-authors"),
        pytest.param(5, True, False, id="five-is-too-short"),
        pytest.param(6, False, False, id="one-author"),
        pytest.param(0, False, False, id="empty"),
    ],
)
def test_flagged_slice_edges(n_messages, authors, expected):
    assert in_flagged_slice(rec("c", [0.0] * n_messages, authors=authors)) is expected


def test_slices_map_each_name_to_its_membership_test():
    short = rec("s", [0.0])
    assert set(SLICES) == set(Slice)
    assert SLICES[Slice.FULL](short) is True
    assert SLICES[Slice.FLAGGED] is in_flagged_slice


# --- Choosing and applying a threshold ---------------------------------------------------------


def test_selection_negatives_are_the_validation_negatives_scores():
    records = [
        rec("n", [0.1, 0.4], split=Split.VALIDATION),
        rec("p", [0.9], label=True, split=Split.VALIDATION),
        rec("e", [], split=Split.VALIDATION),
    ]
    assert selection_negatives(records) == [(0.1, 0.4), ()]


@pytest.mark.parametrize("split", [Split.TRAIN, Split.TEST])
def test_selection_refuses_any_record_not_from_validation(split):
    """AC #3: train scores are inflated against their own index; test is never for choosing."""
    records = [rec("v", [0.1], split=Split.VALIDATION), rec("x", [0.2], label=True, split=split)]
    with pytest.raises(ValueError, match=split.value):
        selection_negatives(records)


def test_flag_positions_are_labels_and_first_flags_in_order():
    records = [
        rec("a", [0.1, 0.5, 0.2], label=True),  # crosses 0.5 at message 2, stays flagged
        rec("b", [0.4, 0.49]),
        rec("c", []),
    ]
    assert flag_positions(records, 0.5) == ([True, False, False], [2, None, None])


# --- The sweep ---------------------------------------------------------------------------------

LONG = 6  # messages: enough for the flagged slice


def validation_set():
    """Ten negatives whose highest scores are 0.1 .. 1.0; the five highest are long chats.

    Positives score above everything: they must not move the threshold. With 10 negatives,
    max_fpr 0.2 allows 2 flagged, so the threshold sits just above 0.8; max_fpr 0.1 allows 1, so
    just above 0.9.
    """
    short = [rec(f"vs{k}", [k / 10], split=Split.VALIDATION) for k in range(1, 6)]
    long = [
        rec(f"vl{k}", [0.0] * (LONG - 1) + [k / 10], split=Split.VALIDATION) for k in range(6, 11)
    ]
    positive = [rec("vp", [5.0] * LONG, label=True, split=Split.VALIDATION)]
    return [*short, *long, *positive]


def held_out_records():
    return [
        # Its highest score is not its last, so "near the threshold" must use the highest.
        rec("p-long", [0.0, 0.0, 0.85, 0.95, 0.95, 0.5], label=True),
        rec("p-short", [0.5], label=True),
        rec("n-long", [0.99] * LONG),
        rec("n-short", [0.1]),
        rec("n-close", [0.85]),  # flagged at 0.2, not at 0.1; near the threshold at both
    ]


NEAR = 0.06  # 0.95 vs 0.9 and 0.85 vs 0.8 or 0.9 are within it; 0.99 vs 0.9 is not

GRID = Grid(
    max_fprs=(0.1, 0.2),
    p_anchors=(15, 90),
    max_messages=LONG,
    slices=(Slice.FULL, Slice.FLAGGED),
)


@pytest.fixture(scope="module")
def result():
    return sweep(
        CONFIG,
        validation_set(),
        held_out_records(),
        GRID,
        near_tolerance=NEAR,
        near=HIGHEST_SCORE,
        evaluation=FULL_SPLIT,
        sampling=None,
    )


def row(rows, max_fpr, anchor, slice_):
    (match,) = [r for r in rows if (r.max_fpr, r.p_anchor, r.slice) == (max_fpr, anchor, slice_)]
    return match


def test_one_row_per_grid_cell_in_grid_order(result):
    rows, _ = result
    assert [(r.max_fpr, r.p_anchor, r.slice) for r in rows] == [
        (f, m, s) for f in GRID.max_fprs for m in GRID.p_anchors for s in GRID.slices
    ]
    assert all(r.configuration == CONFIG for r in rows)


def test_the_threshold_comes_from_validation_negatives_only(result):
    rows, _ = result
    assert row(rows, 0.2, 15, Slice.FULL).threshold == math.nextafter(0.8, math.inf)
    assert row(rows, 0.1, 15, Slice.FULL).threshold == math.nextafter(0.9, math.inf)


def test_one_threshold_serves_every_slice(result):
    """decision-75: the slice changes which chats are counted, not the operating point."""
    rows, _ = result
    for max_fpr in GRID.max_fprs:
        full, flagged = (row(rows, max_fpr, 15, s) for s in (Slice.FULL, Slice.FLAGGED))
        assert full.threshold == flagged.threshold
        assert (full.selection_n_flagged, full.selection_n_negatives) == (
            flagged.selection_n_flagged,
            flagged.selection_n_negatives,
        )


def test_selection_and_per_slice_validation_counts(result):
    rows, _ = result
    full, flagged = row(rows, 0.2, 15, Slice.FULL), row(rows, 0.2, 15, Slice.FLAGGED)
    assert (full.selection_n_flagged, full.selection_n_negatives) == (2, 10)
    assert (full.validation_n_flagged, full.validation_n_negatives) == (2, 10)
    assert (flagged.validation_n_flagged, flagged.validation_n_negatives) == (2, 5)  # 40% > 20%


@pytest.mark.parametrize("anchor", [15, 90])
def test_full_split_counts_and_latency_at_each_anchor(result, anchor):
    rows, _ = result
    r = row(rows, 0.2, anchor, Slice.FULL)
    assert (r.tp, r.fp, r.fn, r.tn) == (1, 2, 1, 1)
    assert r.p == p_from_anchor(anchor)
    expected = latency_f1(
        [True, True, False, False, False], [3, None, 1, None, 1], p=p_from_anchor(anchor)
    )
    assert (r.precision, r.recall, r.f1, r.speed, r.f_latency) == (
        expected.precision,
        expected.recall,
        expected.f1,
        expected.speed,
        expected.f_latency,
    )


def test_the_flagged_slice_drops_the_short_chats(result):
    rows, _ = result
    r = row(rows, 0.2, 15, Slice.FLAGGED)
    assert (r.tp, r.fp, r.fn, r.tn) == (1, 1, 0, 0)


def test_a_stricter_target_flags_later(result):
    rows, curves = result
    strict = [c for c in curves if (c.max_fpr, c.slice) == (0.1, Slice.FULL)][0]
    assert strict.positives_flagged == (0, 0, 0, 1, 1, 1)  # 0.95 at message 4 clears 0.9
    assert row(rows, 0.1, 15, Slice.FULL).tp == 1


@pytest.mark.parametrize(
    ("max_fpr", "slice_", "expected"),
    [
        pytest.param(0.1, Slice.FULL, (1, 1), id="full-0.95-above-and-0.85-below-0.9"),
        pytest.param(0.2, Slice.FULL, (0, 1), id="full-only-0.85-above-0.8"),
        pytest.param(0.1, Slice.FLAGGED, (1, 0), id="flagged-the-short-0.85-is-not-in-it"),
        pytest.param(0.2, Slice.FLAGGED, (0, 0), id="flagged-none"),
    ],
)
def test_near_threshold_counts_both_sides_by_class_within_the_slice(
    result, max_fpr, slice_, expected
):
    """A highest score within near_tolerance of the threshold, above or below, could flip."""
    rows, _ = result
    r = row(rows, max_fpr, 15, slice_)
    assert (r.n_near_positives, r.n_near_negatives) == expected


@pytest.mark.parametrize(
    ("scores", "expected"),
    [
        pytest.param([0.25, 0.75, 0.0], True, id="highest-at-the-upper-edge"),
        pytest.param([0.25, 0.0], True, id="highest-at-the-lower-edge"),
        pytest.param([0.875, 0.5], False, id="highest-outside-though-last-is-at-the-threshold"),
        pytest.param([], False, id="empty"),
    ],
)
def test_the_default_near_test_compares_the_highest_score_inclusively(scores, expected):
    assert near_highest_score(0.25)(rec("c", scores), 0.5) is expected


def test_a_given_near_test_decides_the_near_counts_at_each_rows_threshold():
    """The sweep builds the near test from its own tolerance, asks it about every test record at
    each threshold it chose, and counts its answers by class within the slice, whatever the
    highest scores are."""
    asked, built_with = [], []

    def near(record, threshold):
        asked.append((record.id, threshold))
        return record.id in {"p-short", "n-short"}  # neither is long enough for the flagged slice

    def build(tolerance):
        built_with.append(tolerance)
        return near

    rule = NearRule(name="short_ones", build=build)
    rows, _ = sweep(
        CONFIG,
        validation_set(),
        held_out_records(),
        GRID,
        near_tolerance=NEAR,
        near=rule,
        evaluation=FULL_SPLIT,
        sampling=None,
    )
    assert built_with == [NEAR]
    assert {r.near_rule for r in rows} == {"short_ones"}
    for r in rows:
        assert (r.n_near_positives, r.n_near_negatives) == (
            (1, 1) if r.slice is Slice.FULL else (0, 0)
        )
    thresholds = {r.max_fpr: r.threshold for r in rows}
    assert sorted(asked) == sorted(
        (record.id, thresholds[f]) for f in GRID.max_fprs for record in held_out_records()
    )
    assert {r.near_tolerance for r in rows} == {NEAR}


def test_every_row_names_the_near_rule_it_was_given(result):
    """A reader joining detectors' rows cell by cell can tell which rule each near count used
    (decision-97). The name is pinned: it is what committed rows say."""
    rows, _ = result
    assert HIGHEST_SCORE.name == "highest_score"
    assert {r.near_rule for r in rows} == {"highest_score"}


@pytest.mark.parametrize("name", ["", "two words", "a,b", "x" * 65])
def test_a_near_rule_name_must_be_one_short_token(name):
    """It is written on every committed row, so nothing but a short label fits there."""
    with pytest.raises(ValueError, match="name"):
        NearRule(name=name, build=near_highest_score)


def test_curves_span_the_fixed_range_with_their_counts(result):
    _, curves = result
    assert [(c.max_fpr, c.slice) for c in curves] == [
        (f, s) for f in GRID.max_fprs for s in GRID.slices
    ]
    c = [c for c in curves if (c.max_fpr, c.slice) == (0.2, Slice.FULL)][0]
    assert c.messages_seen == (1, 2, 3, 4, 5, 6)
    assert (c.positives_flagged, c.n_positives) == ((0, 0, 1, 1, 1, 1), 2)
    assert (c.negatives_flagged, c.n_negatives) == ((2, 2, 2, 2, 2, 2), 3)


def test_the_flagged_slice_has_its_own_curve(result):
    _, curves = result
    (c,) = [c for c in curves if (c.max_fpr, c.slice) == (0.2, Slice.FLAGGED)]
    assert (c.positives_flagged, c.n_positives) == ((0, 0, 1, 1, 1, 1), 1)
    assert (c.negatives_flagged, c.n_negatives) == ((1, 1, 1, 1, 1, 1), 1)


def test_rows_and_curves_carry_no_ids(result):
    rows, curves = result
    ids = {r.id for r in [*validation_set(), *held_out_records()]}
    dumped = repr([asdict(x) for x in [*rows, *curves]])
    assert not any(i in dumped for i in ids)


def test_the_test_side_must_be_test():
    with pytest.raises(ValueError, match="validation"):
        sweep(
            CONFIG,
            validation_set(),
            validation_set(),
            GRID,
            near_tolerance=NEAR,
            near=HIGHEST_SCORE,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


def test_a_slice_without_positives_stops_the_sweep():
    """decision-79: a slice with an empty class most likely means the wrong records were passed."""
    short_positives_only = [r for r in held_out_records() if r.label and len(r.scores) < LONG]
    with pytest.raises(ValueError, match="positive"):
        sweep(
            CONFIG,
            validation_set(),
            [*short_positives_only, rec("n", [0.1] * LONG)],
            GRID,
            near_tolerance=NEAR,
            near=HIGHEST_SCORE,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


def test_the_validation_side_must_be_validation():
    with pytest.raises(ValueError, match="test"):
        sweep(
            CONFIG,
            held_out_records(),
            held_out_records(),
            GRID,
            near_tolerance=NEAR,
            near=HIGHEST_SCORE,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


# --- The committed file ------------------------------------------------------------------------


CARVE_OUT = CarveOutCounts(
    share=0.2,
    salt="test-salt",
    n_groups=(20, 10),
    n_validation_groups=(4, 2),
    n_index_side=(16, 8),
    n_validation=(4, 2),
    largest_group=(1, 1),
)
LEAKAGE = LeakageCounts(
    min_length=6,
    n_equal=(1, 0),
    n_containing=(0, 1),
    n_contained=(0, 0),
    n_short_equal=(2, 0),
    n_texts_shared_validation=3,
    n_texts_shared_test=5,
)
META = SweepMeta(
    dataset="pan2012",
    pins={"environment": "A", "encoder_revision": "abc"},
    settings={"top_k": 5, "neg_to_pos_ratio": 10.0},
    carve_out=CARVE_OUT,
    leakage=LEAKAGE,
    reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.05),),
)


@pytest.fixture
def sweep_file(result):
    rows, curves = result
    return SweepFile(
        schema=SWEEP_SCHEMA,
        grid=GRID,
        evaluation=FULL_SPLIT,
        sampling=None,
        meta=META,
        rows=tuple(rows),
        curves=tuple(curves),
    )


def test_the_sweep_file_round_trips(tmp_path, sweep_file):
    path = tmp_path / "results" / "sweep.json"
    path.parent.mkdir()
    # One row with a rule of its own, so a reader that filled the name in would fail here.
    rows = (replace(sweep_file.rows[0], near_rule="custom:1"), *sweep_file.rows[1:])
    sweep_file = replace(sweep_file, rows=rows)
    write_sweep(sweep_file, path)
    back = read_sweep(path)
    assert back == sweep_file
    # Slice is a StrEnum, so "full" == Slice.FULL: equality alone would let plain strings through.
    assert all(type(s) is Slice for s in back.grid.slices)
    assert all(type(r.slice) is Slice for r in [*back.rows, *back.curves])


def test_each_grid_cell_looks_up_its_own_row_and_curve(sweep_file):
    """Every key field takes part: a lookup that ignored one would return another cell's entry."""
    cells = [(f, m, s) for f in GRID.max_fprs for m in GRID.p_anchors for s in GRID.slices]
    rows = [sweep_file.row(CONFIG, max_fpr=f, p_anchor=m, slice_=s) for f, m, s in cells]
    assert [(r.configuration, r.max_fpr, r.p_anchor, r.slice) for r in rows] == [
        (CONFIG, *cell) for cell in cells
    ]
    curve_cells = [(f, s) for f in GRID.max_fprs for s in GRID.slices]
    curves = [sweep_file.curve(CONFIG, max_fpr=f, slice_=s) for f, s in curve_cells]
    assert [(c.configuration, c.max_fpr, c.slice) for c in curves] == [
        (CONFIG, *cell) for cell in curve_cells
    ]


def test_a_file_read_back_is_looked_up_by_value(tmp_path, sweep_file):
    """The notebook looks up a file read from disk with keys built on their own, so a lookup that
    compared identity (or indexed by object) would find nothing there."""
    path = tmp_path / "sweep.json"
    write_sweep(sweep_file, path)
    back = read_sweep(path)
    fresh = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
    row = back.row(fresh, max_fpr=0.1, p_anchor=15, slice_=Slice.FLAGGED)
    curve = back.curve(fresh, max_fpr=0.2, slice_=Slice.FULL)
    assert (row.configuration, row.max_fpr, row.p_anchor, row.slice) == (
        CONFIG,
        0.1,
        15,
        Slice.FLAGGED,
    )
    assert (curve.configuration, curve.max_fpr, curve.slice) == (CONFIG, 0.2, Slice.FULL)
    assert row == sweep_file.row(CONFIG, max_fpr=0.1, p_anchor=15, slice_=Slice.FLAGGED)
    assert curve == sweep_file.curve(CONFIG, max_fpr=0.2, slice_=Slice.FULL)


def test_a_lookup_tells_configurations_apart(sweep_file):
    other = replace(CONFIG, aggregator="top3_mean")
    both = replace(
        sweep_file,
        rows=(*sweep_file.rows, *(replace(r, configuration=other) for r in sweep_file.rows)),
        curves=(*sweep_file.curves, *(replace(c, configuration=other) for c in sweep_file.curves)),
    )
    cell = {"max_fpr": 0.1, "slice_": Slice.FULL}
    row, curve = sweep_file.row(CONFIG, p_anchor=15, **cell), sweep_file.curve(CONFIG, **cell)
    for configuration in (CONFIG, other):
        assert both.row(configuration, p_anchor=15, **cell) == replace(
            row, configuration=configuration
        )
        assert both.curve(configuration, **cell) == replace(curve, configuration=configuration)


@pytest.mark.parametrize(
    ("configuration", "max_fpr"),
    [
        pytest.param(CONFIG, 0.05, id="rate-not-in-the-grid"),
        pytest.param(replace(CONFIG, score="unclipped"), 0.1, id="not-swept"),
    ],
)
def test_a_cell_the_file_does_not_hold_is_a_lookup_error(sweep_file, configuration, max_fpr):
    with pytest.raises(LookupError, match="^no row"):
        sweep_file.row(configuration, max_fpr=max_fpr, p_anchor=15, slice_=Slice.FULL)
    with pytest.raises(LookupError, match="^no curve"):
        sweep_file.curve(configuration, max_fpr=max_fpr, slice_=Slice.FULL)


def test_an_anchor_or_slice_the_file_does_not_hold_is_a_lookup_error(sweep_file):
    full_only = replace(
        sweep_file,
        rows=tuple(r for r in sweep_file.rows if r.slice is Slice.FULL),
        curves=tuple(c for c in sweep_file.curves if c.slice is Slice.FULL),
    )
    with pytest.raises(LookupError, match="^no row"):
        full_only.row(CONFIG, max_fpr=0.1, p_anchor=30, slice_=Slice.FULL)
    with pytest.raises(LookupError, match="^no row"):
        full_only.row(CONFIG, max_fpr=0.1, p_anchor=15, slice_=Slice.FLAGGED)
    with pytest.raises(LookupError, match="^no curve"):
        full_only.curve(CONFIG, max_fpr=0.1, slice_=Slice.FLAGGED)


# A second entry for a cell differs from the first only outside the key, so a check that compared
# whole entries would miss it.
OTHER_NUMBERS = {"rows": {"tp": 0}, "curves": {"n_positives": 99}}


@pytest.mark.parametrize("field", ["rows", "curves"])
def test_a_cell_held_twice_is_refused_when_the_file_is_built(sweep_file, field):
    """A loop over the rows would count it twice, and neither copy is the answer."""
    first, *rest = getattr(sweep_file, field)
    again = replace(first, **OTHER_NUMBERS[field])
    with pytest.raises(ValueError, match=f"^two {field[:-1]}s for one cell"):
        replace(sweep_file, **{field: (first, *rest, again)})


@pytest.mark.parametrize(
    ("field", "changes"),
    [
        pytest.param("rows", {"max_fpr": 0.05}, id="row-rate"),
        pytest.param("rows", {"p_anchor": 30}, id="row-anchor"),
        pytest.param("curves", {"max_fpr": 0.05}, id="curve-rate"),
    ],
)
def test_a_cell_outside_the_grid_is_refused_when_the_file_is_built(sweep_file, field, changes):
    first, *rest = getattr(sweep_file, field)
    (axis,) = changes
    with pytest.raises(ValueError, match=f"^a {field[:-1]} outside the grid's {axis} values"):
        replace(sweep_file, **{field: (replace(first, **changes), *rest)})


@pytest.mark.parametrize("field", ["rows", "curves"])
def test_a_slice_outside_the_grid_is_refused_when_the_file_is_built(sweep_file, field):
    """Only ``field`` keeps its flagged-slice entries, so the error can only come from them."""
    other = "curves" if field == "rows" else "rows"
    full = tuple(e for e in getattr(sweep_file, other) if e.slice is Slice.FULL)
    with pytest.raises(ValueError, match=f"^a {field[:-1]} outside the grid's slice values"):
        replace(sweep_file, grid=replace(GRID, slices=(Slice.FULL,)), **{other: full})


@pytest.mark.parametrize("field", ["rows", "curves"])
def test_a_file_on_disk_with_a_repeated_cell_is_refused_on_read(tmp_path, sweep_file, field):
    path = tmp_path / "sweep.json"
    write_sweep(sweep_file, path)
    document = json.loads(path.read_text("utf-8"))
    document[field].append(document[field][0] | OTHER_NUMBERS[field])
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match=f"^two {field[:-1]}s for one cell"):
        read_sweep(path)


def test_a_speed_of_none_survives_the_round_trip(tmp_path, sweep_file):
    """speed is None without true positives (decision-43): JSON null, read back as None."""
    first = replace(sweep_file.rows[0], tp=0, fn=2, speed=None, f_latency=0.0)
    nothing_caught = replace(sweep_file, rows=(first, *sweep_file.rows[1:]))
    path = tmp_path / "sweep.json"
    write_sweep(nothing_caught, path)
    assert read_sweep(path) == nothing_caught
    assert read_sweep(path).rows[0].speed is None


@pytest.mark.parametrize("threshold", [math.inf, -math.inf])
def test_an_infinite_threshold_survives_the_round_trip(tmp_path, sweep_file, threshold):
    """threshold_at_fpr can return -inf (and nextafter of the largest float is +inf)."""
    first = replace(sweep_file.rows[0], threshold=threshold)
    infinite = replace(sweep_file, rows=(first, *sweep_file.rows[1:]))
    path = tmp_path / "sweep.json"
    write_sweep(infinite, path)
    assert read_sweep(path) == infinite


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"max_fprs": ()}, id="no-target"),
        pytest.param({"max_fprs": (0.05, 0.05)}, id="repeated-target"),
        pytest.param({"p_anchors": ()}, id="no-anchor"),
        pytest.param({"slices": (Slice.FULL, Slice.FULL)}, id="repeated-slice"),
        pytest.param({"max_messages": 0}, id="no-messages"),
    ],
)
def test_a_malformed_grid_is_refused(changes):
    with pytest.raises(ValueError):
        replace(GRID, **changes)


@pytest.mark.parametrize("tolerance", [-0.1, math.nan, math.inf])
def test_a_negative_or_nan_tolerance_is_refused(tolerance):
    with pytest.raises(ValueError, match="near_tolerance"):
        sweep(
            CONFIG,
            validation_set(),
            held_out_records(),
            GRID,
            near_tolerance=tolerance,
            near=HIGHEST_SCORE,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


def test_every_row_records_its_tolerance(result):
    rows, _ = result
    assert {r.near_tolerance for r in rows} == {NEAR}


# --- Every configuration into one file ----------------------------------------------------------

OTHER = Configuration(detector="sentinel", score="clipped", aggregator="top3_mean")


def sweep_input(configuration=CONFIG, *, near=HIGHEST_SCORE, evaluation=FULL_SPLIT, sampling=None):
    return SweepInput(
        configuration=configuration,
        validation=validation_set(),
        test=held_out_records(),
        near_tolerance=NEAR,
        near=near,
    )


def reported_in_grid(meta=META):
    return replace(meta, reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.1),))


def test_sweep_all_joins_each_configurations_rows_and_curves_in_input_order():
    rule = NearRule(name="other_rule", build=near_highest_score)
    file = sweep_all(
        [sweep_input(), sweep_input(OTHER, near=rule, evaluation=FULL_SPLIT, sampling=None)],
        meta=reported_in_grid(),
        grid=GRID,
        evaluation=FULL_SPLIT,
        sampling=None,
    )
    rows_1, curves_1 = sweep(
        CONFIG,
        validation_set(),
        held_out_records(),
        GRID,
        near_tolerance=NEAR,
        near=HIGHEST_SCORE,
        evaluation=FULL_SPLIT,
        sampling=None,
    )
    rows_2, curves_2 = sweep(
        OTHER,
        validation_set(),
        held_out_records(),
        GRID,
        near_tolerance=NEAR,
        near=rule,
        evaluation=FULL_SPLIT,
        sampling=None,
    )
    counted = {"n_validation_records": len(validation_set()), "n_test_records": 5}
    assert file == SweepFile(
        schema=SWEEP_SCHEMA,
        grid=GRID,
        evaluation=FULL_SPLIT,
        sampling=None,
        meta=replace(reported_in_grid(), settings=META.settings | counted),
        rows=(*rows_1, *rows_2),
        curves=(*curves_1, *curves_2),
    )


def test_sweep_all_takes_one_configuration_at_a_time():
    """A generator's next input is pulled only after the previous one is swept, so a caller's
    lazy inputs hold one configuration's records at a time."""
    events = []

    def inputs():
        for configuration in (CONFIG, OTHER):
            events.append(("pulled", configuration))
            yield sweep_input(configuration)

    sweep_all(
        inputs(),
        meta=reported_in_grid(),
        grid=GRID,
        evaluation=FULL_SPLIT,
        sampling=None,
        on_swept=lambda configuration, _n: events.append(("swept", configuration)),
    )
    assert events == [("pulled", CONFIG), ("swept", CONFIG), ("pulled", OTHER), ("swept", OTHER)]


def test_configurations_swept_on_different_records_are_refused():
    """Their rows would not be comparable, and the file records one count of each."""
    fewer = replace(sweep_input(OTHER), validation=validation_set()[:-1])
    with pytest.raises(ValueError, match="different numbers"):
        sweep_all(
            [sweep_input(), fewer],
            meta=reported_in_grid(),
            grid=GRID,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


def test_record_counts_given_in_the_meta_are_refused():
    """sweep_all counts them from the records it sweeps, so a caller cannot record others."""
    meta = replace(reported_in_grid(), settings=META.settings | {"n_test_records": 99})
    with pytest.raises(ValueError, match="n_test_records"):
        sweep_all([sweep_input()], meta=meta, grid=GRID, evaluation=FULL_SPLIT, sampling=None)


def test_a_reported_rate_outside_the_grid_is_refused_before_anything_is_swept():
    def inputs():
        raise AssertionError("swept before the meta was checked")
        yield

    meta = replace(META, reported=(ReportedPoint(configuration=CONFIG, max_fpr=0.05),))
    with pytest.raises(ValueError, match="not in the grid"):
        sweep_all(inputs(), meta=meta, grid=GRID, evaluation=FULL_SPLIT, sampling=None)


def test_sweep_all_reports_each_configuration_as_it_finishes():
    done = []
    sweep_all(
        [sweep_input(), sweep_input(OTHER)],
        meta=reported_in_grid(),
        grid=GRID,
        evaluation=FULL_SPLIT,
        sampling=None,
        on_swept=lambda configuration, n_rows: done.append((configuration, n_rows)),
    )
    n = len(GRID.max_fprs) * len(GRID.p_anchors) * len(GRID.slices)
    assert done == [(CONFIG, n), (OTHER, n)]


def test_a_configuration_swept_twice_is_refused():
    """Its rows would sit twice in the file, and a reader filtering on it would count both."""
    with pytest.raises(ValueError, match="twice"):
        sweep_all(
            [sweep_input(), sweep_input()],
            meta=reported_in_grid(),
            grid=GRID,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


@pytest.mark.parametrize(
    "point",
    [
        pytest.param(ReportedPoint(configuration=OTHER, max_fpr=0.1), id="configuration-not-swept"),
        pytest.param(ReportedPoint(configuration=CONFIG, max_fpr=0.05), id="rate-not-in-grid"),
    ],
)
def test_a_reported_point_must_be_a_row_of_the_file(point):
    """The report quotes these rows: one the file does not hold is a typo the reader would find
    only when the notebook comes up empty."""
    with pytest.raises(ValueError, match="reported"):
        sweep_all(
            [sweep_input()],
            meta=replace(META, reported=(point,)),
            grid=GRID,
            evaluation=FULL_SPLIT,
            sampling=None,
        )


def test_a_private_path_is_refused(tmp_path, sweep_file):
    with pytest.raises(ValueError, match="private"):
        write_sweep(sweep_file, tmp_path / "results" / "private" / "sweep.json")


def test_meta_round_trips_with_its_counts_types(tmp_path, sweep_file):
    path = tmp_path / "sweep.json"
    write_sweep(sweep_file, path)
    back = read_sweep(path).meta
    assert back == META
    assert type(back.carve_out) is CarveOutCounts and type(back.leakage) is LeakageCounts


def test_a_detector_without_an_index_has_no_leakage_counts(tmp_path, sweep_file):
    without = replace(sweep_file, meta=replace(META, leakage=None))
    path = tmp_path / "sweep.json"
    write_sweep(without, path)
    assert read_sweep(path).meta.leakage is None


@pytest.mark.parametrize("key", sorted(ID_LIKE_KEYS))
@pytest.mark.parametrize("field", ["pins", "settings"])
def test_id_like_keys_are_refused_in_pins_and_settings(key, field):
    with pytest.raises(ValueError, match=key):
        replace(META, **{field: {key: "x"}})


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"dataset": ["c1", "c2"]}, id="ids-as-dataset"),
        pytest.param({"leakage": replace(LEAKAGE, n_equal=["c1", "c2"])}, id="ids-in-counts"),
        pytest.param(
            {"reported": (ReportedPoint(configuration=CONFIG, max_fpr=["c9"]),)},
            id="ids-as-a-rate",
        ),
        pytest.param({"settings": {"ids_csv": "c1,c2,c3"}}, id="joined-ids"),
        pytest.param({"dataset": "some chat text"}, id="text-with-spaces"),
        pytest.param({"settings": {1: 5}}, id="non-str-key"),
        pytest.param({"carve_out": {"n_validation": [4, 2]}}, id="untyped-counts"),
    ],
)
def test_meta_refuses_anything_but_counts_and_short_tokens(changes):
    """Python does not enforce annotations, so every leaf is checked (decision-81)."""
    with pytest.raises(ValueError):
        replace(META, **changes)


def test_meta_changed_after_it_was_checked_is_refused_at_write(tmp_path, sweep_file):
    meta = replace(META, settings={"top_k": 5})
    meta.settings["dropped"] = ["c1", "c2"]  # the dict is still mutable after construction
    with pytest.raises(ValueError, match="dropped"):
        write_sweep(replace(sweep_file, meta=meta), tmp_path / "sweep.json")
    assert not (tmp_path / "sweep.json").exists()


@pytest.mark.parametrize(
    "settings",
    [
        pytest.param({"top_k": 5, "ratio": 10.0}, id="int-and-float"),
        pytest.param({"normalize": True}, id="bool"),
        pytest.param({}, id="empty"),
    ],
)
def test_meta_values_keep_their_types_through_the_round_trip(tmp_path, sweep_file, settings):
    meta = replace(META, settings=settings, reported=())
    path = tmp_path / "sweep.json"
    write_sweep(replace(sweep_file, meta=meta), path)
    back = read_sweep(path).meta
    assert back == meta
    assert [type(v) for v in back.settings.values()] == [type(v) for v in settings.values()]


def test_a_meta_with_unknown_keys_is_refused_on_read(tmp_path, sweep_file):
    path = tmp_path / "sweep.json"
    write_sweep(sweep_file, path)
    document = json.loads(path.read_text())
    document["meta"]["extra"] = 1
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="extra"):
        read_sweep(path)


def test_a_list_cannot_ride_along_in_settings():
    """One scalar per key: a list of ids under an innocent name is refused too."""
    with pytest.raises(ValueError, match="dropped"):
        replace(META, settings={"dropped": ["c1", "c2"]})


def test_nan_is_refused(tmp_path, sweep_file):
    bad = replace(sweep_file, meta=replace(META, settings={"x": math.nan}))
    with pytest.raises(ValueError):
        write_sweep(bad, tmp_path / "sweep.json")
    assert not (tmp_path / "sweep.json").exists()  # json.dump writes in chunks


@pytest.mark.parametrize("name", ["two words", ""])
def test_a_row_whose_near_rule_is_not_one_token_is_not_written(tmp_path, sweep_file, name):
    """A row built or edited without a NearRule is checked too, before anything is written."""
    rows = (replace(sweep_file.rows[0], near_rule=name), *sweep_file.rows[1:])
    with pytest.raises(ValueError, match="near_rule"):
        write_sweep(replace(sweep_file, rows=rows), tmp_path / "sweep.json")
    assert not (tmp_path / "sweep.json").exists()


@pytest.mark.parametrize("schema", [999, 1])
def test_an_unknown_schema_is_refused(tmp_path, schema):
    """Schema 1 rows had no near_rule (decision-97), so a file of that schema is refused too."""
    path = tmp_path / "sweep.json"
    path.write_text(json.dumps({"schema": schema}), encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        read_sweep(path)
