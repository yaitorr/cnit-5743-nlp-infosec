"""The report's explanatory diagrams, drawn as plain SVG from committed results and code constants.

The report's data figures are Altair charts (``grooming_eval.figures``). These two are not charts
of results: one shows where each PAN-2012 conversation goes, the other how a detector reads a
conversation message by message. Boxes and arrows do not fit a chart grammar, so they are drawn
here as SVG text, which is repeatable byte for byte and diffs like code (decision-145). Every
count and target is read from a committed results file, and every marked message from the constant
that defines it, so a diagram cannot drift from what it explains. Nothing here reads chats.

``scripts/build_diagrams.py`` writes each diagram in ``DIAGRAMS`` as SVG (committed, under
``report/diagrams/``) and PNG; the Pages workflow publishes both with the results site. Colours
come from ``grooming_eval.palette``. Layout is in fixed pixels for Helvetica or Arial at the sizes
given; a much longer label needs its box widened by hand.
"""

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple, Self
from xml.sax.saxutils import escape, quoteattr

from grooming_eval.data.eval_subset import PREFIX_CAP, SUBSET_VERSION, Group
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import EARLY_ANCHOR, read_sweep
from grooming_eval.metrics.latency import p_from_anchor, speed
from grooming_eval.palette import (
    ARROW,
    BORDER,
    GRID,
    INK,
    MUTED,
    PLANE,
    REFERENCE,
    SERIES,
    SURFACE,
)
from grooming_eval.report import target_name
from grooming_eval.sentinel_run import SWEEP_FILE

STRUCTURE = "results/pan2012_structure.json"
SUBSET_COUNTS = "results/pan2012_eval_subset_counts.json"
SWEEP = f"results/{SWEEP_FILE}"

SENTINEL, D1 = ("Sentinel", SERIES[0]), ("d1", SERIES[1])
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"
CHIP_CHAR_WIDTH = 7.6
"""Width in pixels of one character of a 12-pixel medium-weight chip label, rounded up."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DataFlowCounts:
    """What the data-flow diagram shows: conversations unless named otherwise."""

    train: int
    train_grooming: int
    train_harmless: int
    test: int
    test_grooming: int
    test_predators: int
    predators_in_both: int
    carve_out_share: float
    index_side: tuple[int, int]
    """(harmless, grooming) on the index side, before the leakage drop."""
    validation: tuple[int, int]
    """(harmless, grooming) in the validation carve-out."""
    largest_harmless_group: int
    min_length: int
    """Fewest messages a chat must have to be dropped for overlapping test (decision-73)."""
    dropped: int
    """Index-side chats of ``min_length`` or more messages equal to, containing or contained in a
    test chat."""
    short_repeats: int
    """Shorter index-side chats that exactly repeat a test chat: counted, kept (decision-81)."""
    reported_targets: tuple[float, ...]
    """The target false-positive rates of the reported points, in the sweep's order."""
    planned_harmless: int
    """The subset's planned harmless chats per side, test and validation alike (decision-77)."""
    planned_grooming: int

    @classmethod
    def from_results(cls, root: Path) -> Self:
        """Read the counts from the committed results under ``root``.

        Raises ``ValueError`` if the files disagree: a subset counts file for another subset
        version or prefix cap than the code's, or whose populations are not the carve-out's and
        the test split's (a file left stale by a new carve-out); a sweep with no leakage drop; or
        test and validation planned at different sizes. A file missing a key read here raises
        ``ValueError`` too.
        """
        try:
            return cls._from_results(root)
        except (KeyError, TypeError) as error:
            raise ValueError(f"a results file lacks what the diagram needs: {error!r}") from error

    @classmethod
    def _from_results(cls, root: Path) -> Self:
        structure = json.loads((root / STRUCTURE).read_text("utf-8"))
        subset = json.loads((root / SUBSET_COUNTS).read_text("utf-8"))
        meta = read_sweep(root / SWEEP).meta
        carve_out, leakage = meta.carve_out, meta.leakage
        train, test = structure["train"], structure["test"]

        if (subset["subset_version"], subset["prefix_cap"]) != (SUBSET_VERSION, PREFIX_CAP):
            raise ValueError(
                f"{SUBSET_COUNTS} is for {subset['subset_version']!r} at {subset['prefix_cap']}, "
                f"not {SUBSET_VERSION!r} at {PREFIX_CAP}: a stale counts file"
            )
        groups = subset["groups"]

        def size(group: Group, which: str) -> int:
            return groups[group][which]["full"]["conversations"]

        expected = {
            Group.TEST_POSITIVES: test["positive_conversations"],
            Group.TEST_NEGATIVES: test["negative_conversations"],
            Group.VALIDATION_NEGATIVES: carve_out.n_validation[0],
        }
        for group, population in expected.items():
            if size(group, "population") != population:
                raise ValueError(
                    f"{SUBSET_COUNTS} counts {size(group, 'population')} {group} conversations "
                    f"where {STRUCTURE} and {SWEEP} give {population}: a stale counts file"
                )
        if size(Group.TEST_NEGATIVES, "target") != size(Group.VALIDATION_NEGATIVES, "target"):
            raise ValueError(f"{SUBSET_COUNTS} plans test and validation at different sizes")
        if leakage is None:
            raise ValueError(f"{SWEEP} records no leakage drop, which Sentinel's index needs")

        return cls(
            train=train["conversations"],
            train_grooming=train["positive_conversations"],
            train_harmless=train["negative_conversations"],
            test=test["conversations"],
            test_grooming=test["positive_conversations"],
            test_predators=test["predator_ids_listed"],
            predators_in_both=structure["predator_ids_shared_between_train_and_test"],
            carve_out_share=carve_out.share,
            index_side=carve_out.n_index_side,
            validation=carve_out.n_validation,
            largest_harmless_group=carve_out.largest_group[0],
            min_length=leakage.min_length,
            dropped=sum(map(sum, (leakage.n_equal, leakage.n_containing, leakage.n_contained))),
            short_repeats=sum(leakage.n_short_equal),
            reported_targets=tuple(point.max_fpr for point in meta.reported),
            planned_harmless=size(Group.TEST_NEGATIVES, "target"),
            planned_grooming=size(Group.TEST_POSITIVES, "target"),
        )


