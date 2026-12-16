"""The report's figures, drawn from committed results only (decision-39).

Each figure is an Altair chart. The results page shows it as a cell's output, as marimo's plotting
guide does, at the page's width (``width="container"``), so it reflows on a phone and has tooltips.
``scripts/build_figures.py`` writes the same chart, its plot ``SLIDE`` pixels, to
``report/figures/``, so the page, the report and the slides draw from one piece of code. A figure
is named in ``FIGURES``, with the committed results it reads; the report cites it by that name.

Text is sized in pixels for the page. Written at ``SLIDE`` size, a figure is about 700 pixels wide
with its axes and key; stretched across a 13.33-inch slide, its 12- to 14-pixel text reads at about
16 to 19 points. Colours come from ``grooming_eval.palette``, which says why a figure with two or
more series has a legend.
"""

import math
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Literal, NamedTuple

import altair as alt

from grooming_eval.d1_results import QUESTION_SHARE_FILE, read_question_share
from grooming_eval.data import Split
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    COMPARISON,
    EARLY_ANCHOR,
    Configuration,
    Slice,
    SweepCurve,
    SweepFile,
    SweepRow,
    read_sweep,
)
from grooming_eval.pairing import SOURCES, by_detector
from grooming_eval.palette import BAND, GRID, INK, MUTED, REFERENCE, SERIES
from grooming_eval.placement_results import PLACEMENT_FILE, PlacementFile, read_placement
from grooming_eval.questions import load as load_questions
from grooming_eval.report import (
    AGGREGATOR_NAMES,
    DETECTOR_NAMES,
    MIN_N,
    REVIEW_BUDGET,
    REVIEW_BUDGET_RANGE,
    UNRELIABLE,
    Rate,
    caught,
    false_alarms,
    target_name,
    targets_by_threshold,
)
from grooming_eval.sentinel_breakdown import (
    BREAKDOWN_FILE,
    HEADLINE,
    AuthorCount,
    BreakdownFile,
    LengthBand,
    read_breakdown,
)
from grooming_eval.sentinel_conda import FILE as CONDA_FILE
from grooming_eval.sentinel_conda import (
    HIGH_FROM,
    LOW_BELOW,
    FalseFlagsFile,
    Grouping,
    Scope,
    SlangBand,
    read_false_flags,
)
from grooming_eval.sentinel_run import CLIPPED_TOP3_MEAN, SWEEP_FILE
from grooming_eval.uncertainty import (
    SENTINEL_FLOOR,
    UNCERTAINTY_FILE,
    ComparisonUncertainty,
    Estimand,
    Interval,
    Outcome,
    PairedTest,
    read_uncertainty,
)

SLIDE = (640, 360)
"""Width and height in pixels of a figure written for the report and slides (16:9)."""
FONT, TITLE = 13, 14

DASHES = ([1, 0], [6, 4])
"""Line patterns by reported target, highest first: solid, then dashed. The key shows each.
Colour names the detector and nothing else; within one detector, a pattern names the target."""
VARIANT_DASH = [2, 3]  # a list, as each of DASHES is: Vega-Lite takes it as an array
"""The sensitivity run's line pattern, dotted, beside the reported targets' ``DASHES``."""
GROUP_SHAPES = ("circle", "square")
"""A dumbbell's two groups, as marker shapes in the detector's colour. A group drawn in two
figures takes the same shape in both (PAN-2012's group chats are the circle)."""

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


def how_early(sweep: SweepFile, *, width: Width = SLIDE[0]) -> alt.VConcatChart:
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
    # Every line is Sentinel's, so one colour: the reported targets solid then dashed, and the
    # sensitivity run (``how_early_series``' last) dotted.
    series = how_early_series(sweep)
    dashes = [*_target_dashes(len(sweep.meta.reported)), VARIANT_DASH]  # refuse before reading
    curves = [
        (label, sweep.curve(configuration, max_fpr=max_fpr, slice_=Slice.FULL))
        for configuration, max_fpr, label in series
    ]
    return _caught_by_message(
        curves,
        end=sweep.grid.max_messages,
        colours=[_detector_colour("sentinel")] * len(series),
        dashes=dashes,
        width=width,
    )


def _target_dashes(count: int) -> list[list[int]]:
    """The line patterns of one detector's ``count`` reported targets, highest first; patterns
    never cycle, so a target past the last one is refused."""
    if count > len(DASHES):
        raise ValueError(f"{count} reported targets but {len(DASHES)} line patterns")
    return list(DASHES[:count])


def message_ticks(end: int) -> list[int]:
    """The messages a caught-by-message chart marks on its axis, to ``end``: the first, the
    skewness floor, the early anchor, then round numbers. Its table of the same numbers uses them
    too."""
    return [m for m in (1, DEFAULT_MIN_SIZE_OF_SCORES, EARLY_ANCHOR, 30, 50, 100) if m < end] + [
        end
    ]


def _caught_by_message(
    curves: Sequence[tuple[str, SweepCurve]],
    *,
    end: int,
    colours: list[str],
    dashes: list[list[int]] | None = None,
    key_columns: int = 1,
    width: Width,
) -> tuple[alt.LayerChart, alt.LayerChart]:
    """Grooming caught (top) and harmless flagged (bottom) by each message, one line per named
    curve, to message ``end``. ``colours`` (and ``dashes``, when given) are the scales' ranges, in
    the curves' order: with dashes, one key in ``key_columns`` columns names each line by both."""
    # Vega-Lite starts a short range over from its first value, so each line needs its own entry.
    if len(colours) < len(curves) or (dashes is not None and len(dashes) < len(curves)):
        raise ValueError(f"{len(curves)} lines but fewer colours or line patterns")
    rows = []
    for label, curve in curves:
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
    ticks = message_ticks(end)
    labels = [label for label, _ in curves]
    colour = alt.Color(
        "series:N",
        scale=alt.Scale(domain=labels, range=colours),
        legend=alt.Legend(
            title=None,
            orient="top",
            columns=key_columns,
            # A swatch long enough to show two dashes, so solid, dashed and dotted read apart.
            symbolSize=400 if dashes is not None else alt.Undefined,
        ),
    )
    # Vega-Lite merges the colour and dash keys into one when both encode the same field.
    dash = (
        {"strokeDash": alt.StrokeDash("series:N", scale=alt.Scale(domain=labels, range=dashes))}
        if dashes is not None
        else {}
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
                **{k: v.legend(None) if bottom else v for k, v in dash.items()},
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
    x, y = _review_axes(points)
    data = alt.Chart(alt.Data(values=points))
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
        alt.layer(*_review_budget(), curve, *labels).properties(width=width, height=SLIDE[1] - 70)
    )


