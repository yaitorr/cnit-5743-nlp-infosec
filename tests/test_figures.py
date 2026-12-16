"""The report's figures: drawn from committed results, sized for slides, written repeatably.

Needs Altair and vl-convert, from the ``notebooks`` group: skipped without them.
"""

import itertools
from collections import namedtuple
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

alt = pytest.importorskip("altair")
pytest.importorskip("vl_convert")

from grooming_eval import figures  # noqa: E402
from grooming_eval.d1_results import QUESTION_SHARE_FILE, read_question_share  # noqa: E402
from grooming_eval.d1_results import SWEEP_FILE as D1_SWEEP  # noqa: E402
from grooming_eval.data import Split  # noqa: E402
from grooming_eval.evaluation import NotPaired, ReportedPoint, Slice, read_sweep  # noqa: E402
from grooming_eval.figures import (  # noqa: E402
    CONDA_MATCHES,
    DASHES,
    FIGURES,
    GROUP_SHAPES,
    MUTED,
    PAN_THREE_PLUS,
    QUESTION_GROUPS,
    QUESTION_NAMES,
    REFERENCE,
    SERIES,
    SLANG_NAMES,
    THREE_PLUS_AUTHORS,
    TWO_AUTHORS,
    VALIDATION_NAME,
    VARIANT_DASH,
    Figure,
    Source,
    caught_against_random,
    comparison_how_early,
    comparison_how_early_panels,
    comparison_review_cost,
    conda_beside_pan2012,
    conda_false_flags_by_slang,
    false_alarms_by_author,
    false_alarms_by_author_count,
    how_early,
    how_early_panels,
    paired_differences,
    question_yes_share,
    recall_by_overlap,
    review_cost,
)
from grooming_eval.pairing import SOURCES  # noqa: E402
from grooming_eval.private_io import is_private  # noqa: E402
from grooming_eval.questions import load as load_questions  # noqa: E402
from grooming_eval.report import Rate  # noqa: E402
from grooming_eval.sentinel_breakdown import (  # noqa: E402
    BREAKDOWN_FILE,
    AuthorCount,
    BreakdownFile,
    Cell,
    Dimension,
    GapByMix,
    LengthBand,
    RecallWithoutOverlap,
    read_breakdown,  # noqa: E402
)
from grooming_eval.sentinel_conda import FILE as CONDA_FILE  # noqa: E402
from grooming_eval.sentinel_conda import Grouping, Scope, read_false_flags  # noqa: E402
from grooming_eval.sentinel_run import (  # noqa: E402
    CLIPPED_TOP3_MEAN,
    SUBSET_SWEEP_FILE,
    SWEEP_FILE,
)
from grooming_eval.uncertainty import (  # noqa: E402
    SENTINEL_FLOOR,
    UNCERTAINTY_FILE,
    Estimand,
    Outcome,
    read_uncertainty,
)
from scripts import load_script  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SWEEP = REPO / "results" / SWEEP_FILE


@pytest.fixture(scope="module")
def sweep():
    return read_sweep(SWEEP)


def views(chart):
    """The chart's views with a width: the panels of a stacked chart, or the chart itself."""
    return chart.vconcat if hasattr(chart, "vconcat") and chart.vconcat else [chart]


@pytest.mark.parametrize("name", sorted(FIGURES))
def test_every_figure_reads_only_committed_results_not_private_ones(name):
    for source in FIGURES[name].sources:
        path = (REPO / source.path).resolve()  # no "..", no symlink out of results/
        assert path.is_relative_to((REPO / "results").resolve())
        assert not is_private(path, root=REPO)
        assert path.is_file()


@pytest.mark.parametrize("name", sorted(FIGURES))
def test_every_figure_draws_at_the_width_asked_with_the_recessive_theme(name):
    chart = FIGURES[name].chart(REPO, width=500)  # not the default: a width ignored would fail
    assert [view.width for view in views(chart)] == [500] * len(views(chart))
    spec = chart.to_dict()  # a valid Vega-Lite spec, or Altair raises
    assert spec["config"]["view"]["stroke"] is None
    assert spec["config"]["background"] == "white"


def test_the_page_draws_each_chart_at_its_container_width(sweep, pair):
    for chart in (
        *how_early_panels(sweep),
        review_cost(sweep),
        *comparison_how_early_panels(*pair),
        comparison_review_cost(*pair),
    ):
        assert chart.width == "container"


def test_how_early_draws_caught_on_top_and_flagged_below_in_series_order(sweep):
    top, bottom = how_early(sweep).vconcat
    lines = top.layer[1]
    colour = lines.encoding.color.to_dict()
    assert colour["scale"]["domain"] == [
        "Skewness, 5% target",
        "Skewness, 1% target",
        "Top-3 mean, 5% target",
    ]
    # Every line is Sentinel's: one colour, and a pattern per line (the colour names detectors).
    assert colour["scale"]["range"] == [SERIES[0]] * 3
    dash = lines.encoding.strokeDash.to_dict()["scale"]
    assert dash == {"domain": colour["scale"]["domain"], "range": [*DASHES, VARIANT_DASH]}
    assert dash["range"] == [[1, 0], [6, 4], [2, 3]]  # solid, dashed, dotted
    assert len({tuple(d) for d in dash["range"]}) == 3  # with one colour, patterns tell lines apart
    assert colour["legend"]["symbolSize"] > 100  # Vega's default swatch shows one dash only
    # One legend, above the top panel.
    assert bottom.layer[1].encoding.color.to_dict()["legend"] is None
    assert bottom.layer[1].encoding.strokeDash.to_dict()["legend"] is None

    first = sweep.meta.reported[0]
    assert first.max_fpr == 0.05  # the series above starts at the highest reported target
    curve = sweep.curve(first.configuration, max_fpr=0.05, slice_=Slice.FULL)
    drawn = [r for r in lines.data.values if r["series"] == "Skewness, 5% target"]
    assert [r["message"] for r in drawn] == list(curve.messages_seen)
    assert [r["caught"] for r in drawn] == [
        100 * k / curve.n_positives for k in curve.positives_flagged
    ]
    assert [r["flagged"] for r in drawn] == [
        100 * k / curve.n_negatives for k in curve.negatives_flagged
    ]
    assert lines.encoding.y.shorthand == "caught:Q"
    assert bottom.layer[1].encoding.y.shorthand == "flagged:Q"


def test_how_early_marks_the_skewness_floor_and_the_early_anchor(sweep):
    for panel in how_early(sweep).vconcat:
        assert panel.layer[0].data.values == [{"message": 10}, {"message": 15}]
        assert panel.layer[1].encoding.y.to_dict()["axis"]["minExtent"] == 30  # panels align


def test_how_early_refuses_more_targets_than_line_patterns(sweep):
    """A third reported target would need a third pattern; patterns never cycle, as colours
    never do."""
    extra = ReportedPoint(configuration=CLIPPED_TOP3_MEAN, max_fpr=0.025)
    crowded = replace(sweep, meta=replace(sweep.meta, reported=(*sweep.meta.reported, extra)))
    for draw in (how_early, how_early_panels):
        with pytest.raises(ValueError, match="3 reported targets but 2 line patterns"):
            draw(crowded)