def credit(k: int, anchor: int) -> float:
    """The credit latency-weighted F1 gives one catch at message ``k``: 1 at message 1 and one half
    at ``anchor``. The metric's speed factor is the median of this over all catches."""
    return speed([k], p=p_from_anchor(anchor))


# --- SVG primitives -------------------------------------------------------------------------------


class Line(NamedTuple):
    """One line of a text block."""

    text: str
    size: int = 13
    fill: str = MUTED
    weight: int = 400


def _title(text: str) -> Line:
    return Line(text, 15, INK, 700)


def _text(
    x: float,
    y: float,
    text: str,
    *,
    size: int = 14,
    fill: str = INK,
    weight: int = 400,
    anchor: str = "start",
    extra: str = "",
) -> str:
    """One ``<text>``; ``extra`` is markup appended after the escaped ``text``, such as a
    ``<tspan>`` that follows it on the same line."""
    return (
        f'<text x="{x:g}" y="{y:g}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}{extra}</text>'
    )


def _lines(x: float, y: float, lines: Iterable[Line], *, gap: float = 19) -> str:
    return "".join(
        _text(x, y + i * gap, line.text, size=line.size, fill=line.fill, weight=line.weight)
        for i, line in enumerate(lines)
    )


def _box(x: float, y: float, w: float, h: float, *, fill: str = PLANE, stroke: str = BORDER) -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="8" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1"/>'
    )


def _chips(x: float, y: float, detectors: Iterable[tuple[str, str]]) -> str:
    """Detector chips: a coloured dot for identity, the name beside it in ink."""
    out = []
    for name, colour in detectors:
        w = round(28 + CHIP_CHAR_WIDTH * len(name))
        out.append(
            f'<rect x="{x:g}" y="{y - 13:g}" width="{w}" height="20" rx="10" fill="{SURFACE}" '
            f'stroke="{BORDER}"/><circle cx="{x + 11:g}" cy="{y - 3:g}" r="4.5" fill="{colour}"/>'
            + _text(x + 21, y + 1.5, name, size=12, weight=500)
        )
        x += w + 6
    return "".join(out)


CARD_HEIGHT, CARD_PAD = 96, 16