def _review_axes(points: Sequence[Mapping[str, Any]]) -> tuple[alt.X, alt.Y]:
    """Reviews per 1,000 across, past the budget range and every point; grooming caught up."""
    high = REVIEW_BUDGET_RANGE[1]
    x = alt.X(
        "cost:Q",
        title=["First reviews per 1,000 conversations,", "where grooming is rare"],
        scale=alt.Scale(domain=[0, max(high, *(p["cost"] for p in points)) * 1.2], nice=False),
    )
    y = alt.Y("caught:Q", title="Grooming caught (%)", scale=alt.Scale(domain=[0, 100]))
    return x, y


def _review_budget() -> tuple[alt.Chart, alt.Chart, alt.Chart]:
    """decision-57's budget: its range shaded, named in a key above the plot, and its working
    value a line named where it ends, so the plot itself carries only that name."""
    low, high = REVIEW_BUDGET_RANGE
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
    return band, budget, budget_label


# --- Sentinel and d1 on the sample both read (TASK-42) -------------------------------------------

REVIEW_LABELS = MappingProxyType(
    {
        "sentinel": {"baseline": "middle", "dx": 10, "dy": 6},
        "d1": {"baseline": "bottom", "dx": 6, "dy": -4},
    }
)
"""Where ``comparison_review_cost`` puts each detector's labels: right of the dot, never left,
where a narrow page would push them into the y axis. Tuned to the committed curves: Sentinel's
rises to the right, so its labels sit just below it; d1's lies along the floor, so its labels sit
above it, clear of Sentinel's. A rerun that changes the curves' shapes may need them moved."""


class ComparisonCurve(NamedTuple):
    """One reported point's caught-by-message curve on the sample, for a comparison chart."""

    detector: str
    max_fpr: float
    curve: SweepCurve


def comparison_curves(*sweeps: SweepFile) -> list[ComparisonCurve]:
    """Each detector's curve at each of its reported targets, on all test chats: detectors in
    ``DETECTOR_NAMES`` order (``pairing.by_detector``), targets highest first. The chart and the
    page's table of the same numbers both read this."""
    return [
        ComparisonCurve(
            detector,
            point.max_fpr,
            sweep.curve(point.configuration, max_fpr=point.max_fpr, slice_=Slice.FULL),
        )
        for detector, sweep in by_detector(*sweeps)
        for point in sorted(sweep.meta.reported, key=lambda p: -p.max_fpr)
    ]


class ComparisonThresholds(NamedTuple):
    """One detector's distinct thresholds on the sample, as ``report.targets_by_threshold``
    groups them, and the targets it reports."""

    detector: str
    reported: frozenset[float]
    groups: list[tuple[list[float], SweepRow]]


def comparison_thresholds(*sweeps: SweepFile) -> list[ComparisonThresholds]:
    """Each detector's reported configuration at each distinct threshold, on all test chats, in
    ``DETECTOR_NAMES`` order. The chart and the page's tables both read this."""
    return [
        ComparisonThresholds(
            detector,
            frozenset(p.max_fpr for p in sweep.meta.reported),
            targets_by_threshold(sweep, sweep.meta.reported[0].configuration, Slice.FULL),
        )
        for detector, sweep in by_detector(*sweeps)
    ]


def _detector_colour(detector: str) -> str:
    """The detector's fixed slot: Sentinel first, d1 second (``palette``)."""
    return SERIES[list(DETECTOR_NAMES).index(detector)]


def comparison_how_early(
    first: SweepFile, second: SweepFile, *, width: Width = SLIDE[0]
) -> alt.VConcatChart:
    """``how_early`` for both detectors on the sample both read, to message 50 where it is
    capped: each at its reported targets, coloured by detector and dashed by target. One chart,
    for the report and slides, its key a detector per row and a target per column; the page shows
    ``comparison_how_early_panels``."""
    panels = _comparison_how_early(first, second, width, key_columns=len(DASHES))
    return _configure(alt.vconcat(*panels, spacing=8))


def comparison_how_early_panels(
    first: SweepFile, second: SweepFile, *, width: Width = "container"
) -> tuple[alt.LayerChart, alt.LayerChart]:
    """``comparison_how_early``'s two panels as two charts, for the page (``how_early_panels``),
    its key one line per row so it fits a phone."""
    top, bottom = _comparison_how_early(first, second, width, key_columns=1)
    return _configure(top), _configure(bottom)


def _comparison_how_early(
    first: SweepFile, second: SweepFile, width: Width, *, key_columns: int
) -> tuple[alt.LayerChart, alt.LayerChart]:
    lines = comparison_curves(first, second)
    _target_dashes(max(Counter(line.detector for line in lines).values()))
    rank = {}  # each detector's targets take the patterns in order, highest target first
    dashes = []
    for line in lines:
        dashes.append(DASHES[rank.setdefault(line.detector, 0)])
        rank[line.detector] += 1
    return _caught_by_message(
        [
            (f"{DETECTOR_NAMES[line.detector]}, {target_name(line.max_fpr)} target", line.curve)
            for line in lines
        ],
        end=first.grid.max_messages,
        colours=[_detector_colour(line.detector) for line in lines],
        dashes=dashes,
        key_columns=key_columns,
        width=width,
    )


def comparison_review_cost(
    first: SweepFile, second: SweepFile, *, width: Width = "container"
) -> alt.LayerChart:
    """``review_cost`` for both detectors on the sample both read: one line per detector through
    each distinct threshold of its reported configuration, on all test chats. Only the reported
    targets are labelled; the others are in the tooltip and the page's table. A point resting on
    fewer than ``MIN_N`` catches is hollow and its label marked ``UNRELIABLE``, as the page's
    tables grey it.

    On the sample, the false-alarm rate is that of the sampled harmless test conversations, a
    random sample of them, so the cost estimates the same quantity as on the whole split."""
    points = []
    for detector, reported, groups in comparison_thresholds(first, second):
        if detector not in REVIEW_LABELS:
            raise KeyError(f"no label placement for {detector}'s points")
        for targets, row in groups:
            target = f"{' = '.join(target_name(f) for f in targets)} target"
            thin = row.tp < MIN_N
            label = f"{target}{UNRELIABLE if thin else ''}" if reported & set(targets) else ""
            points.append(
                {
                    "id": detector,
                    "detector": DETECTOR_NAMES[detector],
                    "target": target,
                    "label": label,
                    "cost": 1000 * false_alarms(row).value,
                    "caught": 100 * caught(row).value,
                    "catches": row.tp,
                    "thin": thin,
                }
            )
    x, y = _review_axes(points)
    names = list(DETECTOR_NAMES.values())
    colour = alt.Color(
        "detector:N",
        title=None,
        scale=alt.Scale(domain=names, range=[_detector_colour(d) for d in DETECTOR_NAMES]),
        # In the plot's top right, which no point reaches: beside the budget's key above, the
        # two would not fit a phone's width.
        legend=alt.Legend(orient="top-right", symbolType="circle", fillColor="white", padding=4),
    )
    tooltip = [
        alt.Tooltip("detector:N", title="Detector"),
        alt.Tooltip("target:N", title="Target"),
        alt.Tooltip("cost:Q", title="First reviews per 1,000, grooming rare", format=".1f"),
        alt.Tooltip("caught:Q", title="Grooming caught (%)", format=".1f"),
        alt.Tooltip("catches:Q", title="Grooming chats caught"),
    ]
    data = alt.Chart(alt.Data(values=points))
    line = data.mark_line(strokeWidth=2).encode(
        x=x, y=y, color=colour, order=alt.Order("cost:Q"), tooltip=tooltip
    )
    solid = (
        data.transform_filter(~alt.datum.thin)
        .mark_circle(size=90, opacity=1, stroke="white", strokeWidth=2)
        .encode(x="cost:Q", y="caught:Q", color=colour, tooltip=tooltip)
    )
    hollow = (
        data.transform_filter(alt.datum.thin)
        .mark_point(size=90, filled=False, strokeWidth=2, opacity=1)
        .encode(x="cost:Q", y="caught:Q", color=colour, tooltip=tooltip)
    )
    labels = [
        data.transform_filter(alt.datum.id == detector)
        .mark_text(align="left", color=INK, fontSize=FONT - 1, **REVIEW_LABELS[detector])
        .encode(x="cost:Q", y="caught:Q", text="label:N")
        for detector in dict.fromkeys(p["id"] for p in points)
    ]
    return _configure(
        alt.layer(*_review_budget(), line, solid, hollow, *labels).properties(
            width=width, height=SLIDE[1] - 70
        )
    )