def test_review_cost_plots_one_dot_per_threshold_at_rare_grooming_cost_against_catches(sweep):
    chart = review_cost(sweep)
    (curve,) = [layer for layer in chart.layer if layer.to_dict()["mark"]["type"] == "line"]
    rows = [
        sweep.row(sweep.meta.reported[0].configuration, max_fpr=f, p_anchor=15, slice_=Slice.FULL)
        for f in (0.01, 0.025, 0.05)  # in the committed sweep 5% and 10% share a threshold
    ]
    points = curve.data.values
    assert [p["target"] for p in points] == ["1% target", "2.5% target", "5% = 10% target"]
    assert [p["cost"] for p in points] == pytest.approx([1000 * r.fp / (r.fp + r.tn) for r in rows])
    assert [p["caught"] for p in points] == pytest.approx(
        [100 * r.tp / (r.tp + r.fn) for r in rows]
    )
    assert [p["label"] for p in points] == [
        f"{name} target\n{round(100 * r.tp / (r.tp + r.fn))}% caught"
        for name, r in zip(("1%", "2.5%", "5% = 10%"), rows, strict=True)
    ]
    assert (curve.encoding.x.shorthand, curve.encoding.y.shorthand) == ("cost:Q", "caught:Q")


def test_review_cost_labels_each_dot_with_its_target_and_catch_rate_away_from_the_line(sweep):
    chart = review_cost(sweep)
    texts = [layer for layer in chart.layer if "transform" in layer.to_dict()]
    assert [p["place"] for p in texts[0].data.values] == ["below", "below", "last"]
    by_place = {}
    for layer in texts:
        spec = layer.to_dict()
        by_place[spec["transform"][0]["filter"]] = spec["mark"]
        assert spec["encoding"]["text"]["field"] == "label"
        assert (spec["encoding"]["x"]["field"], spec["encoding"]["y"]["field"]) == (
            "cost",
            "caught",
        )
    assert by_place["(datum.place === 'below')"]["baseline"] == "top"  # under the line
    assert by_place["(datum.place === 'last')"]["baseline"] == "bottom"  # above the last dot


def test_review_cost_draws_the_budget_band_and_working_value_from_decision_57(sweep):
    chart = review_cost(sweep)
    band, budget, budget_label = chart.layer[:3]
    assert (band.data.values[0]["low"], band.data.values[0]["high"]) == (10, 50)
    assert budget.data.values[0]["cost"] == 25
    assert budget_label.to_dict()["encoding"]["text"]["field"] == "name"


# --- TASK-42's comparison charts, drawn from the two committed comparison sweeps ---------------


@pytest.fixture(scope="module")
def pair():
    """Sentinel's and d1's comparison sweeps, in the order ``FIGURES`` names them."""
    return read_sweep(REPO / "results" / SUBSET_SWEEP_FILE), read_sweep(D1_SWEEP)


def reporting(sweep, *targets):
    """``sweep`` reporting its configuration at ``targets`` instead."""
    configuration = sweep.meta.reported[0].configuration
    points = tuple(ReportedPoint(configuration=configuration, max_fpr=f) for f in targets)
    return replace(sweep, meta=replace(sweep.meta, reported=points))


def coloured_layers(chart):
    return [layer.to_dict() for layer in chart.layer if "color" in layer.to_dict()["encoding"]]


@pytest.mark.parametrize(
    "draw", [comparison_how_early, comparison_review_cost], ids=["how-early", "review-cost"]
)
def test_a_comparison_chart_refuses_files_that_are_not_one_comparison(draw, pair, sweep):
    """Report figures are built outside the page, so they check the pairing themselves."""
    _, d1 = pair
    with pytest.raises(NotPaired, match="the first file is not the comparison"):
        draw(sweep, d1)


def test_comparison_how_early_colours_by_detector_and_dashes_by_target(pair):
    top, bottom = comparison_how_early(*pair).vconcat
    lines, _ = layer_of(top, "line")
    names = ["Sentinel, 5% target", "Sentinel, 1% target", "d1, 5% target", "d1, 1% target"]
    encoding = lines["encoding"]
    assert encoding["color"]["scale"] == {
        "domain": names,
        "range": [SERIES[0], SERIES[0], SERIES[1], SERIES[1]],
    }
    assert encoding["strokeDash"]["scale"] == {"domain": names, "range": [[1, 0], [6, 4]] * 2}
    assert encoding["color"]["legend"]["symbolSize"] > 100  # a key long enough to show a dash
    assert encoding["color"]["legend"]["columns"] == 2  # a detector per row, a target per column
    below, _ = layer_of(bottom, "line")
    assert below["encoding"]["color"]["legend"] is None
    assert below["encoding"]["strokeDash"]["legend"] is None
    # To message 50, the cap both detectors were read to, ending on a tick there.
    assert encoding["x"]["scale"]["domain"] == [1, 50]
    assert encoding["x"]["axis"]["values"] == [1, 10, 15, 30, 50]
    page, _ = layer_of(comparison_how_early_panels(*pair)[0], "line")
    assert page["encoding"]["color"]["legend"]["columns"] == 1  # fits a phone


@pytest.mark.parametrize(
    ("series", "detector", "max_fpr"),
    [
        ("Sentinel, 5% target", 0, 0.05),
        ("Sentinel, 1% target", 0, 0.01),
        ("d1, 5% target", 1, 0.05),
        ("d1, 1% target", 1, 0.01),
    ],
)
def test_comparison_how_early_draws_each_detectors_own_curve(pair, series, detector, max_fpr):
    sweep = pair[detector]
    point = next(p for p in sweep.meta.reported if p.max_fpr == max_fpr)
    curve = sweep.curve(point.configuration, max_fpr=max_fpr, slice_=Slice.FULL)
    _, rows = layer_of(comparison_how_early(*pair).vconcat[0], "line")
    drawn = [r for r in rows if r["series"] == series]
    assert [(r["message"], r["caught"], r["flagged"]) for r in drawn] == [
        (m, 100 * k / curve.n_positives, 100 * n / curve.n_negatives)
        for m, k, n in zip(
            curve.messages_seen, curve.positives_flagged, curve.negatives_flagged, strict=True
        )
    ]


def test_comparison_how_early_refuses_more_targets_than_line_patterns(pair):
    """A third target's line would have no pattern of its own; the palette never cycles."""
    three = [reporting(sweep, 0.05, 0.025, 0.01) for sweep in pair]
    for draw in (comparison_how_early, comparison_how_early_panels):
        with pytest.raises(ValueError, match="3 reported targets but 2 line patterns"):
            draw(*three)


def review_points(sweep):
    """``(cost, catches, caught)`` at each distinct threshold of the reported configuration, in
    the order the chart joins them."""
    configuration = sweep.meta.reported[0].configuration
    rows = [
        sweep.row(configuration, max_fpr=f, p_anchor=15, slice_=Slice.FULL)
        for f in sweep.grid.max_fprs
    ]
    distinct = list({r.threshold: r for r in rows}.values())  # targets sharing one share a dot
    return [(1000 * r.fp / (r.fp + r.tn), r.tp, 100 * r.tp / (r.tp + r.fn)) for r in distinct]


def test_comparison_review_cost_plots_each_detectors_thresholds_in_its_own_slot(pair):
    sentinel, d1 = pair
    chart = comparison_review_cost(*pair)
    _, points = layer_of(chart, "line")
    for name, sweep in (("Sentinel", sentinel), ("d1", d1)):
        drawn = [(p["cost"], p["catches"], p["caught"]) for p in points if p["detector"] == name]
        expected = review_points(sweep)
        assert len(drawn) == len(expected)
        for got, want in zip(drawn, expected, strict=True):  # each dot's cost with its catches
            assert got == pytest.approx(want)
    # Every mark that carries a colour, line and dots alike, takes it from the detector's slot.
    for layer in coloured_layers(chart):
        assert layer["encoding"]["color"]["scale"] == {
            "domain": ["Sentinel", "d1"],
            "range": list(SERIES[:2]),
        }
    x = layer_of(chart, "line")[0]["encoding"]["x"]["scale"]["domain"]
    assert x[1] >= max(p["cost"] for p in points)  # no point beyond the axis


