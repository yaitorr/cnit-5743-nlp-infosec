"""The report's figures, drawn from a committed sweep only (decision-39).

Each figure is an Altair chart. The results page shows it as a cell's output, as marimo's plotting
guide does, at the page's width (``width="container"``), so it reflows on a phone and has tooltips.
``scripts/build_figures.py`` writes the same chart, its plot ``SLIDE`` pixels, to
``report/figures/``, so the page, the report and the slides draw from one piece of code. A figure
is named in ``FIGURES``; the report cites it by that name.

Text is sized in pixels for the page. Written at ``SLIDE`` size, a figure is about 700 pixels wide
with its axes and key; stretched across a 13.33-inch slide, its 12- to 14-pixel text reads at about
16 to 19 points. Colours are the page's validated categorical slots, in fixed order; orange and aqua
sit under 3:1 contrast, so a figure with two or more series has a legend, and the page a table of
the same numbers.
"""

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Literal

import altair as alt

from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import EARLY_ANCHOR, Configuration, Slice, SweepFile
from grooming_eval.report import (
    AGGREGATOR_NAMES,
    REVIEW_BUDGET,
    REVIEW_BUDGET_RANGE,
    caught,
    false_alarms,
    target_name,
    targets_by_threshold,
)
from grooming_eval.sentinel_run import CLIPPED_TOP3_MEAN

SLIDE = (640, 360)
"""Width and height in pixels of a figure written for the report and slides (16:9)."""
FONT, TITLE = 13, 14
SERIES = ("#257de0", "#f47230", "#00b894")
INK, MUTED, GRID, REFERENCE, BAND = "#191919", "#666666", "#e7e7e7", "#b8b8b8", "#ececec"

Width = int | Literal["container"]
"""A chart's width: the page's (``"container"``, the default) or a fixed number of pixels."""

Series = tuple[Configuration, float, str]
"""A curve to draw: configuration, target false-positive rate and its legend label."""


def how_early_series(sweep: SweepFile) -> list[Series]:
    """The reported points, highest target first, then the top-3 mean at the main target: the
    sensitivity run on timing beside the headline (decision-76)."""
    reported = sorted(sweep.meta.reported, key=lambda p: -p.max_fpr)
    points = [(p.configuration, p.max_fpr) for p in reported]
    points.append((CLIPPED_TOP3_MEAN, reported[0].max_fpr))
    return [
        (c, f, f"{AGGREGATOR_NAMES[c.aggregator].capitalize()}, {target_name(f)} target")
        for c, f in points
    ]


def how_early(sweep: SweepFile, *, width: int = SLIDE[0]) -> alt.VConcatChart:
    """Grooming caught (top) and harmless flagged (bottom) by each message, on all test chats,
    with grey lines at Sentinel's skewness floor and at the message by which a catch is early.
    One chart, for the report and slides; the page shows ``how_early_panels``."""
    return _configure(alt.vconcat(*_how_early_panels(sweep, width), spacing=8))


def how_early_panels(
    sweep: SweepFile, *, width: Width = "container"
) -> tuple[alt.LayerChart, alt.LayerChart]:
    """``how_early``'s two panels as two charts, for the page: Vega-Lite does not size a stacked
    chart to its container, so each panel fills the page's width on its own."""
    top, bottom = _how_early_panels(sweep, width)
    return _configure(top), _configure(bottom)


def _how_early_panels(sweep: SweepFile, width: Width) -> tuple[alt.LayerChart, alt.LayerChart]:
    series = how_early_series(sweep)
    if len(series) > len(SERIES):  # a fourth series would need a fourth hue; slots never cycle
        raise ValueError(f"{len(series)} series but {len(SERIES)} colour slots")
    rows = []
    for configuration, max_fpr, label in series:
        curve = sweep.curve(configuration, max_fpr=max_fpr, slice_=Slice.FULL)
        rows += [
            {
                "series": label,
                "message": m,
                "caught": 100 * p / curve.n_positives,
                "flagged": 100 * n / curve.n_negatives,
            }
            for m, p, n in zip(
                curve.messages_seen, curve.positives_flagged, curve.negatives_flagged, strict=True
            )
        ]
    end = sweep.grid.max_messages
    ticks = [1, DEFAULT_MIN_SIZE_OF_SCORES, EARLY_ANCHOR, 30, 50, 100, end]
    colour = alt.Color(
        "series:N",
        scale=alt.Scale(domain=[label for *_, label in series], range=list(SERIES)),
        legend=alt.Legend(title=None, orient="top", columns=1),
    )
    references = (
        alt.Chart(alt.Data(values=[{"message": m} for m in ticks[1:3]]))
        .mark_rule(color=REFERENCE)
        .encode(x="message:Q")
    )

    def panel(field: str, title: str, height: int, *, bottom: bool) -> alt.LayerChart:
        # The legend once, above the top panel; both y axes one width, so the panels line up.
        x = alt.X(
            "message:Q",
            scale=alt.Scale(domain=[1, end], nice=False),
            axis=alt.Axis(values=ticks, labels=bottom, title="Messages seen" if bottom else None),
        )
        lines = (
            alt.Chart(alt.Data(values=rows))
            .mark_line(strokeWidth=2)
            .encode(
                x=x,
                y=alt.Y(
                    f"{field}:Q",
                    title=title,
                    scale=alt.Scale(domainMin=0),
                    axis=alt.Axis(minExtent=30),
                ),
                color=colour.legend(None) if bottom else colour,
                tooltip=[
                    alt.Tooltip("series:N", title="Line"),
                    alt.Tooltip("message:Q", title="Messages seen"),
                    alt.Tooltip(f"{field}:Q", title=title, format=".1f"),
                ],
            )
        )
        return alt.layer(references, lines).properties(width=width, height=height)

    _, slide_height = SLIDE
    return (
        panel("caught", "Grooming caught (%)", round(slide_height * 0.45), bottom=False),
        panel("flagged", "Harmless flagged (%)", round(slide_height * 0.3), bottom=True),
    )