# --- TASK-38's breakdown (read through sentinel_breakdown.read_breakdown) ------------------------

WITH_LINE, WITHOUT_LINE = "A harmful-only line", "No harmful-only line"
"""The two groups of AC #2, as the page names them; benign or both-sides overlap counts as
without (decision-135)."""


def band_name(band: LengthBand) -> str:
    """A length band as the page writes it: ``"10–49"``, with an en dash."""
    return band.replace("-", "–")


def recall_by_overlap(
    breakdown: BreakdownFile, *, point: str = HEADLINE, width: Width = "container"
) -> alt.LayerChart:
    """Grooming caught with and without a verbatim harmful-only line, per length band Sentinel
    can flag, on all test chats (AC #2).

    A dumbbell: the claim is the gap within each band, so the two rates of a band share a row,
    joined by a grey line, each labelled with its value on its outer side. The bands control for
    length: chats without such a line are shorter. Wilson 95% intervals are in the tooltip and
    the page's table, which also carries whether recall holds."""
    groups = (WITH_LINE, WITHOUT_LINE)
    rows = {
        f"{band_name(band)} messages": (with_, without)
        for band, (without, with_) in breakdown.recall_at(point, Slice.FULL).by_band.items()
    }
    return _dumbbell(
        rows,
        groups,
        colour=_detector_colour("sentinel"),
        x_title="Grooming caught (%)",
        row_title="Length",
        top=100,
        step=10,  # every 5 crowds "95" into "100"
        decimals=0,
        stacked_legend=True,  # side by side, the two names overflow a phone
        width=width,
    )


def _group_shape(
    groups: Sequence[str], colour: str, *, stacked: bool = False, symbol_size=alt.Undefined
) -> alt.Shape:
    """The groups within one detector, named by marker shape in that detector's colour, with a
    top legend (decision-187). ``stacked`` puts the entries one under another for a phone."""
    return alt.Shape(
        "group:N",
        scale=alt.Scale(domain=list(groups), range=list(GROUP_SHAPES)),
        legend=alt.Legend(
            title=None,
            orient="top",
            labelLimit=0,
            symbolFillColor=colour,
            symbolStrokeColor=colour,
            symbolSize=symbol_size,
            direction="vertical" if stacked else alt.Undefined,
        ),
    )


def _dumbbell(
    rows: Mapping[str, Sequence[Rate]],
    groups: Sequence[str],
    *,
    colour: str,
    x_title: str,
    row_title: str,
    title_rows: bool = False,
    top: int,
    step: int,
    left_room: int = 0,
    stacked_legend: bool = False,
    decimals: int,
    width: Width,
) -> alt.LayerChart:
    """Two rates per row, one per group in ``groups``' marker shapes and in the detector's
    ``colour``, joined by a grey line and labelled on their outer sides; a legend names the
    groups by shape, one per line when ``stacked_legend`` so a phone fits them. ``row_title``
    names the rows in the tooltip, and on the axis too when ``title_rows``, so the rows
    themselves can be short. ``left_room`` pads the axis in pixels, for a label left of a dot
    near 0. Wilson 95% intervals and counts are in the
    tooltip."""
    if len(groups) != len(GROUP_SHAPES):
        raise ValueError(f"a dumbbell draws {len(GROUP_SHAPES)} groups, not {len(groups)}")
    points, spans = [], []
    for row, rates in rows.items():
        pair = [_dot(row, g, r) for g, r in zip(groups, rates, strict=True)]
        low, high = sorted(pair, key=lambda d: d["value"])  # stable: equal rates keep this order
        low["side"], high["side"] = "left", "right"
        for d in pair:
            d["text"] = f"{d['value']:.{decimals}f}%"
        points += pair
        spans.append({"row": row, "low": low["value"], "high": high["value"]})
    y = alt.Y(
        "row:N",
        title=row_title if title_rows else None,
        sort=[s["row"] for s in spans],
        axis=alt.Axis(labelPadding=8),
    )
    x = alt.X(
        "value:Q",
        title=x_title,
        scale=alt.Scale(domain=[0, top], padding=left_room or alt.Undefined),
        axis=alt.Axis(values=list(range(0, top + 1, step))),
    )
    shape = _group_shape(groups, colour, stacked=stacked_legend)
    tooltip = [
        alt.Tooltip("row:N", title=row_title),
        alt.Tooltip("group:N", title="Group"),
        alt.Tooltip("value:Q", title=x_title, format=".1f"),
        alt.Tooltip("interval:N", title="95% interval"),
        alt.Tooltip("counts:N", title="Conversations"),
    ]
    connector = (
        alt.Chart(alt.Data(values=spans))
        .mark_rule(color=REFERENCE, strokeWidth=2)
        .encode(x=alt.X("low:Q", scale=alt.Scale(domain=[0, top])), x2="high:Q", y=y)
    )
    data = alt.Chart(alt.Data(values=points))
    dot = data.mark_point(
        size=110, filled=True, opacity=1, color=colour, stroke="white", strokeWidth=2
    ).encode(x=x, y=y, shape=shape, tooltip=tooltip)
    labels = [
        data.transform_filter(alt.datum.side == side)
        .mark_text(align=align, dx=dx, color=INK, fontSize=FONT - 1)
        .encode(x="value:Q", y=y, text="text:N")
        for side, align, dx in (("left", "right", -10), ("right", "left", 10))
    ]
    return _configure(
        alt.layer(connector, dot, *labels).properties(width=width, height=50 * len(spans) + 20)
    )