def test_comparison_review_cost_labels_only_the_reported_targets(pair):
    """Labels follow the files' reported targets, not today's 5% and 1%."""
    points = layer_of(comparison_review_cost(*pair), "line")[1]
    assert {(p["detector"], p["label"]) for p in points if p["label"]} == {
        ("Sentinel", "1% target"),
        ("Sentinel", "5% = 10% target"),
        ("d1", "1% target†"),
        ("d1", "5% target"),
    }
    other = [reporting(sweep, 0.025) for sweep in pair]
    points = layer_of(comparison_review_cost(*other), "line")[1]
    assert {(p["detector"], p["label"]) for p in points if p["label"]} == {
        ("Sentinel", "2.5% target"),
        ("d1", "2.5% target"),
    }


@pytest.mark.parametrize(("min_n", "thin"), [(6, False), (7, True)])
def test_a_review_cost_point_is_thin_below_min_n_catches_as_the_page_greys_it(
    pair, monkeypatch, min_n, thin
):
    """d1 at 1% rests on 6 catches: thin under a floor of 7, not under one of 6."""
    monkeypatch.setattr(figures, "MIN_N", min_n)
    points = layer_of(comparison_review_cost(*pair), "line")[1]
    (d1_one,) = [p for p in points if (p["detector"], p["target"]) == ("d1", "1% target")]
    assert d1_one["catches"] == 6
    assert d1_one["thin"] is thin
    assert d1_one["label"] == "1% target" + ("†" if thin else "")


def test_comparison_review_cost_draws_thin_points_hollow_and_the_rest_filled(pair):
    chart = comparison_review_cost(*pair)
    hollow, _ = layer_of(chart, "point")
    solid, _ = layer_of(chart, "circle")
    assert hollow["mark"]["filled"] is False
    assert [t["filter"] for t in hollow["transform"]] == [alt.datum.thin.to_dict()]
    assert [t["filter"] for t in solid["transform"]] == [(~alt.datum.thin).to_dict()]


def test_comparison_review_cost_has_a_label_placement_for_every_detector_it_draws(pair):
    """An unplaced detector's labels would silently vanish; the chart refuses instead."""
    monkeypatch_free = dict(figures.REVIEW_LABELS)
    del monkeypatch_free["d1"]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(figures, "REVIEW_LABELS", monkeypatch_free)
        with pytest.raises(KeyError, match="no label placement for d1"):
            comparison_review_cost(*pair)


# --- TASK-38's breakdown charts, drawn from a hand-built breakdown with known counts -----------

HEADLINE, OTHER = "clipped-skewness@0.05", "clipped-skewness@0.01"


def rate(k, n):
    return Rate(k=k, n=n)


def by_author(point, slice_, shares, flagged, n, *, split=Split.TEST, label=False):
    return Cell(
        point=point,
        split=split,
        slice=slice_,
        label=label,
        group={Dimension.SHARES_INDEX_AUTHOR: shares},
        n=n,
        flagged=flagged,
    )


def a_breakdown(*, long_band=(90, 60), cells=()):
    """The headline point on both slices, and decoys a chart must not read: another point,
    another slice, grooming cells and validation cells with the same group. ``long_band`` is
    the 50+ band's (without, with) caught out of 100; by default without is the higher."""
    without_long, with_long = long_band

    def recall(point, slice_, k):
        return RecallWithoutOverlap(
            point=point,
            slice=slice_,
            caught_without=rate(1, 2),
            by_band={
                LengthBand.MEDIUM: (rate(k, 100), rate(50, 100)),
                LengthBand.LONG: (rate(without_long, 100), rate(with_long, 100)),
            },
            holds=False,
        )

    def gap(point, slice_, k):
        return GapByMix(
            point=point,
            slice=slice_,
            validation=rate(k, 200),
            test=rate(1, 1),
            test_at_validation_mix=0.0,
            explained=None,
            share_flaggable={},
        )

    return BreakdownFile(
        meta={},
        points={},
        cells=cells
        or (
            by_author(HEADLINE, Slice.FLAGGED, "no", 170, 1000),
            by_author(HEADLINE, Slice.FLAGGED, "yes", 50, 1000),
            by_author(HEADLINE, Slice.FLAGGED, "no", 999, 1000, label=True),
            by_author(HEADLINE, Slice.FLAGGED, "yes", 998, 1000, label=True),
            by_author(HEADLINE, Slice.FLAGGED, "no", 997, 1000, split=Split.VALIDATION),
            by_author(HEADLINE, Slice.FULL, "no", 1, 1000),
            by_author(HEADLINE, Slice.FULL, "yes", 2, 1000),
            by_author(OTHER, Slice.FLAGGED, "no", 3, 1000),
            by_author(OTHER, Slice.FLAGGED, "yes", 4, 1000),
        ),
        recall=(
            recall(HEADLINE, Slice.FULL, 20),
            recall(HEADLINE, Slice.FLAGGED, 1),
            recall(OTHER, Slice.FULL, 2),
        ),
        gaps=(
            gap(HEADLINE, Slice.FLAGGED, 36),
            gap(HEADLINE, Slice.FULL, 1),
            gap(OTHER, Slice.FLAGGED, 2),
        ),
    )


def layer_of(chart, mark, *, side=None):
    """The chart's one layer with this mark (and, for text, this side), with its rows: Altair
    moves data every layer shares up to the layer chart, so a layer may hold none of its own."""
    found = []
    for layer in chart.layer:
        spec = layer.to_dict()
        if spec["mark"]["type"] != mark:
            continue
        filters = [t["filter"] for t in spec.get("transform", [])]
        if side is not None and filters != [(alt.datum.side == side).to_dict()]:
            continue
        data = layer.data if layer.data is not alt.Undefined else chart.data
        found.append((spec, data.values))
    assert len(found) == 1, f"{len(found)} {mark} layers"
    return found[0]


def tooltip_fields(spec):
    return [t["field"] for t in spec["encoding"]["tooltip"]]


def test_recall_by_overlap_draws_one_row_per_band_with_both_rates_on_it():
    chart = recall_by_overlap(a_breakdown())
    _, points = layer_of(chart, "point")
    assert [(p["row"], p["group"], p["value"]) for p in points] == [
        ("10–49 messages", "A harmful-only line", 50.0),
        ("10–49 messages", "No harmful-only line", 20.0),
        ("50+ messages", "A harmful-only line", 60.0),
        ("50+ messages", "No harmful-only line", 90.0),
    ]
    connector, spans = layer_of(chart, "rule")
    assert [(s["row"], s["low"], s["high"]) for s in spans] == [
        ("10–49 messages", 20.0, 50.0),
        ("50+ messages", 60.0, 90.0),
    ]
    assert connector["mark"]["color"] == REFERENCE  # grey: the gap, not a series


def test_recall_by_overlap_reads_the_point_asked_for_on_all_test_chats():
    _, points = layer_of(recall_by_overlap(a_breakdown(), point=OTHER), "point")
    assert points[1]["value"] == 2.0  # OTHER's own count; the flagged slice's 1 is a decoy


