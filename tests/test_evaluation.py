"""The glue from scored conversations to the committed sweep (TASK-11 AC #3, #5, #6; decision-75).

Every record is built by hand, so each count below can be checked on paper. The metric values
themselves come from ``grooming_eval.metrics``, tested on their own; what is tested here is which
conversations, thresholds and flags reach them.
"""

import math
from dataclasses import asdict, replace

import pytest

from grooming_eval.data import Split
from grooming_eval.evaluation import (
    ID_LIKE_KEYS,
    SLICES,
    SWEEP_SCHEMA,
    Configuration,
    Grid,
    Slice,
    SweepFile,
    flag_positions,
    in_flagged_slice,
    read_sweep,
    selection_negatives,
    sweep,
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


GRID = Grid(
    max_fprs=(0.1, 0.2),
    p_anchors=(15, 90),
    max_messages=LONG,
    slices=(Slice.FULL, Slice.FLAGGED),
    near_tolerance=0.06,
)


@pytest.fixture(scope="module")
def result():
    return sweep(CONFIG, validation_set(), held_out_records(), GRID)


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
        sweep(CONFIG, validation_set(), validation_set(), GRID)


def test_a_slice_without_positives_stops_the_sweep():
    """decision-79: a slice with an empty class most likely means the wrong records were passed."""
    short_positives_only = [r for r in held_out_records() if r.label and len(r.scores) < LONG]
    with pytest.raises(ValueError, match="positive"):
        sweep(CONFIG, validation_set(), [*short_positives_only, rec("n", [0.1] * LONG)], GRID)


def test_the_validation_side_must_be_validation():
    with pytest.raises(ValueError, match="test"):
        sweep(CONFIG, held_out_records(), held_out_records(), GRID)


# --- The committed file ------------------------------------------------------------------------


@pytest.fixture
def sweep_file(result):
    rows, curves = result
    return SweepFile(
        schema=SWEEP_SCHEMA,
        grid=GRID,
        meta={"dataset": "pan2012", "carve_out": {"n_validation": [4, 2]}, "reported": [0.05]},
        rows=tuple(rows),
        curves=tuple(curves),
    )


def test_the_sweep_file_round_trips(tmp_path, sweep_file):
    path = tmp_path / "results" / "sweep.json"
    path.parent.mkdir()
    write_sweep(sweep_file, path)
    back = read_sweep(path)
    assert back == sweep_file
    # Slice is a StrEnum, so "full" == Slice.FULL: equality alone would let plain strings through.
    assert all(type(s) is Slice for s in back.grid.slices)
    assert all(type(r.slice) is Slice for r in [*back.rows, *back.curves])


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
        pytest.param({"near_tolerance": -0.1}, id="negative-tolerance"),
        pytest.param({"near_tolerance": math.nan}, id="nan-tolerance"),
    ],
)
def test_a_malformed_grid_is_refused(changes):
    with pytest.raises(ValueError):
        replace(GRID, **changes)


def test_a_private_path_is_refused(tmp_path, sweep_file):
    with pytest.raises(ValueError, match="private"):
        write_sweep(sweep_file, tmp_path / "results" / "private" / "sweep.json")


@pytest.mark.parametrize("key", sorted(ID_LIKE_KEYS))
def test_id_like_keys_in_meta_are_refused_at_any_depth(tmp_path, sweep_file, key):
    nested = replace(sweep_file, meta={"leakage": {"counts": [{key: "x"}]}})
    with pytest.raises(ValueError, match=key):
        write_sweep(nested, tmp_path / "sweep.json")
    assert not (tmp_path / "sweep.json").exists()


def test_nan_is_refused(tmp_path, sweep_file):
    bad = replace(sweep_file, meta={"x": math.nan})
    with pytest.raises(ValueError):
        write_sweep(bad, tmp_path / "sweep.json")
    assert not (tmp_path / "sweep.json").exists()  # json.dump writes in chunks


def test_an_unknown_schema_is_refused(tmp_path):
    path = tmp_path / "sweep.json"
    path.write_text('{"schema": 999}', encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        read_sweep(path)