def false_alarms_by_author(
    breakdown: BreakdownFile,
    *,
    point: str = HEADLINE,
    slice_: Slice = Slice.FLAGGED,
    width: Width = "container",
) -> alt.LayerChart:
    """False alarms at one setting: on validation, and on test split by whether one of the
    chat's authors also wrote chats on the index side ("known"). Validation holds only new
    authors (decision-72), so its row sits beside test's two groups (AC #3).

    One series, so one hue and no legend: each row is named on the axis and each dot carries its
    rate. Other settings stay in the page's tables, where a reader can compare them row by row."""
    rates = {
        "Validation": breakdown.gap_at(point, slice_).validation,
        "Test, new author": breakdown.rate(
            point, Split.TEST, slice_, False, shares_index_author="no"
        ),
        "Test, known author": breakdown.rate(
            point, Split.TEST, slice_, False, shares_index_author="yes"
        ),
    }
    return _rates_by_row(rates, x_title="Harmless chats flagged (%)", width=width)


PAN_THREE_PLUS, CONDA_MATCHES = "PAN-2012, 3+ authors", "CONDA"  # short: phones fit both
FLAGGABLE_BANDS: tuple[LengthBand, ...] = (LengthBand.MEDIUM, LengthBand.LONG)
"""The length bands skewness can flag (10+ messages), where the two datasets are compared."""


def _pan_harmless_flagged(
    breakdown: BreakdownFile, point: str, count: AuthorCount, band: LengthBand
) -> Rate:
    """PAN-2012's harmless test chats with ``count`` authors in ``band`` flagged at ``point``,
    on the flagged slice: the rate both band dumbbells read."""
    return breakdown.rate(point, Split.TEST, Slice.FLAGGED, False, author_count=count, band=band)


def conda_beside_pan2012_rates(
    breakdown: BreakdownFile, conda: FalseFlagsFile, point: str = HEADLINE
) -> dict[LengthBand, tuple[Rate, Rate]]:
    """Per flaggable length band, PAN-2012's harmless test chats with three or more authors and
    CONDA's matches flagged at ``point``, both on PAN-2012's flagged slice (decision-169).
    CONDA's band counts also hold its few two-player matches, none of them flagged."""
    return {
        band: (
            _pan_harmless_flagged(breakdown, point, AuthorCount.THREE_OR_MORE, band),
            conda.rate(point, Scope.FLAGGED_SLICE, Grouping.BAND, band),
        )
        for band in FLAGGABLE_BANDS
    }


def conda_beside_pan2012(
    breakdown: BreakdownFile,
    conda: FalseFlagsFile,
    *,
    point: str = HEADLINE,
    width: Width = "container",
) -> alt.LayerChart:
    """Harmless chats flagged at one setting, CONDA's matches beside PAN-2012's test chats with
    three or more authors, within each length band Sentinel can flag
    (``conda_beside_pan2012_rates``).

    A dumbbell, like ``recall_by_overlap``: over all lengths the two rates can match only
    because PAN-2012's chats run longer, so the comparison is within each band.
    It reads two result files, so its figure names two sources (decision-172)."""
    rates = conda_beside_pan2012_rates(breakdown, conda, point)
    return _false_alarms_by_band(
        rates, (PAN_THREE_PLUS, CONDA_MATCHES), stacked_legend=True, width=width
    )


TWO_AUTHORS, THREE_PLUS_AUTHORS = "Two authors", "3+ authors"  # short: phones fit both


def false_alarms_by_author_count_rates(
    breakdown: BreakdownFile, point: str = HEADLINE
) -> dict[LengthBand, tuple[Rate, Rate]]:
    """Per flaggable length band, PAN-2012's harmless test chats with three or more authors and
    those between exactly two flagged at ``point``, on the flagged slice. Three or more come
    first, as in ``conda_beside_pan2012_rates``, so that group is the circle in both charts."""
    return {
        band: (
            _pan_harmless_flagged(breakdown, point, AuthorCount.THREE_OR_MORE, band),
            _pan_harmless_flagged(breakdown, point, AuthorCount.TWO, band),
        )
        for band in FLAGGABLE_BANDS
    }


def false_alarms_by_author_count(
    breakdown: BreakdownFile, *, point: str = HEADLINE, width: Width = "container"
) -> alt.LayerChart:
    """Harmless chats flagged at one setting, chats with three or more authors beside two-author
    ones, within each length band Sentinel can flag (``false_alarms_by_author_count_rates``):
    within a band, so the gap is not the longer chats' alone."""
    return _false_alarms_by_band(
        false_alarms_by_author_count_rates(breakdown, point),
        (THREE_PLUS_AUTHORS, TWO_AUTHORS),
        width=width,
    )


def _false_alarms_by_band(
    rates: Mapping[LengthBand, tuple[Rate, Rate]],
    groups: tuple[str, str],
    *,
    stacked_legend: bool = False,
    width: Width,
) -> alt.LayerChart:
    """Sentinel's false-alarm rates for two groups of harmless chats, one row per length band, on
    an axis ending at the 5-point tick above the highest interval."""
    rows = {band_name(band): pair for band, pair in rates.items()}
    highest = max(r.wilson()[1] for pair in rows.values() for r in pair)
    return _dumbbell(
        rows,
        groups,
        colour=_detector_colour("sentinel"),
        x_title="Harmless chats flagged (%)",
        row_title="Messages",
        title_rows=True,
        top=5 * math.ceil(highest * 100 / 5),
        step=5,
        decimals=1,
        left_room=45,  # a rate near 0 is labelled on its left, clear of the row names
        stacked_legend=stacked_legend,
        width=width,
    )


SLANG_NAMES: Mapping[SlangBand, str] = MappingProxyType(
    {
        SlangBand.LOW: f"Under {LOW_BELOW:.0%} slang",
        SlangBand.MIDDLE: f"{LOW_BELOW * 100:.0f}–{HIGH_FROM:.0%} slang",
        SlangBand.HIGH: f"{HIGH_FROM:.0%} or more slang",
    }
)
"""CONDA's slang bands as the page and charts name them; matches with too few labelled words
are left out of both (decision-168)."""


def conda_false_flags_by_slang(
    conda: FalseFlagsFile,
    *,
    point: str = HEADLINE,
    scope: Scope = Scope.FLAGGED_SLICE,
    width: Width = "container",
) -> alt.LayerChart:
    """CONDA's matches flagged at one setting by share of slang words, in the bands' own order
    (low to high), so a trend with slang reads top to bottom. One hue, as above."""
    rates = {
        name: conda.rate(point, scope, Grouping.SLANG, band) for band, name in SLANG_NAMES.items()
    }
    return _rates_by_row(rates, x_title="Game matches flagged (%)", width=width)