def test_recall_by_overlap_labels_the_lower_rate_on_its_left_and_the_higher_on_its_right():
    chart = recall_by_overlap(a_breakdown())
    _, points = layer_of(chart, "point")
    # Whichever group is higher: with is higher in 10-49, without in 50+.
    assert [p["side"] for p in points] == ["right", "left", "left", "right"]
    assert [p["text"] for p in points] == ["50%", "20%", "60%", "90%"]
    left, _ = layer_of(chart, "text", side="left")
    right, _ = layer_of(chart, "text", side="right")
    assert (left["mark"]["align"], left["mark"]["dx"] < 0) == ("right", True)
    assert (right["mark"]["align"], right["mark"]["dx"] > 0) == ("left", True)
    for spec in (left, right):
        assert spec["encoding"]["x"]["field"] == "value"


def test_recall_by_overlap_keeps_a_tie_in_group_order():
    _, points = layer_of(recall_by_overlap(a_breakdown(long_band=(60, 60))), "point")
    assert [p["side"] for p in points[2:]] == ["left", "right"]  # with left, without right


def test_recall_by_overlap_carries_each_rates_interval_and_counts_in_its_tooltip():
    spec, (point, *_) = layer_of(recall_by_overlap(a_breakdown()), "point")
    assert tooltip_fields(spec) == ["row", "group", "value", "interval", "counts"]
    low, high = rate(50, 100).wilson()
    assert (point["low"], point["high"]) == pytest.approx((100 * low, 100 * high))
    assert (point["interval"], point["counts"]) == (rate(50, 100).interval(), "50 / 100")


def test_recall_by_overlap_draws_both_groups_in_sentinels_colour_named_by_shape():
    """Colour names the detector, so both groups are Sentinel's blue; the legend names them by
    marker shape, in the same blue."""
    spec, _ = layer_of(recall_by_overlap(a_breakdown()), "point")
    assert spec["mark"]["color"] == SERIES[0] and "color" not in spec["encoding"]
    shape = spec["encoding"]["shape"]
    assert shape["scale"] == {
        "domain": ["A harmful-only line", "No harmful-only line"],
        "range": list(GROUP_SHAPES),
    }
    assert len(set(shape["scale"]["range"])) == 2  # with one colour, shapes tell groups apart
    assert spec["mark"]["filled"] is True  # hollow, with its white stroke, the dot would vanish
    legend = shape["legend"]
    assert legend["orient"] == "top" and legend["direction"] == "vertical"  # fits a phone
    assert legend["symbolFillColor"] == legend["symbolStrokeColor"] == SERIES[0]


def test_false_alarms_by_author_draws_validation_then_harmless_test_chats_by_author():
    chart = false_alarms_by_author(a_breakdown())
    dot, points = layer_of(chart, "circle")
    # Not the grooming (label True) or validation cells of the same group: those are decoys.
    assert [(p["row"], p["value"]) for p in points] == [
        ("Validation", 18.0),
        ("Test, new author", 17.0),
        ("Test, known author", 5.0),
    ]
    assert [p["text"] for p in points] == ["18.0%", "17.0%", "5.0%"]
    assert dot["encoding"]["y"]["sort"] == [p["row"] for p in points]


def test_false_alarms_by_author_reads_the_point_and_slice_asked_for():
    _, points = layer_of(false_alarms_by_author(a_breakdown(), point=OTHER), "circle")
    assert [p["value"] for p in points] == [1.0, 0.3, 0.4]
    _, points = layer_of(false_alarms_by_author(a_breakdown(), slice_=Slice.FULL), "circle")
    assert [p["value"] for p in points] == [0.5, 0.1, 0.2]


def test_false_alarms_by_author_is_one_series_so_it_has_one_hue_and_no_legend():
    chart = false_alarms_by_author(a_breakdown())
    for mark in ("rule", "circle"):
        spec, _ = layer_of(chart, mark)
        assert spec["mark"]["color"] == SERIES[0]
        assert "color" not in spec["encoding"]


def test_false_alarms_by_author_puts_each_value_past_its_interval_inside_the_plot():
    chart = false_alarms_by_author(a_breakdown())
    value, points = layer_of(chart, "text")
    assert value["encoding"]["x"]["field"] == "high"
    dot, _ = layer_of(chart, "circle")
    domain = dot["encoding"]["x"]["scale"]["domain"]
    assert domain[0] == 0 and domain[1] >= 1.2 * max(p["high"] for p in points)


def test_false_alarms_by_author_carries_interval_and_counts_on_both_marks():
    chart = false_alarms_by_author(a_breakdown())
    for mark in ("rule", "circle"):
        spec, _ = layer_of(chart, mark)
        assert tooltip_fields(spec) == ["row", "value", "interval", "counts"]


@pytest.mark.parametrize("draw", [recall_by_overlap, false_alarms_by_author])
def test_each_breakdown_chart_fills_the_page_width_unless_told_otherwise(draw):
    assert draw(a_breakdown()).width == "container"
    chart = draw(a_breakdown(), width=420)
    assert chart.width == 420
    chart.to_dict()  # a valid Vega-Lite spec, or Altair raises


@pytest.mark.parametrize("draw", [recall_by_overlap, false_alarms_by_author])
def test_each_breakdown_chart_refuses_a_point_the_breakdown_does_not_hold(draw):
    with pytest.raises(LookupError, match="unclipped-skewness@0.05"):
        draw(a_breakdown(), point="unclipped-skewness@0.05")


def test_false_alarms_by_author_refuses_a_missing_author_group():
    cells = (by_author(HEADLINE, Slice.FLAGGED, "no", 170, 1000),)
    with pytest.raises(LookupError, match="shares_index_author"):
        false_alarms_by_author(a_breakdown(cells=cells))


def test_a_group_with_no_conversations_is_refused_not_plotted_as_nothing():
    cells = (
        by_author(HEADLINE, Slice.FLAGGED, "no", 170, 1000),
        by_author(HEADLINE, Slice.FLAGGED, "yes", 0, 0),
    )
    with pytest.raises(ValueError, match="no conversations behind 'Test, known author'"):
        false_alarms_by_author(a_breakdown(cells=cells))


@pytest.fixture(scope="module")
def committed_breakdown():
    return read_breakdown(Path("results") / BREAKDOWN_FILE)


@pytest.fixture(scope="module")
def conda():
    return read_false_flags(Path("results") / CONDA_FILE)


def test_conda_beside_pan2012_pairs_each_flaggable_length_with_pan2012s_group_chats(
    committed_breakdown, conda
):
    """The dumbbell compares like with like: PAN-2012's harmless test chats with three or more
    authors, not all of them, band by band (decision-169). Within these bands the flagged and
    full slices hold the same chats, so this cannot tell the two slices apart."""
    _, points = layer_of(conda_beside_pan2012(committed_breakdown, conda), "point")
    want = []
    for band, row in ((LengthBand.MEDIUM, "10–49"), (LengthBand.LONG, "50+")):
        pan = committed_breakdown.rate(
            HEADLINE, Split.TEST, Slice.FLAGGED, False, author_count="3+", band=band
        )
        game = conda.rate(HEADLINE, Scope.FLAGGED_SLICE, Grouping.BAND, band)
        want += [(row, PAN_THREE_PLUS, pan.counts()), (row, CONDA_MATCHES, game.counts())]
    assert [(p["row"], p["group"], p["counts"]) for p in points] == want
    two = committed_breakdown.rate(
        HEADLINE, Split.TEST, Slice.FLAGGED, False, author_count="2", band=LengthBand.MEDIUM
    )
    assert two.counts() not in {p["counts"] for p in points}