def review_cost(sweep: SweepFile, *, width: Width = "container") -> alt.LayerChart:
    """What each threshold costs in reviews against what it catches, for the first reported
    configuration on all test chats: one dot per distinct threshold, joined in target order.

    The cost is first reviews per 1,000 conversations where grooming is rare, about the
    false-alarm rate times 1,000, which is what decision-57's budget (the shaded band and its
    working value) assumes. The test split's own load, at its far higher prevalence, and the
    second reviews (decision-92) stay in the results page's table."""
    configuration = sweep.meta.reported[0].configuration
    groups = targets_by_threshold(sweep, configuration, Slice.FULL)
    last = len(groups) - 1
    points = []
    for i, (targets, row) in enumerate(groups):
        target = f"{' = '.join(target_name(f) for f in targets)} target"
        points.append(
            {
                "target": target,
                "label": f"{target}\n{caught(row).percent(digits=0)} caught",
                "cost": 1000 * false_alarms(row).value,
                "caught": 100 * caught(row).value,
                # Away from the line, which rises to the right: below-right of each dot but the
                # last, which has nothing above it. Never to the left, where a narrow page would
                # push a label into the y axis.
                "place": "last" if i == last else "below",
            }
        )
    low, high = REVIEW_BUDGET_RANGE
    x = alt.X(
        "cost:Q",
        title=["First reviews per 1,000 conversations,", "where grooming is rare"],
        scale=alt.Scale(domain=[0, max(high, *(p["cost"] for p in points)) * 1.2], nice=False),
    )
    y = alt.Y("caught:Q", title="Grooming caught (%)", scale=alt.Scale(domain=[0, 100]))
    data = alt.Chart(alt.Data(values=points))

    # The budget range is read from a key above the plot, and the working value's line is named
    # where it ends, so the plot carries only that name and the points' labels.
    band = (
        alt.Chart(
            alt.Data(values=[{"low": low, "high": high, "name": f"Review budget, {low}–{high}"}])
        )
        .mark_rect()
        .encode(
            x="low:Q",
            x2="high:Q",
            fill=alt.Fill(
                "name:N",
                scale=alt.Scale(range=[BAND]),
                legend=alt.Legend(
                    title=None,
                    orient="top",
                    labelColor=MUTED,
                    labelFontSize=FONT - 1,
                    labelLimit=0,
                    symbolType="square",
                    symbolStrokeColor=REFERENCE,
                    symbolStrokeWidth=1,
                ),
            ),
        )
    )
    budget_data = alt.Chart(
        alt.Data(
            values=[
                {"cost": REVIEW_BUDGET, "caught": 100, "name": f"Working budget, {REVIEW_BUDGET}"}
            ]
        )
    )
    budget = budget_data.mark_rule(color=REFERENCE, strokeWidth=1.5).encode(x="cost:Q")
    budget_label = budget_data.mark_text(
        align="left", baseline="top", dx=4, dy=2, color=MUTED, fontSize=FONT - 1
    ).encode(x="cost:Q", y="caught:Q", text="name:N")
    curve = data.mark_line(
        color=SERIES[0], strokeWidth=2, point=alt.OverlayMarkDef(size=90, color=SERIES[0])
    ).encode(
        x=x,
        y=y,
        order=alt.Order("cost:Q"),
        tooltip=[
            alt.Tooltip("target:N", title="Target"),
            alt.Tooltip("cost:Q", title="First reviews per 1,000, grooming rare", format=".1f"),
            alt.Tooltip("caught:Q", title="Grooming caught (%)", format=".1f"),
        ],
    )
    placements = {
        "below": {"align": "left", "baseline": "top", "dx": 8, "dy": 6},
        "last": {"align": "left", "baseline": "bottom", "dx": 6, "dy": -8},
    }
    labels = [
        data.transform_filter(alt.datum.place == place)
        .mark_text(color=INK, fontSize=FONT, lineBreak="\n", **style)
        .encode(x="cost:Q", y="caught:Q", text="label:N")
        for place, style in placements.items()
    ]
    return _configure(
        alt.layer(band, budget, budget_label, curve, *labels).properties(
            width=width, height=SLIDE[1] - 70
        )
    )


FIGURES: Mapping[str, Callable[..., alt.TopLevelMixin]] = MappingProxyType(
    {"sentinel-how-early": how_early, "sentinel-review-cost": review_cost}
)
"""Each figure the report may cite, by the file name it is written under (without extension).
Each takes the sweep and a keyword ``width`` in pixels."""


def _configure[C: alt.TopLevelMixin](chart: C) -> C:
    """Recessive axes: a hairline grid behind the data, no frame, muted ticks; white ground."""
    return (
        chart.configure(background="white", font="Helvetica, Arial, sans-serif", padding=8)
        .configure_view(stroke=None)
        .configure_axis(
            domainColor=GRID,
            gridColor=GRID,
            tickColor=GRID,
            labelColor=MUTED,
            labelFontSize=FONT - 1,
            titleColor=INK,
            titleFontSize=TITLE,
            titleFontWeight="normal",
        )
        .configure_axisX(grid=False)
        .configure_legend(labelColor=INK, labelFontSize=FONT, symbolStrokeWidth=3)
    )