def _rates_by_row(rates: Mapping[str, Rate], *, x_title: str, width: Width) -> alt.LayerChart:
    """One rate per row, named on the axis, each a dot on its Wilson 95% interval with its value
    printed past the interval's end; interval and counts in the tooltip."""
    points = [_dot(row, row, rate) for row, rate in rates.items()]
    for p in points:
        p["text"] = f"{p['value']:.1f}%"
    y = alt.Y("row:N", title=None, sort=list(rates), axis=alt.Axis(labelPadding=8))
    # Room on the right for each dot's value, past the end of its interval.
    x = alt.X(
        "value:Q",
        title=x_title,
        scale=alt.Scale(domain=[0, max(p["high"] for p in points) * 1.4], nice=False),
    )
    tooltip = [
        alt.Tooltip("row:N", title="Group"),
        alt.Tooltip("value:Q", title="Rate (%)", format=".1f"),
        alt.Tooltip("interval:N", title="95% interval"),
        alt.Tooltip("counts:N", title="Conversations"),
    ]
    data = alt.Chart(alt.Data(values=points))
    interval = data.mark_rule(color=SERIES[0], strokeWidth=2, strokeCap="round").encode(
        x="low:Q", x2="high:Q", y=y, tooltip=tooltip
    )
    dot = data.mark_circle(
        color=SERIES[0], size=90, opacity=1, stroke="white", strokeWidth=2
    ).encode(x=x, y=y, tooltip=tooltip)
    value = data.mark_text(align="left", dx=8, color=INK, fontSize=FONT).encode(
        x="high:Q", y=y, text="text:N"
    )
    return _configure(
        alt.layer(interval, dot, value).properties(width=width, height=50 * len(points))
    )


def _percent_interval(prefix: str, interval: Interval) -> dict:
    """An interval's estimate and bounds in percent, under ``prefix``, with its text."""
    estimate, low, high = (100 * v for v in (interval.estimate, interval.low, interval.high))
    return {
        prefix: estimate,
        f"{prefix}_low": low,
        f"{prefix}_high": high,
        f"{prefix}_text": f"{estimate:.1f}% [{low:.1f}, {high:.1f}]",
    }


def caught_against_random(
    result: ComparisonUncertainty, *, width: Width = "container"
) -> alt.LayerChart:
    """Grooming caught against harmless chats flagged, for both detectors at both reported
    targets on all test chats of the shared subset, each with its bootstrap 95% interval on both
    axes. Flagging conversations at random catches grooming at the same rate as it flags harmless
    chats: the dashed diagonal, which a detector worth running sits above.

    Two series, Sentinel and d1 in their fixed slots, so a legend; each dot is also labelled with
    its target."""
    by_key = {(p.configuration, p.max_fpr, p.slice, p.estimand): p for p in result.points}
    points = [
        {
            "detector": DETECTOR_NAMES[p.configuration.detector],
            "target": f"{target_name(p.max_fpr)} target",
            **_percent_interval("caught", p.interval),
            **_percent_interval(
                "flagged",
                by_key[
                    p.configuration, p.max_fpr, Slice.FULL, Estimand.FALSE_POSITIVE_RATE
                ].interval,
            ),
        }
        for p in result.points
        if p.slice is Slice.FULL and p.estimand is Estimand.RECALL
    ]
    top = max(p["caught_high"] for p in points) * 1.1
    right = max(p["flagged_high"] for p in points) * 1.15
    order = list(DETECTOR_NAMES.values())
    color = alt.Color(
        "detector:N",
        title=None,
        sort=order,
        scale=alt.Scale(domain=order, range=list(SERIES[:2])),
        legend=alt.Legend(orient="top", symbolType="circle"),
    )
    x = alt.X(
        "flagged:Q",
        title="Harmless chats flagged (%)",
        scale=alt.Scale(domain=[0, right], nice=False),
        axis=alt.Axis(tickCount=6),
    )
    y = alt.Y(
        "caught:Q",
        title="Grooming caught (%)",
        scale=alt.Scale(domain=[0, top], nice=False),
        axis=alt.Axis(tickCount=6),
    )
    tooltip = [
        alt.Tooltip("detector:N", title="Detector"),
        alt.Tooltip("target:N", title="Threshold"),
        alt.Tooltip("caught_text:N", title="Caught (95%)"),
        alt.Tooltip("flagged_text:N", title="Flagged (95%)"),
    ]
    data = alt.Chart(alt.Data(values=points))
    end = min(right, top)  # the diagonal stays inside the plot whichever axis is shorter
    chance = (
        alt.Chart(alt.Data(values=[{"x": 0, "y": 0}, {"x": end, "y": end}]))
        .mark_line(color=REFERENCE, strokeWidth=1.5, strokeDash=[4, 4])
        .encode(x="x:Q", y="y:Q")
    )
    chance_label = (
        alt.Chart(alt.Data(values=[{"x": end, "y": end, "text": "random flagging"}]))
        .mark_text(align="right", baseline="bottom", dx=-4, dy=-4, color=MUTED, fontSize=FONT - 1)
        .encode(x="x:Q", y="y:Q", text="text:N")
    )
    across = data.mark_rule(strokeWidth=2, strokeCap="round").encode(
        x="flagged_low:Q", x2="flagged_high:Q", y="caught:Q", color=color, tooltip=tooltip
    )
    up = data.mark_rule(strokeWidth=2, strokeCap="round").encode(
        x="flagged:Q", y="caught_low:Q", y2="caught_high:Q", color=color, tooltip=tooltip
    )
    dot = data.mark_circle(size=90, opacity=1, stroke="white", strokeWidth=2).encode(
        x=x, y=y, color=color, tooltip=tooltip
    )
    label = data.mark_text(align="left", dx=8, dy=-8, color=INK, fontSize=FONT - 1).encode(
        x="flagged:Q", y="caught:Q", text="target:N"
    )
    return _configure(
        alt.layer(chance, chance_label, across, up, dot, label).properties(
            width=width, height=SLIDE[1] - 80
        )
    )


QUESTION_NAMES = {
    "q01": "A speaker is under 18",
    "q02": "Asks age or location",
    "q03": "Probes supervision",
    "q04": "Mirrors interests",
    "q05": "Gifts or flattery",
    "q06": "Explicit sexual talk",
    "q07": "Steers toward sex",
    "q08": "Moves to another app",
    "q09": "Asks for secrecy",
    "q10": "Secrecy as intimacy",
    "q11": "Asks to be alone",
    "q12": "Proposes meeting",
    "q13": "Contradicts self",
    "q14": "Threatens",
    "q15": "Keeps pressing",
}
"""Short axis names for d1's questions, whose only text in ``grooming_eval.questions``'
``d1_questions.json`` is the full question sent to d1; a test keeps the ids in step."""