def test_conda_beside_pan2012_reads_the_setting_asked_for_on_both_sides(committed_breakdown, conda):
    _, points = layer_of(conda_beside_pan2012(committed_breakdown, conda, point=OTHER), "point")
    want = [
        rate.counts()
        for band in (LengthBand.MEDIUM, LengthBand.LONG)
        for rate in (
            committed_breakdown.rate(
                OTHER, Split.TEST, Slice.FLAGGED, False, author_count="3+", band=band
            ),
            conda.rate(OTHER, Scope.FLAGGED_SLICE, Grouping.BAND, band),
        )
    ]
    assert [p["counts"] for p in points] == want


def test_conda_beside_pan2012_shares_one_x_scale_ending_on_a_tick(committed_breakdown, conda):
    """Every layer on [0, top], so the connector cannot stretch the axis, and the last tick is
    the axis's end."""
    chart = conda_beside_pan2012(committed_breakdown, conda)
    dot, _ = layer_of(chart, "point")
    top = dot["encoding"]["x"]["scale"]["domain"][1]
    rule, _ = layer_of(chart, "rule")
    assert rule["encoding"]["x"]["scale"]["domain"] == [0, top]
    assert dot["encoding"]["x"]["axis"]["values"][-1] == top


def test_conda_beside_pan2012_prints_rates_to_one_decimal(committed_breakdown, conda):
    """Rates near 5% would read as equal at whole percents."""
    _, points = layer_of(conda_beside_pan2012(committed_breakdown, conda), "point")
    assert all(p["text"] == f"{p['value']:.1f}%" for p in points)


def test_conda_false_flags_by_slang_reads_the_setting_asked_for(conda):
    _, points = layer_of(conda_false_flags_by_slang(conda, point=OTHER), "circle")
    want = conda.rate(OTHER, Scope.FLAGGED_SLICE, Grouping.SLANG, "low").counts()
    assert points[0]["counts"] == want


def test_conda_beside_pan2012_keeps_every_dot_and_its_label_inside_the_axis(
    committed_breakdown, conda
):
    chart = conda_beside_pan2012(committed_breakdown, conda)
    dot, points = layer_of(chart, "point")
    top = dot["encoding"]["x"]["scale"]["domain"][1]
    assert top >= max(p["high"] for p in points) > top - 5 and top % 5 == 0
    assert dot["encoding"]["x"]["scale"]["padding"] >= 40  # a "0.0%" label left of a dot at 0


def test_conda_false_flags_by_slang_draws_the_bands_low_to_high_without_few_labels(conda):
    chart = conda_false_flags_by_slang(conda)
    dot, points = layer_of(chart, "circle")
    assert [p["row"] for p in points] == list(SLANG_NAMES.values())
    assert [p["counts"] for p in points] == [
        conda.rate(HEADLINE, Scope.FLAGGED_SLICE, Grouping.SLANG, band).counts()
        for band in SLANG_NAMES
    ]
    assert dot["encoding"]["y"]["sort"] == list(SLANG_NAMES.values())
    assert dot["mark"]["color"] == SERIES[0] and "color" not in dot["encoding"]


def test_conda_false_flags_by_slang_reads_the_scope_asked_for(conda):
    _, points = layer_of(conda_false_flags_by_slang(conda, scope=Scope.ALL), "circle")
    assert points[0]["counts"] == conda.rate(HEADLINE, Scope.ALL, Grouping.SLANG, "low").counts()


def test_conda_beside_pan2012_draws_both_datasets_in_sentinels_colour_named_by_shape(
    committed_breakdown, conda
):
    spec, _ = layer_of(conda_beside_pan2012(committed_breakdown, conda), "point")
    assert spec["mark"]["color"] == SERIES[0] and "color" not in spec["encoding"]
    assert spec["mark"]["filled"] is True
    shape = spec["encoding"]["shape"]
    assert shape["scale"] == {
        "domain": [PAN_THREE_PLUS, CONDA_MATCHES],
        "range": ["circle", "square"],
    }
    assert shape["legend"]["direction"] == "vertical"


@pytest.mark.parametrize("groups", [("a",), ("a", "b", "c")])
def test_a_dumbbell_draws_exactly_two_groups(groups):
    rates = {"10–49": tuple(rate(k, 10) for k, _ in enumerate(groups, 1))}
    with pytest.raises(ValueError, match=f"draws 2 groups, not {len(groups)}"):
        figures._dumbbell(
            rates,
            groups,
            colour=SERIES[0],
            x_title="x",
            row_title="y",
            top=100,
            step=10,
            decimals=0,
            width=400,
        )


def test_false_alarms_by_author_count_pairs_three_or_more_authors_with_two_within_each_band(
    committed_breakdown,
):
    """Harmless test chats on the flagged slice, three or more authors beside two, band by band,
    so a gap is not longer chats' alone; the values are the committed breakdown's. Every chat in
    these bands has 10+ messages and 2+ authors, so the flagged and full slices hold the same
    chats there and this cannot tell the two slices apart; a swap of bands or author counts is
    caught because the committed cells differ."""
    _, points = layer_of(false_alarms_by_author_count(committed_breakdown), "point")
    want = []
    for band, row in ((LengthBand.MEDIUM, "10–49"), (LengthBand.LONG, "50+")):
        for count, group in (
            (AuthorCount.THREE_OR_MORE, THREE_PLUS_AUTHORS),
            (AuthorCount.TWO, TWO_AUTHORS),
        ):
            r = committed_breakdown.rate(
                HEADLINE, Split.TEST, Slice.FLAGGED, False, author_count=count, band=band
            )
            want.append((row, group, r.counts(), pytest.approx(100 * r.value)))
    assert [(p["row"], p["group"], p["counts"], p["value"]) for p in points] == want


def test_false_alarms_by_author_count_reads_the_setting_asked_for(committed_breakdown):
    _, points = layer_of(false_alarms_by_author_count(committed_breakdown, point=OTHER), "point")
    first = committed_breakdown.rate(
        OTHER,
        Split.TEST,
        Slice.FLAGGED,
        False,
        author_count=AuthorCount.THREE_OR_MORE,
        band=LengthBand.MEDIUM,
    )
    assert points[0]["counts"] == first.counts()


def test_pan2012s_group_chats_take_the_same_shape_in_both_band_charts(committed_breakdown, conda):
    """Both charts draw PAN-2012's harmless 3+ author chats, the same rates, and sit next to each
    other on the page and in the report, so those dots take the same shape (decision-187)."""

    def group_dots(chart, group):
        spec, points = layer_of(chart, "point")
        scale = spec["encoding"]["shape"]["scale"]
        shape = dict(zip(scale["domain"], scale["range"], strict=True))[group]
        return shape, [(p["row"], p["counts"]) for p in points if p["group"] == group]

    by_author = group_dots(false_alarms_by_author_count(committed_breakdown), THREE_PLUS_AUTHORS)
    beside = group_dots(conda_beside_pan2012(committed_breakdown, conda), PAN_THREE_PLUS)
    assert by_author == beside
    assert by_author[0] == "circle" and len(by_author[1]) == 2