def _card(
    x: float,
    y: float,
    w: float,
    title: str,
    notes: Iterable[str],
    detectors: Iterable[tuple[str, str]],
    *,
    fill: str = PLANE,
) -> str:
    """A box with a title, up to two lines of notes and the chips of the detectors that use it."""
    return (
        _box(x, y, w, CARD_HEIGHT, fill=fill)
        + _lines(x + CARD_PAD, y + 28, [_title(title), *map(Line, notes)])
        + _chips(x + CARD_PAD, y + 84, detectors)
    )


def _arrow(points: Iterable[tuple[float, float]], *, head: bool = True) -> str:
    d = "M" + " L".join(f"{px:g},{py:g}" for px, py in points)
    marker = ' marker-end="url(#head)"' if head else ""
    return (
        f'<path d="{d}" fill="none" stroke="{ARROW}" stroke-width="1.5" '
        f'stroke-linejoin="round"{marker}/>'
    )


def _rule(x1: float, y1: float, x2: float, y2: float, *, stroke: str = REFERENCE) -> str:
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}"/>'


_DEFS = (
    '<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
    f'markerHeight="7" orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="{ARROW}"/>'
    "</marker></defs>"
)


def _document(width: int, height: int, title: str, body: Iterable[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label={quoteattr(title)}>'
        f"<title>{escape(title)}</title>{_DEFS}"
        f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>{"".join(body)}</svg>\n'
    )


# --- 1. Where each conversation goes --------------------------------------------------------------

DATA_FLOW_TITLE = "Where each PAN-2012 conversation goes: build, tune, measure"


def data_flow(counts: DataFlowCounts) -> str:
    """Train splits into the index side and validation by author group; the index side, less the
    chats that overlap test, becomes Sentinel's index; validation sets every threshold; test is
    where results are measured, whole for Sentinel and as the shared subset for both detectors."""
    width, height = 1200, 690
    build, tune, measure, column = 40, 410, 830, 330  # column left edges and width
    halves, upper, lower = 186, 318, 452  # row tops: train's halves, Sentinel's row, shared row
    body: list[str] = []

    for x, n, head, sub in (
        (build, "1", "Build", "what a detector learns from"),
        (tune, "2", "Tune", "where every threshold is chosen"),
        (measure, "3", "Measure", "where results are reported"),
    ):
        body.append(
            f'<circle cx="{x + 12}" cy="34" r="12" fill="{INK}"/>'
            + _text(x + 12, 39, n, size=13, fill=SURFACE, weight=700, anchor="middle")
            + _text(x + 32, 39, head, size=18, weight=700)
            + _text(x + 32, 60, sub, size=13, fill=MUTED)
        )
    # Train (build, tune) on the left of this line, test (measure) on the right.
    separator = (tune + column + measure) / 2
    body.append(_rule(separator, 88, separator, 600))

    # The two splits, each a label with its counts following on the same line.
    for x, w, name, total, grooming, note in (
        (
            build,
            tune + column - build,
            "PAN-2012 train",
            counts.train,
            counts.train_grooming,
            "split by author group, so no author is on both the index side and validation",
        ),
        (
            measure,
            column,
            "PAN-2012 test",
            counts.test,
            counts.test_grooming,
            "never used to tune; used only to drop leaked chats",
        ),
    ):
        body.append(_box(x, 88, w, 52, fill=SURFACE, stroke=MUTED))
        body.append(
            _text(
                x + 16,
                112,
                name,
                size=15,
                weight=700,
                extra=f'<tspan dx="10" font-size="14" font-weight="400">{total:,} chats · '
                f"{grooming:,} grooming</tspan>",
            )
            + _text(x + 16, 131, note, size=13, fill=MUTED)
        )
    body.append(
        _lines(
            measure + 16,
            214,
            map(
                Line,
                (
                    f"{counts.test_grooming / counts.test:.1%} of test chats are grooming.",
                    f"Test is PAN-2012's own split: {counts.predators_in_both} of its "
                    f"{counts.test_predators}",
                    "predators also appear in train.",
                ),
            ),
        )
    )

    # Train's two halves.
    for x, share, name, (harmless, grooming) in (
        (build, 1 - counts.carve_out_share, "Index side", counts.index_side),
        (tune, counts.carve_out_share, "Validation", counts.validation),
    ):
        body.append(_arrow([(x + column / 2, 140), (x + column / 2, halves - 2)]))
        body.append(
            _text(
                x + column / 2 + 78,
                168,
                f"{share:.0%} of author groups",
                size=12,
                fill=MUTED,
                anchor="middle",
            )
        )
        body.append(_box(x, halves, column, 66))
        body.append(
            _lines(
                x + 16,
                halves + 26,
                [
                    _title(name),
                    Line(f"{harmless:,} harmless · {grooming:,} grooming", 14, INK),
                ],
                gap=21,
            )
        )

    # Build: Sentinel's index, and nothing for d1.
    body.append(_arrow([(build + column / 2, halves + 66), (build + column / 2, upper - 2)]))
    body.append(
        _lines(
            build + column / 2 + 12,
            halves + 92,
            (
                Line(f"drop {counts.dropped} chats of {counts.min_length}+ messages that", 12),
                Line("repeat, contain or sit inside a test", 12),
                Line(f"chat; {counts.short_repeats:,} shorter repeats kept", 12),
            ),
            gap=15,
        )
    )
    body.append(
        _card(
            build,
            upper,
            column,
            "Sentinel's index",
            ["grooming and harmless messages,", "embedded once and stored"],
            [SENTINEL],
        )
    )
    body.append(
        _card(
            build,
            lower,
            column,
            "Nothing to build",
            ["d1 is used as released: it answers", "fixed questions, not trained on our data"],
            [D1],
            fill=SURFACE,
        )
    )

    # Tune: validation fans into the two thresholds from a left-hand spine, so nothing crosses.
    spine = tune + 18
    body.append(_arrow([(spine, halves + 66), (spine, lower + CARD_HEIGHT / 2)], head=False))
    targets = ", ".join(map(target_name, counts.reported_targets))
    for row, name, notes, detectors in (
        (
            upper,
            "Full-split threshold",
            [
                f"from all {counts.validation[0]:,} harmless chats",
                f"one per reported target: {targets}",
            ],
            [SENTINEL],
        ),
        (
            lower,
            "Comparison threshold",
            [
                f"from a planned {counts.planned_harmless:,} harmless chats,",
                f"each read up to message {PREFIX_CAP}",
            ],
            [SENTINEL, D1],
        ),
    ):
        body.append(_arrow([(spine, row + CARD_HEIGHT / 2), (spine + 22, row + CARD_HEIGHT / 2)]))
        body.append(_card(spine + 24, row, tune + column - spine - 24, name, notes, detectors))

    # Measure: test feeds both result sets from a right-hand spine.
    right_spine = measure + column + 22
    body.append(
        _arrow(
            [(measure + column, 114), (right_spine, 114), (right_spine, lower + CARD_HEIGHT / 2)],
            head=False,
        )
    )
    for row, name, notes, detectors in (
        (
            upper,
            "Full test split",
            [
                f"all {counts.test:,} chats, read to the end",
                "(too slow for d1, read on the subset)",
            ],
            [SENTINEL],
        ),
        (
            lower,
            "Shared subset",
            [
                f"planned: {counts.planned_grooming:,} grooming"
                f" + {counts.planned_harmless:,} harmless,",
                f"each read up to message {PREFIX_CAP}",
            ],
            [SENTINEL, D1],
        ),
    ):
        body.append(
            _arrow(
                [
                    (right_spine, row + CARD_HEIGHT / 2),
                    (measure + column + 2, row + CARD_HEIGHT / 2),
                ]
            )
        )
        body.append(_card(measure, row, column, name, notes, detectors))

    # Thresholds cross from tune to measure unchanged.
    for row in (upper, lower):
        mid = row + CARD_HEIGHT / 2
        body.append(_arrow([(tune + column + 4, mid), (measure - 4, mid)]))
        body.append(
            f'<rect x="{separator - 36:g}" y="{mid - 40:g}" width="72" height="34" '
            f'fill="{SURFACE}"/>'
        )
        body.append(_text(separator, mid - 26, "applied", size=12, fill=MUTED, anchor="middle"))
        body.append(_text(separator, mid - 11, "unchanged", size=12, fill=MUTED, anchor="middle"))

    # Key and footnotes.
    body.append(_chips(build, 620, [SENTINEL, D1]))
    body.append(_text(build + 150, 621, "which detector uses each box", size=13, fill=MUTED))
    share = f"Validation holds {counts.validation[0] / counts.train_harmless:.1%} of train's "
    share += f"harmless chats, not {counts.carve_out_share:.0%}: the split is by author group"
    if counts.largest_harmless_group > counts.validation[0]:  # too big for validation to hold
        share += (
            f", and one harmless group of {counts.largest_harmless_group:,} chats stayed "
            "whole on the index side"
        )
    body.append(
        _lines(
            build,
            654,
            [
                Line(share + ".", 12),
                Line(
                    f"Counts from {STRUCTURE}, the carve-out and leakage counts in {SWEEP}, "
                    f"and {SUBSET_COUNTS}.",
                    12,
                ),
            ],
            gap=18,
        )
    )
    return _document(width, height, DATA_FLOW_TITLE, body)


# --- 2. How a conversation is read ----------------------------------------------------------------

PROTOCOL_TITLE = "Reading a conversation message by message"
EXAMPLE_FLAG = 12
"""The example first flag: after Sentinel's first score and before the early anchor."""
SHOWN = 60
"""Messages drawn on the axis: past the subset's cap, so the cap shows as an edge."""


def protocol() -> str:
    """Top: the credit a catch earns at each message, half at the early anchor. Bottom: which
    messages each detector scores, Sentinel's skewness from its minimum and d1 up to the subset's
    cap. Raises ``ValueError`` if the constants no longer fit the layout."""
    if not DEFAULT_MIN_SIZE_OF_SCORES <= EXAMPLE_FLAG < EARLY_ANCHOR < PREFIX_CAP < SHOWN:
        raise ValueError(
            f"the protocol diagram needs Sentinel's minimum ({DEFAULT_MIN_SIZE_OF_SCORES}) <= the "
            f"example ({EXAMPLE_FLAG}) < the early anchor ({EARLY_ANCHOR}) < the cap "
            f"({PREFIX_CAP}) < the messages shown ({SHOWN})"
        )
    width, height = 1200, 610
    left, right = 210, 1150
    step = (right - left) / SHOWN
    top, bottom = 110, 300  # credit panel
    lanes_top, lanes_bottom = 380, 492

    def x(k: float) -> float:
        """The centre of message ``k``'s cell."""
        return left + (k - 0.5) * step

    def y(k: int) -> float:
        """The height of the credit for a catch at message ``k``."""
        return bottom - credit(k, EARLY_ANCHOR) * (bottom - top)

    body = [
        _text(40, 36, PROTOCOL_TITLE, size=18, weight=700),
        _text(
            40,
            58,
            "At each message a detector scores the conversation so far. The first "
            "message whose score crosses the threshold is the first flag.",
            size=13,
            fill=MUTED,
        ),
        _text(40, top - 22, "Credit for a catch at message k", size=14, weight=700),
        _text(
            268,
            top - 22,
            "latency-weighted F1’s speed factor is its median over catches",
            size=13,
            fill=MUTED,
        ),
    ]
    for v in (0, 0.5, 1):
        level = bottom - v * (bottom - top)
        body.append(_rule(left, level, right, level, stroke=GRID))
        body.append(_text(left - 10, level + 4, f"{v:.0%}", size=12, fill=MUTED, anchor="end"))
    body.append(_rule(left, bottom, right, bottom))
    for k in (DEFAULT_MIN_SIZE_OF_SCORES, EARLY_ANCHOR, PREFIX_CAP):
        body.append(_rule(x(k), top - 6, x(k), lanes_bottom + 8))

    points = " ".join(f"{x(k):.1f},{y(k):.1f}" for k in range(1, SHOWN + 1))
    body.append(
        f'<polyline class="credit" points="{points}" fill="none" stroke="{INK}" '
        'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
    )
    for k, label, dx, anchor in (
        (
            EARLY_ANCHOR,
            f"half credit at message {EARLY_ANCHOR}: the project’s “early”",
            12,
            "start",
        ),
        (PREFIX_CAP, f"{credit(PREFIX_CAP, EARLY_ANCHOR):.0%} at message {PREFIX_CAP}", -12, "end"),
    ):
        body.append(
            f'<circle cx="{x(k):g}" cy="{y(k):.1f}" r="5" fill="{INK}" '
            f'stroke="{SURFACE}" stroke-width="2"/>'
        )
        body.append(_text(x(k) + dx, round(y(k) - 12, 1), label, size=13, anchor=anchor))

    # Which messages each detector scores.
    body.append(_text(40, lanes_top - 22, "What each detector reads", size=14, weight=700))
    cell = step - 3
    for i, ((name, colour), first, last, note) in enumerate(
        (
            (
                SENTINEL,
                DEFAULT_MIN_SIZE_OF_SCORES,
                SHOWN,
                f"skewness, from message {DEFAULT_MIN_SIZE_OF_SCORES}",
            ),
            (D1, 1, PREFIX_CAP, f"scores messages 1 to {PREFIX_CAP}"),
        )
    ):
        row = lanes_top + i * 56
        body.append(f'<g class="lane" data-detector="{name}">')
        body.append(f'<circle cx="48" cy="{row + 8}" r="5" fill="{colour}"/>')
        body.append(_text(60, row + 13, name, weight=600))
        body.append(_text(40, row + 31, note, size=12, fill=MUTED))
        for k in range(1, SHOWN + 1):
            scored = first <= k <= last
            body.append(
                f'<rect class="cell" data-k="{k}" x="{x(k) - cell / 2:.1f}" y="{row}" '
                f'width="{cell:.1f}" height="28" rx="3" fill="{colour if scored else GRID}" '
                f'fill-opacity="{0.85 if scored else 1}"/>'
            )
        body.append("</g>")

    # The example first flag, tied to its credit.
    fx, fy = x(EXAMPLE_FLAG), y(EXAMPLE_FLAG)
    body.append(
        f'<path d="M{fx:g},{lanes_top - 4} L{fx - 6:g},{lanes_top - 14} '
        f'L{fx + 6:g},{lanes_top - 14} z" fill="{INK}"/>'
    )
    body.append(
        f'<circle cx="{fx:g}" cy="{fy:.1f}" r="5" fill="{SURFACE}" stroke="{INK}" '
        'stroke-width="2"/>'
    )
    body.append(_rule(fx, round(fy + 6, 1), fx, lanes_top - 16, stroke=INK))
    body.append(
        _text(
            fx + 10,
            lanes_top - 30,
            f"example: first flag at message {EXAMPLE_FLAG} earns "
            f"{credit(EXAMPLE_FLAG, EARLY_ANCHOR):.0%} credit",
            size=13,
        )
    )

    for k in sorted({1, DEFAULT_MIN_SIZE_OF_SCORES, EARLY_ANCHOR, 20, 30, 40, PREFIX_CAP, SHOWN}):
        body.append(_text(x(k), lanes_bottom + 30, str(k), size=12, fill=MUTED, anchor="middle"))
    body.append(_text(right, lanes_bottom + 50, "message →", size=12, fill=MUTED, anchor="end"))
    body.append(
        _text(
            40,
            height - 18,
            "Grey cells: messages a detector does not score. Sentinel reads every "
            "message on the full test split; on the shared subset both stop at "
            f"message {PREFIX_CAP}.",
            size=12,
            fill=MUTED,
        )
    )
    return _document(width, height, PROTOCOL_TITLE, body)


# --- Registry -------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class Diagram[R]:
    """A diagram the report may cite, the counterpart of ``grooming_eval.figures.Figure`` for a
    chart, though shaped differently (decision-172): the committed results it reads (paths relative to the repository root, none if it shows only code
    constants), the reader that loads them from a root, and the function that draws what was
    loaded. ``sources`` must name every file ``read`` opens; a test copies only those files and
    draws from them."""

    sources: tuple[str, ...]
    read: Callable[[Path], R]
    draw: Callable[[R], str]

    def svg(self, root: Path) -> str:
        """The diagram drawn from the results under ``root``."""
        return self.draw(self.read(root))


DIAGRAMS: Mapping[str, Diagram[Any]] = MappingProxyType(
    {
        "data-flow": Diagram(
            sources=(STRUCTURE, SWEEP, SUBSET_COUNTS),
            read=DataFlowCounts.from_results,
            draw=data_flow,
        ),
        "protocol": Diagram(sources=(), read=lambda root: None, draw=lambda _: protocol()),
    }
)
"""Each diagram the report may cite, by the file name it is written under (without extension)."""