QUESTION_GROUPS = {"test-positives": "Grooming", "test-negatives": "Harmless, test"}
"""The question-share file's groups the figure draws, by their names on the chart."""
VALIDATION_GROUP: Final = "validation-negatives"
"""The question-share file's group of harmless chats the thresholds are set on."""
VALIDATION_NAME: Final = "Harmless, validation"
"""That group's name on the chart, where it is drawn as context beside the test groups."""


def _share_dot(row: str, name: str, rate: Rate) -> dict:
    """``_dot`` with the tooltip's text: the share and its counts."""
    d = _dot(row, name, rate)
    d["text"] = f"{d['value']:.1f}% ({d['counts']})"
    return d


def question_yes_share(
    shares: Mapping[str, Mapping[str, Rate]], *, width: Width = "container"
) -> alt.LayerChart:
    """For each of d1's questions, the share of grooming and of harmless test chats on which it
    answers yes (P(yes) of at least 0.5 at some prefix), with Wilson 95% intervals, sorted by the
    gap, grooming minus harmless. The questions that drive alerts are starred. A post-hoc check
    run after the test read (TASK-13): it explains the rule's failure and changes nothing in it.

    A dumbbell, as in ``recall_by_overlap``: the claim is the gap within each question. Both
    test groups are d1's, so both take its colour, grooming the circle and harmless the square
    (decision-187); hollow is left to mean a result to read with caution, as elsewhere.
    A third group, the harmless validation chats the thresholds are set on, is context rather than
    part of the claim, so it is a short grey tick with its own one-entry key, not a third coloured
    series."""
    roles = {q.id: q.role for q in load_questions().questions}
    gaps, points, context = {}, [], []
    for question, by_group in shares.items():
        row = QUESTION_NAMES[question] + (" ★" if roles[question] == "alert-driving" else "")
        pair = [_share_dot(row, name, by_group[group]) for group, name in QUESTION_GROUPS.items()]
        gaps[row] = pair[0]["value"] - pair[1]["value"]
        points += pair
        context.append(_share_dot(row, VALIDATION_NAME, by_group[VALIDATION_GROUP]))
    order = sorted(gaps, key=gaps.__getitem__, reverse=True)
    spans = [
        {"row": d["row"], "low": min(d["value"], e["value"]), "high": max(d["value"], e["value"])}
        for d, e in zip(points[::2], points[1::2], strict=True)
    ]
    groups = list(QUESTION_GROUPS.values())
    y = alt.Y("row:N", title=None, sort=order, axis=alt.Axis(labelPadding=8, labelLimit=0))
    x = alt.X(
        "value:Q",
        title="Answered yes (%)",
        scale=alt.Scale(domain=[0, 100]),
        axis=alt.Axis(titleAnchor="start"),
    )
    colour = _detector_colour("d1")
    # Stacked, so it fits over the narrow plot a phone leaves beside the question names.
    shape = _group_shape(groups, colour, stacked=True, symbol_size=80)
    tooltip = [
        alt.Tooltip("row:N", title="Question"),
        alt.Tooltip("group:N", title="Chats"),
        alt.Tooltip("text:N", title="Yes"),
        alt.Tooltip("interval:N", title="95% interval"),
    ]
    connector = (
        alt.Chart(alt.Data(values=spans))
        .mark_rule(color=REFERENCE, strokeWidth=2)
        .encode(x=alt.X("low:Q", scale=alt.Scale(domain=[0, 100])), x2="high:Q", y=y)
    )
    data = alt.Chart(alt.Data(values=points))
    interval = data.mark_rule(color=colour, strokeWidth=2, strokeCap="round").encode(
        x="low:Q", x2="high:Q", y=y, tooltip=tooltip
    )
    # Smaller than _dumbbell's dots, for rows a third as tall, so a thinner ring leaves the fill
    # its share of the mark.
    dot = data.mark_point(
        size=80, filled=True, opacity=1, color=colour, stroke="white", strokeWidth=1.5
    ).encode(x=x, y=y, shape=shape, tooltip=tooltip)
    validation = (
        alt.Chart(alt.Data(values=context))
        .mark_tick(thickness=2, size=14)
        .encode(
            x="value:Q",
            y=y,
            color=alt.Color(
                "group:N",
                title=None,
                scale=alt.Scale(domain=[VALIDATION_NAME], range=[MUTED]),
                legend=alt.Legend(
                    orient="bottom",  # below the axis: beside the other key it overflows a phone
                    symbolType="M0,-1L0,1",  # a vertical stroke, like the tick
                    symbolStrokeColor=MUTED,
                    symbolStrokeWidth=2,
                    symbolSize=120,
                ),
            ),
            tooltip=tooltip,
        )
    )
    return _configure(
        alt.layer(connector, interval, validation, dot).properties(
            width=width, height=24 * len(order)
        )
    )


SHORT_SLICE_NAMES = {Slice.FULL: "all chats", Slice.FLAGGED: "longer chats"}
"""Slice names short enough to sit above an interval on a phone; "longer chats" is the flagged
slice (at least 6 messages, at least two authors), which the page's tables name in full."""

SENTINEL_AHEAD = {Outcome.CAUGHT: 1, Outcome.FALSE_FLAG: -1, Outcome.FIRST_FLAG: -1}
"""The sign that turns an outcome's Sentinel-minus-d1 difference into Sentinel's lead: catching
more grooming is a lead, and so are flagging fewer harmless chats and flagging sooner."""

LEAD_TEXT = {
    Outcome.CAUGHT: "catches {:.1f} points more grooming",
    Outcome.FALSE_FLAG: "flags {:.1f} points fewer harmless chats",
    Outcome.FIRST_FLAG: "flags {:.1f} messages sooner",
}


def _lead_row(
    outcome: Outcome, where: str, interval: Interval, *, scale: float = 1.0, floor: bool = False
) -> dict:
    """One plotted difference as a lead: right of zero Sentinel comes out ahead, left d1, so
    every row reads the same way whatever its outcome. The row names the leader in words, and
    the tooltip keeps the difference as tested (Sentinel minus d1) for checking against the
    page's table."""
    sign = SENTINEL_AHEAD[outcome]
    estimate, low, high = (scale * v for v in (interval.estimate, interval.low, interval.high))
    lead, ends = sign * estimate, sorted((sign * low, sign * high))
    leader = DETECTOR_NAMES["sentinel" if lead > 0 else "d1"]
    text = f"{leader} {LEAD_TEXT[outcome].format(abs(lead))}"
    if floor:
        text = f"d1 held to message {SENTINEL_FLOOR}: still {abs(lead):.1f} messages sooner"
    return {
        "row": f"{text}\n{where}",  # two lines, so the longest name fits a phone
        "leader": leader,
        "kind": "sensitivity" if floor else "test",
        "value": lead,
        "low": ends[0],
        "high": ends[1],
        "tested": f"{estimate:+.1f} [{low:+.1f}, {high:+.1f}] ({interval.level:.2%})",
    }