def test_false_alarms_by_author_count_ends_its_axis_on_a_tick_above_every_interval(
    committed_breakdown,
):
    dot, points = layer_of(false_alarms_by_author_count(committed_breakdown), "point")
    top = dot["encoding"]["x"]["scale"]["domain"][1]
    assert top >= max(p["high"] for p in points) > top - 5 and top % 5 == 0
    assert "direction" not in dot["encoding"]["shape"]["legend"]  # two short names fit one line
    assert dot["encoding"]["x"]["axis"]["values"][-1] == top


@pytest.mark.parametrize("draw", ["beside", "slang"])
def test_each_conda_chart_fills_the_page_width_unless_told_otherwise(
    committed_breakdown, conda, draw
):
    def chart(**kw):
        if draw == "beside":
            return conda_beside_pan2012(committed_breakdown, conda, **kw)
        return conda_false_flags_by_slang(conda, **kw)

    assert chart().width == "container"
    assert chart(width=300).width == 300
    chart().to_dict()


@pytest.fixture(scope="module")
def uncertainty():
    return read_uncertainty(UNCERTAINTY_FILE)


def rule_fields(chart):
    """Each rule layer's plotted fields, as {channel: field}, in layer order."""
    found = []
    for layer in chart.layer:
        spec = layer.to_dict()
        if spec["mark"]["type"] == "rule":
            found.append({c: e["field"] for c, e in spec["encoding"].items() if "field" in e})
    return found


def test_caught_against_random_plots_both_intervals_of_each_detector_and_target(uncertainty):
    points = {
        (p.configuration.detector, p.max_fpr, p.estimand): p.interval
        for p in uncertainty.points
        if p.slice is Slice.FULL
    }
    _, dots = layer_of(caught_against_random(uncertainty), "circle")
    assert len(dots) == len({(d, f) for d, f, _ in points}) == 4
    for dot in dots:
        key = (dot["detector"].lower(), {"5% target": 0.05, "1% target": 0.01}[dot["target"]])
        for prefix, estimand in (
            ("caught", Estimand.RECALL),
            ("flagged", Estimand.FALSE_POSITIVE_RATE),
        ):
            i = points[*key, estimand]
            assert (dot[prefix], dot[f"{prefix}_low"], dot[f"{prefix}_high"]) == pytest.approx(
                (100 * i.estimate, 100 * i.low, 100 * i.high)
            )
            assert dot[f"{prefix}_text"] == (
                f"{100 * i.estimate:.1f}% [{100 * i.low:.1f}, {100 * i.high:.1f}]"
            )


def test_caught_against_random_draws_each_interval_along_its_own_axis(uncertainty):
    chart = caught_against_random(uncertainty)
    assert rule_fields(chart) == [
        {"x": "flagged_low", "x2": "flagged_high", "y": "caught", "color": "detector"},
        {"x": "flagged", "y": "caught_low", "y2": "caught_high", "color": "detector"},
    ]
    labels = [
        layer.to_dict()["encoding"]["text"]["field"]
        for layer in chart.layer
        if layer.to_dict()["mark"]["type"] == "text"
    ]
    assert "target" in labels  # each dot is named by its target; the legend names the detector


def test_caught_against_random_draws_chance_as_a_diagonal_inside_the_plot(uncertainty):
    chart = caught_against_random(uncertainty)
    spec, line = layer_of(chart, "line")
    assert spec["mark"]["strokeDash"]  # a reference, not a series
    (start, end) = [(v["x"], v["y"]) for v in line]
    assert start == (0, 0) and end[0] == end[1] > 0
    dot, _ = layer_of(chart, "circle")
    x_top = dot["encoding"]["x"]["scale"]["domain"][1]
    y_top = dot["encoding"]["y"]["scale"]["domain"][1]
    assert end[0] == min(x_top, y_top)


Detector = namedtuple("Detector", "detector")


def test_caught_against_random_ends_the_diagonal_where_the_shorter_axis_ends():
    """Recall below the false-alarm rate everywhere: the y axis is the shorter one."""
    points = [
        SimpleNamespace(
            configuration=Detector(detector),  # a key, so hashable
            max_fpr=0.05,
            slice=Slice.FULL,
            estimand=estimand,
            interval=interval(value, value / 2, value * 1.5),
        )
        for detector in ("sentinel", "d1")
        for estimand, value in ((Estimand.RECALL, 0.01), (Estimand.FALSE_POSITIVE_RATE, 0.2))
    ]
    chart = caught_against_random(SimpleNamespace(points=points))
    _, line = layer_of(chart, "line")
    dot, _ = layer_of(chart, "circle")
    y_top = dot["encoding"]["y"]["scale"]["domain"][1]
    assert y_top < dot["encoding"]["x"]["scale"]["domain"][1]
    assert line[1]["x"] == line[1]["y"] == y_top


def test_caught_against_random_colours_sentinel_then_d1_with_a_legend(uncertainty):
    spec, _ = layer_of(caught_against_random(uncertainty), "circle")
    color = spec["encoding"]["color"]
    assert color["scale"] == {"domain": ["Sentinel", "d1"], "range": list(SERIES[:2])}
    assert color["legend"]["orient"] == "top"


@pytest.fixture(scope="module")
def question_share():
    return read_question_share(QUESTION_SHARE_FILE)


def test_question_names_cover_exactly_the_shipped_questions():
    assert set(QUESTION_NAMES) == {q.id for q in load_questions().questions}


def test_question_yes_share_plots_each_groups_rate_with_its_wilson_interval(question_share):
    _, rows = layer_of(question_yes_share(question_share), "point")
    assert len(rows) == len(QUESTION_GROUPS) * len(QUESTION_NAMES)
    by = {(r["row"].removesuffix(" ★"), r["group"]): r for r in rows}
    for question, groups in question_share.items():
        for group, name in QUESTION_GROUPS.items():
            rate, row = groups[group], by[QUESTION_NAMES[question], name]
            low, high = rate.wilson()
            assert (row["value"], row["low"], row["high"]) == pytest.approx(
                (100 * rate.value, 100 * low, 100 * high)
            )
            assert row["text"] == f"{100 * rate.value:.1f}% ({rate.counts()})"


def test_question_yes_share_marks_validation_with_a_grey_tick_and_its_own_key(question_share):
    chart = question_yes_share(question_share)
    tick, rows = layer_of(chart, "tick")
    assert len(rows) == len(QUESTION_NAMES)
    by = {r["row"].removesuffix(" ★"): r for r in rows}
    for question, groups in question_share.items():
        rate = groups["validation-negatives"]
        assert by[QUESTION_NAMES[question]]["value"] == pytest.approx(100 * rate.value)
        assert by[QUESTION_NAMES[question]]["group"] == VALIDATION_NAME
    assert MUTED not in SERIES  # grey, not a series colour
    assert tick["encoding"]["color"]["scale"] == {"domain": [VALIDATION_NAME], "range": [MUTED]}
    assert tick["encoding"]["color"]["legend"]["symbolStrokeColor"] == MUTED
    dot, _ = layer_of(chart, "point")
    assert tick["encoding"]["y"] == dot["encoding"]["y"]  # on the dots' sorted rows
    assert tick["encoding"]["color"]["legend"]["orient"] == "bottom"  # its own key, below


