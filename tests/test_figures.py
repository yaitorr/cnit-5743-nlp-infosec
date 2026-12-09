"""The report's figures: drawn from the committed sweep, sized for slides, written repeatably.

Needs Altair and vl-convert, from the ``notebooks`` group: skipped without them.
"""

from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("altair")
pytest.importorskip("vl_convert")

from grooming_eval.evaluation import ReportedPoint, Slice, read_sweep  # noqa: E402
from grooming_eval.figures import (  # noqa: E402
    FIGURES,
    SERIES,
    how_early,
    how_early_panels,
    review_cost,
)
from grooming_eval.sentinel_run import CLIPPED_TOP3_MEAN  # noqa: E402
from scripts import load_script  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SWEEP = REPO / "results" / "sentinel_pan2012_sweep.json"


@pytest.fixture(scope="module")
def sweep():
    return read_sweep(SWEEP)


def views(chart):
    """The chart's views with a width: the panels of a stacked chart, or the chart itself."""
    return chart.vconcat if hasattr(chart, "vconcat") and chart.vconcat else [chart]


@pytest.mark.parametrize("name", sorted(FIGURES))
def test_every_figure_draws_at_the_width_asked_with_the_recessive_theme(sweep, name):
    chart = FIGURES[name](sweep, width=500)  # not the default, so a width ignored would fail
    assert [view.width for view in views(chart)] == [500] * len(views(chart))
    spec = chart.to_dict()  # a valid Vega-Lite spec, or Altair raises
    assert spec["config"]["view"]["stroke"] is None
    assert spec["config"]["background"] == "white"


def test_the_page_draws_each_chart_at_its_container_width(sweep):
    for chart in (*how_early_panels(sweep), review_cost(sweep)):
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
    assert colour["scale"]["range"] == list(SERIES)
    # One legend, above the top panel.
    assert bottom.layer[1].encoding.color.to_dict()["legend"] is None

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


def test_how_early_refuses_more_series_than_colour_slots(sweep):
    """A fourth series would need a fourth hue; the palette never cycles (dataviz rule)."""
    extra = ReportedPoint(configuration=CLIPPED_TOP3_MEAN, max_fpr=0.01)
    crowded = replace(sweep, meta=replace(sweep.meta, reported=(*sweep.meta.reported, extra)))
    for draw in (how_early, how_early_panels):
        with pytest.raises(ValueError, match="4 series but 3 colour slots"):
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


@pytest.fixture(scope="module")
def build_script():
    return load_script("build_figures")


def test_the_build_writes_svg_png_and_spec_for_each_figure_repeatably(tmp_path, build_script):
    first = build_script.build(SWEEP, tmp_path / "a")
    second = build_script.build(SWEEP, tmp_path / "b")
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


def test_the_committed_figures_are_up_to_date_with_the_code_and_results(build_script):
    """CI's freshness check: rebuild and commit report/figures/ when this fails."""
    assert build_script.check(SWEEP, REPO / "report" / "figures") == []


def test_the_check_names_a_missing_a_stale_and_an_unregistered_spec(tmp_path, build_script):
    out = tmp_path / "figures"
    build_script.build(SWEEP, out)
    assert build_script.check(SWEEP, out) == []
    first, second = sorted(FIGURES)
    (out / f"{first}.vl.json").unlink()
    (out / f"{second}.vl.json").write_text("{}\n", "utf-8")
    (out / "old-figure.vl.json").write_text("{}\n", "utf-8")
    (out / f"{second}.png").unlink()  # renders are not committed, so not checked
    assert build_script.check(SWEEP, out) == [
        f"missing: {first}.vl.json",
        "not a registered figure: old-figure.vl.json",
        f"stale: {second}.vl.json",
    ]


def test_the_report_readme_links_every_figure():
    readme = (REPO / "report" / "README.md").read_text()
    for name in FIGURES:
        for kind in ("svg", "png", "vl.json"):
            assert f"figures/{name}.{kind})" in readme, f"report/README.md: no {name}.{kind} link"