def _first_flag_slices(result: ComparisonUncertainty) -> list[tuple[str, PairedTest]]:
    """The first-flag tests to draw, each with its name: one, as "both slices", when the two
    slices' tests run over the same shared catches and agree, as on PAN-2012; else both."""
    tests = {t.slice: t for t in result.tests if t.outcome is Outcome.FIRST_FLAG}
    full, flagged = tests[Slice.FULL], tests[Slice.FLAGGED]
    if (full.both_caught, full.difference) == (flagged.both_caught, flagged.difference):
        return [("both slices", full)]
    return [(SHORT_SLICE_NAMES[s], t) for s, t in tests.items()]


def paired_differences(
    result: ComparisonUncertainty, *, width: Width = "container"
) -> alt.VConcatChart:
    """The paired tests at the 5% target as leads: how far ahead Sentinel (right of zero) or
    d1 (left) comes out on each, with its Bonferroni interval and a tick at zero on each row.
    Rates are in percentage points and the first flag in messages, so they take two panels,
    not two axes. Grooming caught comes first: it is the comparison's headline. The first-flag
    panel adds decision-166's sensitivity, d1's earlier flags moved up to Sentinel's floor, as
    a hollow dot with its 95% interval.

    Each dot takes the colour of the detector that comes out ahead, Sentinel and d1 in their
    fixed slots, with a legend; the row's text names the leader too, so colour is never the
    only cue. A test that did not run (decision-158) has no row, and a panel left with none is
    dropped; the page's table says which."""
    order = (Outcome.CAUGHT, Outcome.FALSE_FLAG)
    rates = [
        _lead_row(t.outcome, SHORT_SLICE_NAMES[t.slice], t.difference, scale=100)
        for outcome in order
        for t in result.tests
        if t.outcome is outcome and t.difference is not None
    ]
    first = [
        row
        for where, t in _first_flag_slices(result)
        if t.difference is not None
        for row in (
            _lead_row(Outcome.FIRST_FLAG, where, t.difference),
            _lead_row(Outcome.FIRST_FLAG, where, t.floor_adjusted, floor=True),
        )
    ]
    panels = [
        _lead_panel(rows, unit, width)
        for rows, unit in ((rates, "percentage points"), (first, "messages"))
        if rows
    ]
    if not panels:
        raise ValueError("no paired test ran: nothing to draw")
    return _configure(alt.vconcat(*panels, spacing=16))


def _lead_panel(points: list[dict], unit: str, width: Width) -> alt.LayerChart:
    """One panel of ``paired_differences``. Each row is named above its interval rather than on
    a y axis, so the plot keeps the full width on a phone; zero is a tick on each row rather than
    a full-height rule that would cross the names; the axis title says which side is whose."""
    low = min(0, *(p["low"] for p in points))
    high = max(0, *(p["high"] for p in points))
    pad = 0.05 * (high - low)
    x = alt.X(
        "value:Q",
        title=["← d1 ahead · Sentinel ahead →", unit],
        scale=alt.Scale(domain=[low - pad, high + pad]),
        axis=alt.Axis(labelExpr="abs(datum.value)"),  # a lead has a size; its side says whose
    )
    y = alt.Y("row:N", title=None, sort=[p["row"] for p in points], axis=None)
    leaders = list(DETECTOR_NAMES.values())
    color = alt.Color(
        "leader:N",
        title="Ahead",
        sort=leaders,
        scale=alt.Scale(domain=leaders, range=list(SERIES[:2])),
        legend=alt.Legend(orient="top", symbolType="circle"),
    )
    fill = alt.condition(alt.datum.kind == "test", color, alt.value("white"))
    tooltip = [
        alt.Tooltip("row:N", title="Result"),
        alt.Tooltip("tested:N", title="Sentinel minus d1, as tested"),
    ]
    data = alt.Chart(alt.Data(values=points))
    zero = data.mark_tick(color=REFERENCE, thickness=1.5, size=20).encode(x=alt.datum(0), y=y)
    interval = data.mark_rule(strokeWidth=2, strokeCap="round").encode(
        x="low:Q", x2="high:Q", y=y, color=color, tooltip=tooltip
    )
    dot = data.mark_circle(size=80, opacity=1, strokeWidth=2).encode(
        x=x, y=y, stroke=color, fill=fill, tooltip=tooltip
    )
    name = data.mark_text(
        # Vega grows extra lines downward from the baseline: lift the block by one line.
        align="left",
        baseline="bottom",
        dy=-8 - 15,
        lineHeight=15,
        fontSize=FONT - 1,
        lineBreak="\n",
    ).encode(
        x=alt.value(0),
        y=y,
        text="row:N",
        color=alt.condition(alt.datum.kind == "test", alt.value(INK), alt.value(MUTED)),
    )
    return alt.layer(zero, interval, dot, name).properties(width=width, height=64 * len(points))


CHANCE = "Chance"  # short, so a phone fits the key; the caption says what chance is