def test_question_yes_share_draws_both_groups_in_d1s_colour_named_by_shape(question_share):
    """Both groups are d1's, so one colour; the legend names them by shape, grooming the circle
    (decision-187). Hollow is not used: elsewhere it marks a result to read with caution."""
    assert QUESTION_GROUPS == {"test-positives": "Grooming", "test-negatives": "Harmless, test"}
    chart = question_yes_share(question_share)
    spec, rows = layer_of(chart, "point")
    assert set(spec["encoding"]) == {"x", "y", "shape", "tooltip"}  # nothing else varies by group
    assert spec["mark"]["color"] == SERIES[1]
    assert spec["mark"]["filled"] is True and not {"fill", "fillOpacity"} & spec["mark"].keys()
    shape = spec["encoding"]["shape"]
    assert shape["scale"] == {
        "domain": ["Grooming", "Harmless, test"],
        "range": ["circle", "square"],
    }
    assert {r["group"] for r in rows} == {"Grooming", "Harmless, test"}
    legend = shape["legend"]
    assert (legend["orient"], legend["direction"]) == ("top", "vertical")  # fits over a phone
    assert legend["symbolFillColor"] == legend["symbolStrokeColor"] == SERIES[1]
    (interval,) = [
        layer.to_dict()["mark"]
        for layer in chart.layer
        if layer.to_dict()["mark"].get("type") == "rule"
        and layer.to_dict()["mark"].get("color") != REFERENCE
    ]
    assert interval["color"] == SERIES[1]  # d1's intervals, in d1's colour


def test_question_yes_share_sorts_questions_by_grooming_minus_harmless(question_share):
    gap = {
        QUESTION_NAMES[q]: g["test-positives"].value - g["test-negatives"].value
        for q, g in question_share.items()
    }
    spec, _ = layer_of(question_yes_share(question_share), "point")
    order = [r.removesuffix(" ★") for r in spec["encoding"]["y"]["sort"]]
    assert order == sorted(gap, key=gap.__getitem__, reverse=True)
    assert order[0] == "Probes supervision"  # the widest gap on PAN-2012, grooming higher


def test_question_yes_share_draws_intervals_and_joins_each_questions_two_dots(question_share):
    chart = question_yes_share(question_share)
    connector, interval = rule_fields(chart)
    assert (connector["x"], connector["x2"]) == ("low", "high")
    assert (interval["x"], interval["x2"]) == ("low", "high")
    _, rows = layer_of(chart, "point")
    (spans,) = [
        layer.data.values
        for layer in chart.layer
        if layer.to_dict()["mark"].get("color") == REFERENCE
    ]
    for span in spans:
        pair = [r["value"] for r in rows if r["row"] == span["row"]]
        assert (span["low"], span["high"]) == pytest.approx((min(pair), max(pair)))


def test_question_yes_share_stars_exactly_the_alert_driving_questions(question_share):
    _, rows = layer_of(question_yes_share(question_share), "point")
    starred = {r["row"] for r in rows if r["row"].endswith(" ★")}
    alert_driving = [q.id for q in load_questions().questions if q.role == "alert-driving"]
    assert starred == {f"{QUESTION_NAMES[q]} ★" for q in alert_driving}
    assert len(alert_driving) == 3  # q06, q09, q14 under decision-113


def interval(estimate, low, high, level=0.99):
    return SimpleNamespace(estimate=estimate, low=low, high=high, level=level)


def a_test(slice_, outcome, difference, *, both_caught=26, floor=None):
    """A stand-in paired test: what ``paired_differences`` reads, chosen by hand."""
    return SimpleNamespace(
        slice=slice_,
        outcome=outcome,
        difference=difference,
        both_caught=both_caught,
        floor_adjusted=floor,
    )


def a_family(*, first_full=None, first_flagged=None):
    """Four rate tests with distinct, known values and two first-flag tests."""
    first = interval(12.0, 6.0, 18.0)
    floor = interval(8.0, 4.0, 13.0, level=0.95)
    return SimpleNamespace(
        tests=(
            a_test(Slice.FULL, Outcome.CAUGHT, interval(0.2, 0.1, 0.3)),
            a_test(Slice.FULL, Outcome.FALSE_FLAG, interval(-0.01, -0.03, 0.01)),
            first_full or a_test(Slice.FULL, Outcome.FIRST_FLAG, first, floor=floor),
            a_test(Slice.FLAGGED, Outcome.CAUGHT, interval(0.5, 0.4, 0.6)),
            a_test(Slice.FLAGGED, Outcome.FALSE_FLAG, interval(0.04, 0.01, 0.07)),
            first_flagged or a_test(Slice.FLAGGED, Outcome.FIRST_FLAG, first, floor=floor),
        )
    )


def paired_rows(chart):
    return [layer_of(panel, "circle")[1] for panel in chart.vconcat]


def test_paired_differences_draws_each_rate_as_a_lead_named_by_its_leader():
    """Right of zero is Sentinel's lead: more grooming caught, fewer harmless chats flagged."""
    rates, _ = paired_rows(paired_differences(a_family()))
    expected = [
        ("Sentinel catches 20.0 points more grooming\nall chats", "Sentinel", (20.0, 10.0, 30.0)),
        (
            "Sentinel catches 50.0 points more grooming\nlonger chats",
            "Sentinel",
            (50.0, 40.0, 60.0),
        ),
        ("Sentinel flags 1.0 points fewer harmless chats\nall chats", "Sentinel", (1.0, -1.0, 3.0)),
        ("d1 flags 4.0 points fewer harmless chats\nlonger chats", "d1", (-4.0, -7.0, -1.0)),
    ]
    assert [(r["row"], r["leader"]) for r in rates] == [(row, who) for row, who, _ in expected]
    for r, (_, _, values) in zip(rates, expected, strict=True):
        assert (r["value"], r["low"], r["high"]) == pytest.approx(values)
    assert {r["kind"] for r in rates} == {"test"}
    # The tooltip keeps the difference as tested, for checking against the page's table.
    assert rates[2]["tested"] == "-1.0 [-3.0, +1.0] (99.00%)"


def test_paired_differences_draws_the_first_flag_as_d1s_lead_with_its_floor_hollow():
    _, first = paired_rows(paired_differences(a_family()))
    assert [(r["row"], r["leader"], r["kind"]) for r in first] == [
        ("d1 flags 12.0 messages sooner\nboth slices", "d1", "test"),
        (
            f"d1 held to message {SENTINEL_FLOOR}: still 8.0 messages sooner\nboth slices",
            "d1",
            "sensitivity",
        ),
    ]
    assert [(r["value"], r["low"], r["high"]) for r in first] == [
        (-12.0, -18.0, -6.0),
        (-8.0, -13.0, -4.0),
    ]
    assert first[0]["tested"] == "+12.0 [+6.0, +18.0] (99.00%)"
    assert first[1]["tested"] == "+8.0 [+4.0, +13.0] (95.00%)"


def test_paired_differences_names_sentinel_when_it_flags_sooner():
    later = a_test(
        Slice.FULL,
        Outcome.FIRST_FLAG,
        interval(-3.0, -5.0, -1.0),
        floor=interval(-4.0, -6.0, -2.0, level=0.95),
    )
    _, first = paired_rows(paired_differences(a_family(first_full=later)))
    assert first[0]["row"] == "Sentinel flags 3.0 messages sooner\nall chats"
    assert (first[0]["leader"], first[0]["value"]) == ("Sentinel", 3.0)


@pytest.mark.parametrize(
    "flagged",
    [
        dict(both_caught=25),
        dict(difference=interval(11.0, 6.0, 18.0)),
    ],
    ids=["other shared catches", "other difference"],
)
def test_paired_differences_keeps_both_first_flag_tests_when_the_slices_differ(flagged):
    change = {"both_caught": 26, "difference": interval(12.0, 6.0, 18.0)} | flagged
    test = a_test(
        Slice.FLAGGED,
        Outcome.FIRST_FLAG,
        change["difference"],
        both_caught=change["both_caught"],
        floor=interval(8.0, 4.0, 13.0, level=0.95),
    )
    _, first = paired_rows(paired_differences(a_family(first_flagged=test)))
    assert [r["row"].split("\n")[1] for r in first] == [
        "all chats",
        "all chats",
        "longer chats",
        "longer chats",
    ]


def test_paired_differences_leaves_out_a_test_that_did_not_run():
    untested = a_test(Slice.FLAGGED, Outcome.FIRST_FLAG, None, both_caught=3)
    _, first = paired_rows(paired_differences(a_family(first_flagged=untested)))
    assert [r["row"].split("\n")[1] for r in first] == ["all chats", "all chats"]


def test_paired_differences_drops_a_panel_with_no_test_and_refuses_an_empty_figure():
    untested = [
        a_test(Slice.FULL, Outcome.FIRST_FLAG, None, both_caught=3),
        a_test(Slice.FLAGGED, Outcome.FIRST_FLAG, None, both_caught=3),
    ]
    chart = paired_differences(a_family(first_full=untested[0], first_flagged=untested[1]))
    assert len(chart.vconcat) == 1
    nothing = SimpleNamespace(
        tests=tuple(a_test(t.slice, t.outcome, None) for t in a_family().tests)
    )
    with pytest.raises(ValueError, match="no paired test ran"):
        paired_differences(nothing)


def test_paired_differences_colours_by_leader_marks_zero_and_says_which_side_is_whose():
    for panel in paired_differences(a_family()).vconcat:
        tick, rows = layer_of(panel, "tick")
        assert tick["encoding"]["x"] == {"datum": 0}
        dot, _ = layer_of(panel, "circle")
        x = dot["encoding"]["x"]
        low, high = x["scale"]["domain"]
        assert low <= min(0, *(r["low"] for r in rows))
        assert high >= max(0, *(r["high"] for r in rows))
        assert "d1 ahead" in x["title"][0] and "Sentinel ahead" in x["title"][0]
        assert x["title"][0].index("d1") < x["title"][0].index("Sentinel")  # d1 left
        stroke = dot["encoding"]["stroke"]
        assert stroke["scale"] == {"domain": ["Sentinel", "d1"], "range": list(SERIES[:2])}
        fill = dot["encoding"]["fill"]
        assert fill["condition"]["test"] == "(datum.kind === 'test')"
        assert fill["value"] == "white"  # the sensitivity is hollow
        assert rule_fields(panel) == [{"x": "low", "x2": "high", "y": "row", "color": "leader"}]


def test_paired_differences_reads_the_committed_comparison(uncertainty):
    rates, first = paired_rows(paired_differences(uncertainty))
    caught = {t.slice: t for t in uncertainty.tests if t.outcome is Outcome.CAUGHT}
    assert rates[0]["value"] == pytest.approx(100 * caught[Slice.FULL].difference.estimate)
    full = next(
        t for t in uncertainty.tests if (t.slice, t.outcome) == (Slice.FULL, Outcome.FIRST_FLAG)
    )
    assert first[-1]["value"] == pytest.approx(-full.floor_adjusted.estimate)


@pytest.fixture(scope="module")
def build_script():
    return load_script("build_figures")


def test_the_build_writes_svg_png_and_spec_for_each_figure_repeatably(tmp_path, build_script):
    first = build_script.build(REPO, tmp_path / "a")
    second = build_script.build(REPO, tmp_path / "b")
    assert [p.name for p in first] == [
        f"{name}.{kind}" for name in sorted(FIGURES) for kind in ("svg", "png", "vl.json")
    ]
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes()
    svg, png = first[0].read_text("utf-8"), first[1].read_bytes()
    assert svg.startswith("<svg")
    svg_width = int(svg.split('width="', 1)[1].split('"', 1)[0])
    assert png.startswith(b"\x89PNG")
    assert int.from_bytes(png[16:20], "big") == build_script.PNG_SCALE * svg_width


def shared_readers(figure):
    """Sources of ``figure`` that one reader loads, so position alone cannot tell them apart."""
    readers = [source.read for source in figure.sources]
    return [i for i, read in enumerate(readers) if readers.count(read) > 1]


def test_a_figure_with_sources_of_one_type_draws_the_same_chart_in_any_order():
    """Sources reach ``draw`` by position (decision-182); where two share a reader, a swap in
    ``FIGURES`` would go unnoticed unless the figure names each result from its contents."""
    checked = 0
    for name, figure in FIGURES.items():
        if not shared_readers(figure):
            continue
        loaded = [source.read(REPO / source.path) for source in figure.sources]
        drawn = {
            figure.draw(*order, width=640).to_json() for order in itertools.permutations(loaded)
        }
        assert len(drawn) == 1, f"{name} changes with its sources' order"
        checked += 1
    assert checked >= 2  # comparison-how-early and comparison-review-cost, at least


def test_a_comparison_figure_reads_only_files_the_pairing_check_covers():
    """``check_sources`` guards the files in ``pairing.SOURCES``; a comparison figure drawn
    from any other file would escape it."""
    covered = {f"results/{file}" for file in SOURCES.values()}
    for name, figure in FIGURES.items():
        if name.startswith("comparison-"):
            assert {source.path for source in figure.sources} <= covered, name


def test_the_committed_figures_are_up_to_date_with_the_code_and_results(build_script):
    """CI's freshness check: rebuild and commit report/figures/ when this fails."""
    assert build_script.check(REPO, REPO / "report" / "figures") == []


def test_the_check_names_a_missing_a_stale_and_an_unregistered_spec(tmp_path, build_script):
    out = tmp_path / "figures"
    build_script.build(REPO, out)
    assert build_script.check(REPO, out) == []
    first, second, *_ = sorted(FIGURES)
    (out / f"{first}.vl.json").unlink()
    (out / f"{second}.vl.json").write_text("{}\n", "utf-8")
    (out / "old-figure.vl.json").write_text("{}\n", "utf-8")
    (out / f"{second}.png").unlink()  # renders are not committed, so not checked
    assert build_script.check(REPO, out) == [
        f"missing: {first}.vl.json",
        "not a registered figure: old-figure.vl.json",
        f"stale: {second}.vl.json",
    ]


def test_a_figure_is_drawn_from_its_own_sources_under_the_root_in_order(tmp_path):
    """The root is where results are read from, so a figure follows its sources, not the repo,
    and each source's reader loads its own file."""
    calls = []

    def reader(tag):
        def read(path):
            calls.append((tag, path))
            return tag

        return read

    figure = Figure(
        sources=(Source("results/x.json", reader("x")), Source("results/y.json", reader("y"))),
        draw=lambda *results, width: (results, width),
    )
    assert figure.chart(tmp_path, width=300) == (("x", "y"), 300)
    assert calls == [("x", tmp_path / "results" / "x.json"), ("y", tmp_path / "results" / "y.json")]


def test_a_figure_with_no_source_is_refused():
    with pytest.raises(ValueError, match="at least one committed result"):
        Figure(sources=(), draw=lambda *results, width: None)


def test_the_report_readme_links_every_figure():
    readme = (REPO / "report" / "README.md").read_text()
    for name in FIGURES:
        for kind in ("svg", "png", "vl.json"):
            assert f"figures/{name}.{kind})" in readme, f"report/README.md: no {name}.{kind} link"