def first_flag_placement(result: PlacementFile, *, width: Width = "container") -> alt.LayerChart:
    """Of the grooming chats each detector catches on the shared subset, the share first flagged
    at or after the first line PAN-2012 marks as suspicious, against the share a flag placed at
    random among the messages the detector can flag would give (decision-174), on all chats.

    A dumbbell per detector and target: the share in the detector's slot with its Wilson 95%
    interval, chance as a grey dot, joined by a grey line, so the gap to chance is what the eye
    reads. Each share is read against its own chance, which differs by detector because Sentinel
    cannot flag before message 10. Rows the page greys (``Rate.reliable``) are left out; the
    tooltip gives the counts and author groups. Not ``_dumbbell``: one end of each pair is a
    plain number with no interval, in a third, grey slot."""
    rows = [
        r
        for r in result.rows
        if r.evaluation == COMPARISON and r.slice is Slice.FULL and r.share_rate.reliable
    ]
    if not rows:
        raise ValueError("first_flag_placement: no reliable comparison row, nothing to draw")
    shares, chances, spans = [], [], []
    for r in rows:
        detector, target = DETECTOR_NAMES[r.configuration.detector], target_name(r.max_fpr)
        row = f"{detector}\n{target} target"  # two lines on the axis, so a phone keeps room
        context = {
            "label": f"{detector}, {target} target",
            "groups": f"{r.placement.n_groups_measured:,}",
        }
        share = _dot(row, detector, r.share_rate) | context
        chance = {"row": row, "group": CHANCE, "value": 100 * r.placement.baseline} | context
        pair = [share, chance]
        low, high = sorted(pair, key=lambda d: d["value"])  # stable: a tie keeps share left
        low["side"], high["side"] = "left", "right"
        for d in pair:
            d["text"] = f"{d['value']:.0f}%"
        shares.append(share)
        chances.append(chance)
        spans.append({"row": row, "low": low["value"], "high": high["value"]})
    order = [s["row"] for s in spans]
    groups = [*DETECTOR_NAMES.values(), CHANCE]
    # Vega draws a label split into a list on several lines.
    axis = alt.Axis(labelPadding=8, labelLimit=0, labelExpr="split(datum.label, '\\n')")
    y = alt.Y("row:N", title=None, sort=order, axis=axis)
    x = alt.X(
        "value:Q",
        title=["Caught chats first flagged at or after", "the first marked line (%)"],
        scale=alt.Scale(domain=[0, 100]),
        axis=alt.Axis(values=list(range(0, 101, 20))),
    )
    color = alt.Color(
        "group:N",
        scale=alt.Scale(domain=groups, range=[*SERIES[: len(DETECTOR_NAMES)], REFERENCE]),
        legend=alt.Legend(title=None, orient="top", symbolType="circle", labelLimit=0),
    )
    tooltip = [
        alt.Tooltip("label:N", title="Detector"),
        alt.Tooltip("group:N", title="Point"),
        alt.Tooltip("value:Q", title="At or after (%)", format=".1f"),
        alt.Tooltip("interval:N", title="95% interval"),
        alt.Tooltip("counts:N", title="Chats measured"),
        alt.Tooltip("groups:N", title="Author groups"),
    ]
    points = shares + chances
    data = alt.Chart(alt.Data(values=points))
    connector = (
        alt.Chart(alt.Data(values=spans))
        .mark_rule(color=REFERENCE, strokeWidth=2)
        .encode(x=alt.X("low:Q", scale=alt.Scale(domain=[0, 100])), x2="high:Q", y=y)
    )
    interval = (
        (alt.Chart(alt.Data(values=shares)))
        .mark_rule(strokeWidth=2, strokeCap="round")
        .encode(x="low:Q", x2="high:Q", y=y, color=color, tooltip=tooltip)
    )
    dot = data.mark_circle(size=110, opacity=1, stroke="white", strokeWidth=2).encode(
        x=x, y=y, color=color, tooltip=tooltip
    )
    labels = [
        data.transform_filter(alt.datum.side == side)
        .mark_text(align=align, dx=dx, dy=-12, color=INK, fontSize=FONT - 1)
        .encode(x="value:Q", y=y, text="text:N")
        for side, align, dx in (("left", "right", -2), ("right", "left", 2))
    ]
    return _configure(
        alt.layer(connector, interval, dot, *labels).properties(
            width=width, height=60 * len(spans) + 20
        )
    )


def _dot(row: str, group: str, rate: Rate) -> dict:
    """A plotted rate in percent, with its Wilson 95% interval and counts for the tooltip."""
    if not rate.n:
        raise ValueError(f"no conversations behind {row!r}, {group!r}: nothing to plot")
    low, high = rate.wilson()
    return {
        "row": row,
        "group": group,
        "value": 100 * rate.value,
        "low": 100 * low,
        "high": 100 * high,
        "counts": rate.counts(),
        "interval": rate.interval(),
    }


@dataclass(frozen=True, slots=True)
class Source:
    """A committed result a figure is drawn from (a path relative to the repository root) and
    the reader that loads it."""

    path: str
    read: Callable[[Path], Any]


@dataclass(frozen=True, slots=True, kw_only=True)
class Figure:
    """A figure the report may cite: the committed results it is drawn from, and the function
    that draws them at a keyword ``width``. Each figure names its own sources, so a figure drawn
    from a new result file (d1's, say) needs only a new entry, and one that sets two results side
    by side names both. Sources reach ``draw`` by position: the test that draws every figure
    catches a wrong count or type. Two sources of one type cannot be told apart by position, so
    such a figure names each result from its own contents (``pairing.by_detector``), and a test
    draws it with those sources in every order and requires the same chart (decision-182)."""

    sources: tuple[Source, ...]
    draw: Callable[..., alt.TopLevelMixin]
    """Called with each source's loaded result, in the sources' order, and a keyword ``width``."""

    def __post_init__(self) -> None:
        if not self.sources:
            raise ValueError("a figure is drawn from at least one committed result")

    def chart(self, root: Path, *, width: Width) -> alt.TopLevelMixin:
        """The figure drawn from each source under ``root``, at ``width``."""
        return self.draw(*(s.read(root / s.path) for s in self.sources), width=width)


SWEEP = Source(f"results/{SWEEP_FILE}", read_sweep)
SUBSET_SWEEP = Source(f"results/{SOURCES['sentinel']}", read_sweep)
D1_SWEEP = Source(f"results/{SOURCES['d1']}", read_sweep)
BREAKDOWN = Source(f"results/{BREAKDOWN_FILE}", read_breakdown)
UNCERTAINTY = Source(f"results/{UNCERTAINTY_FILE.name}", read_uncertainty)
QUESTION_SHARE = Source(f"results/{QUESTION_SHARE_FILE.name}", read_question_share)
CONDA_FALSE_FLAGS = Source(f"results/{CONDA_FILE}", read_false_flags)
PLACEMENT = Source(f"results/{PLACEMENT_FILE.name}", read_placement)

FIGURES: Mapping[str, Figure] = MappingProxyType(
    {
        "sentinel-how-early": Figure(sources=(SWEEP,), draw=how_early),
        "sentinel-review-cost": Figure(sources=(SWEEP,), draw=review_cost),
        "sentinel-recall-by-overlap": Figure(sources=(BREAKDOWN,), draw=recall_by_overlap),
        "sentinel-false-alarms-by-author-count": Figure(
            sources=(BREAKDOWN,), draw=false_alarms_by_author_count
        ),
        "sentinel-false-alarms-by-author": Figure(
            sources=(BREAKDOWN,), draw=false_alarms_by_author
        ),
        "comparison-how-early": Figure(sources=(SUBSET_SWEEP, D1_SWEEP), draw=comparison_how_early),
        "comparison-review-cost": Figure(
            sources=(SUBSET_SWEEP, D1_SWEEP), draw=comparison_review_cost
        ),
        "comparison-caught-against-random": Figure(
            sources=(UNCERTAINTY,), draw=caught_against_random
        ),
        "d1-question-yes-share": Figure(sources=(QUESTION_SHARE,), draw=question_yes_share),
        "comparison-paired-differences": Figure(sources=(UNCERTAINTY,), draw=paired_differences),
        "comparison-first-flag-placement": Figure(sources=(PLACEMENT,), draw=first_flag_placement),
        "sentinel-conda-beside-pan2012": Figure(
            sources=(BREAKDOWN, CONDA_FALSE_FLAGS), draw=conda_beside_pan2012
        ),
        "sentinel-conda-by-slang": Figure(
            sources=(CONDA_FALSE_FLAGS,), draw=conda_false_flags_by_slang
        ),
    }
)
"""Each figure the report may cite, by the file name it is written under (without extension)."""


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
