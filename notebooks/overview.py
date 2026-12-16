"""Results overview: the static page published to GitHub Pages.

Rules for any notebook that gets exported (the site is PUBLIC); see AGENTS.md:
  * Read only aggregate files from results/ -- never data/ or artifacts/.
  * Never display raw chat text, not even a "sample message".
  * Code is stripped from the export (--no-include-code). Opt a cell in with
    mo.show_code(...) only when it strengthens a point or informs the reader.

Layout (decision-39, TASK-11 AC #9): one section per question of the project brief, one subsection
per experiment task. A task fills its subsection when it lands; until then the subsection says what
it will show, and if the task was dropped unrun, what it would have shown and why. Results are read
from committed sweeps through grooming_eval.evaluation.read_sweep, so every detector's file is read
the same way.
"""

import marimo

app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from pathlib import Path

    # results/ sits next to notebooks/; resolve from this file so cwd doesn't matter.
    results_dir = Path(__file__).resolve().parents[1] / "results"
    return (results_dir,)


@app.cell
def _(mo):
    def pending(task: str, shows: str):
        """A placeholder for a section whose experiment has not landed yet."""
        return mo.callout(mo.md(f"**Not run yet ({task}).** {shows}"), kind="neutral")

    def dropped(task: str, note: str):
        """A note for a planned section whose experiment was dropped without running."""
        return mo.callout(mo.md(f"**Dropped ({task}).** {note}"), kind="neutral")

    return dropped, pending


@app.cell
def _(mo):
    mo.md(
        """
        # Catching grooming early, and what it costs kids' privacy

        Roblox Sentinel and Liquid AI d1-omni-600M, run on the same PAN-2012 conversations. The
        datasets can't be redistributed, so this page shows **aggregate results only**: counts,
        rates and curves, never a conversation. Methods and conclusions are in the final report.

        Every threshold is chosen on held-out training conversations for a target false-positive
        rate and then applied unchanged to the test split. Each detector reports its results at a
        5% target, with 1% alongside; 2.5% and 10% appear where its test results are explored.
        Rates carry their counts and a 95% interval. A value computed over fewer than 10
        conversations is greyed out and marked †: it is mostly noise.
        """
    )
    return


@app.cell
def _(Rate, mo, results_dir, sentinel):
    import json

    _structure = json.loads((results_dir / "pan2012_structure.json").read_text("utf-8"))
    _train, _test = _structure["train"], _structure["test"]
    _test_grooming = Rate(_test["positive_conversations"], _test["conversations"])
    _train_grooming = Rate(_train["positive_conversations"], _train["conversations"])
    _long = _test["by_class"]["positive"]
    _tiles = [
        mo.stat(
            f"{_test['conversations']:,}",
            label="Test conversations",
            caption=f"{_test_grooming.k:,} grooming ({_test_grooming.percent()})",
        ),
        mo.stat(
            f"{_train['conversations']:,}",
            label="Training conversations",
            caption=f"{_train_grooming.k:,} grooming ({_train_grooming.percent()})",
        ),
        mo.stat(
            f"{100 * _long['share_with_at_least_6_nonempty_messages']:.0f}%",
            label="Test grooming chats with 6+ messages",
            caption=f"median {_long['nonempty_messages']['median']:.0f}: mostly short segments",
        ),
    ]
    _notes = [
        f"{_structure['predator_ids_shared_between_train_and_test']} of the "
        f"{_test['predator_ids_listed']} predators in the test split also appear in training."
    ]
    if sentinel is not None:
        _carve, _leak = sentinel.meta.carve_out, sentinel.meta.leakage
        _dropped = [
            sum(pair[i] for pair in (_leak.n_equal, _leak.n_containing, _leak.n_contained))
            for i in (0, 1)
        ]
        _notes += [
            f"Thresholds are set on {sum(_carve.n_validation):,} training conversations held out "
            f"({_carve.n_validation[1]:,} grooming), {100 * _carve.share:.0f}% of training's "
            "author groups, so no author is on both sides (decision-72). Groups differ in size, "
            "so the share of conversations differs from the share of groups.",
            f"Sentinel's index comes from the other {sum(_carve.n_index_side):,} "
            f"({_carve.n_index_side[1]:,} grooming), less the conversations that repeat, "
            "contain or sit inside a test conversation (decision-73): "
            f"{_dropped[0]:,} harmless and {_dropped[1]:,} grooming.",
        ]
    mo.vstack(
        [
            mo.md(
                """
                ## The data

                PAN-2012's sexual predator identification corpus (Inches and Crestani, 2012):
                online chats, a small share of them with a sexual predator. Its organisers cut
                chats wherever a gap passed 25 minutes and kept conversations of up to about 150
                messages, so many grooming conversations are short segments of longer exchanges.
                """
            ),
            mo.hstack(_tiles, justify="start", wrap=True, gap=0),
            mo.md("\n".join(f"- {note}" for note in _notes)),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md(
        """
        ## How early does each detector catch grooming?

        For each grooming conversation, the message at which a detector first flags it. Results
        are reported on the full test split and on the conversations with at least 6 messages and
        two or more authors, which is closer to the filtered datasets in the literature.
        """
    )
    return


@app.cell
def _(results_dir):
    from grooming_eval.evaluation import read_sweep
    from grooming_eval.sentinel_run import SWEEP_FILE

    _path = results_dir / SWEEP_FILE
    sentinel = read_sweep(_path) if _path.exists() else None
    return (sentinel,)


@app.cell
def _(mo):
    from typing import NamedTuple

    from grooming_eval.data.base import MIN_MESSAGES
    from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES as SKEWNESS_FLOOR
    from grooming_eval.evaluation import EARLY_ANCHOR, EvaluationSet, Slice
    from grooming_eval.report import (
        AGGREGATOR_NAMES,
        DETECTOR_NAMES,
        MIN_N,
        SCORE_NAMES,
        UNRELIABLE,
        Rate,
        caught,
        false_alarms,
        flags_any_positive_score,
        median_first_flag,
        precision,
        share_caught_by,
        share_flagged_by,
        target_name,
        targets_by_threshold,
        validation_false_alarms,
    )

    SLICE_NAMES = {
        Slice.FULL: "All test chats",
        Slice.FLAGGED: f"{MIN_MESSAGES}+ messages, 2+ authors",
    }
    GREY = "#9c9c9c"
    NEAR_TOOLTIP = (
        "Grooming / harmless conversations whose highest score sits close enough to the "
        "threshold, on either side, that numerical noise could flip whether they are flagged."
    )

    class Over(NamedTuple):
        """A number computed over ``n`` conversations, greyed out under ``MIN_N``. ``text`` may be
        a cell from ``lines``."""

        text: str
        n: int

    class PerThousand(NamedTuple):
        """A ``Rate`` shown per 1,000 conversations instead of in percent."""

        rate: Rate

    RULE_NAMES = {
        "alert-rule": "The alert rule",
        "q02-promoted": "GS-01 explicit promoted (q02 at 0.3)",
        "no-booster": "No age booster",
        "q08-raised": "Media progression raised (q08 at 0.3)",
    }
    """d1's rules (docs/alert-rule.md): the reported one and its three ablations."""

    def configuration_name(configuration):
        if configuration.detector == "d1":
            return RULE_NAMES[configuration.score]
        name = f"{SCORE_NAMES[configuration.score]}, {AGGREGATOR_NAMES[configuration.aggregator]}"
        return name[0].upper() + name[1:]

    def false_alarms_per_catch(row):
        """False alarms per catch; on a subset row, adjusted to the whole test split's mix from the
        precision estimate, (1 - p) / p, since the subset's own ratio shows its prevalence."""
        if not row.tp:
            return Over("–", 0)
        if row.evaluation.evaluation_set is EvaluationSet.FULL_SPLIT:
            return Over(f"{row.fp / row.tp:.2f}", row.tp)
        return Over(f"{(1 - row.precision) / row.precision:.0f} (adjusted)", row.tp)

    def precision_cell(row):
        """Precision as counted on a full-split row; on a subset row, the population estimate the
        sweep carries (decision-115), since the subset's own counts show its prevalence."""
        if row.evaluation.evaluation_set is EvaluationSet.FULL_SPLIT:
            return precision(row)
        return Over(f"{100 * row.precision:.1f}% (adjusted)", row.tp)

    def threshold_text(threshold, *, exact=False):
        """The threshold as the page writes it; ``exact`` to every digit, where two thresholds
        may differ only in the last one."""
        if flags_any_positive_score(threshold):
            return "any score above 0"
        return f"score ≥ {threshold!r}" if exact else f"score ≥ {threshold:.3g}"

    def lines(first, *rest):
        """A table cell of one line in normal type and the rest in small type."""
        return mo.Html(first + "".join(f"<br><small>{line}</small>" for line in rest))

    def target_cell(max_fprs, threshold):
        return lines(" = ".join(target_name(f) for f in max_fprs), threshold_text(threshold))

    def results_table(rows, *, intervals=True, tooltips=None):
        """A read-only table for the static page. Cells may be a ``Rate`` (shown with its interval
        and count) or an ``Over``; either is greyed out and marked when it rests on too few
        conversations (TASK-11 AC #7)."""

        def shown(value):
            if isinstance(value, PerThousand):
                rate = value.rate
                detail = [f"95%: {rate.interval(per=1000)}"] if intervals and rate.n else []
                return lines(rate.per_thousand(), *detail, rate.counts())
            if isinstance(value, Rate):
                detail = [f"95%: {value.interval()}"] if intervals and value.n else []
                return lines(value.percent(), *detail, value.counts())
            if isinstance(value, Over):
                mark = "" if value.n >= MIN_N else UNRELIABLE
                if isinstance(value.text, mo.Html):  # a multi-line cell from ``lines``
                    return mo.Html(value.text.text + mark)
                return value.text + mark
            return value

        unreliable = {
            (str(i), column)  # mo.ui.table passes style_cell the row's position as a string
            for i, row in enumerate(rows)
            for column, value in row.items()
            if (isinstance(value, Rate) and not value.reliable)
            or (isinstance(value, PerThousand) and not value.rate.reliable)
            or (isinstance(value, Over) and value.n < MIN_N)
        }
        return mo.ui.table(
            [{column: shown(value) for column, value in row.items()} for row in rows],
            selection=None,
            pagination=False,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            freeze_columns_left=[next(iter(rows[0]))],
            header_tooltip=tooltips,
            style_cell=lambda row, column, _value: (
                {"color": GREY} if (row, column) in unreliable else {}
            ),
        )

    def f_latency_text(sweep, configuration, max_fpr, slice_):
        return " / ".join(
            f"{sweep.row(configuration, max_fpr=max_fpr, p_anchor=a, slice_=slice_).f_latency:.3f}"
            for a in sweep.grid.p_anchors
        )

    def half_caught_text(curve, row):
        half = median_first_flag(curve, row.tp)
        if half is not None:
            return str(half)
        return "–" if row.tp == 0 else f"after {curve.messages_seen[-1]}"

    def operating_tabs(sweep, configuration, max_fprs):
        """One tab per slice, each with what the targets catch and what they cost."""
        anchors = " / ".join(str(a) for a in sweep.grid.p_anchors)
        f_latency = f"Latency-weighted F1 ({anchors})"
        tabs = {}
        for slice_ in sweep.grid.slices:
            detection, cost = [], []
            for max_fpr in max_fprs:
                row = sweep.row(
                    configuration, max_fpr=max_fpr, p_anchor=EARLY_ANCHOR, slice_=slice_
                )
                curve = sweep.curve(configuration, max_fpr=max_fpr, slice_=slice_)
                target = target_cell([max_fpr], row.threshold)
                detection.append(
                    {
                        "Target": target,
                        "Grooming caught": caught(row),
                        f"Caught by message {EARLY_ANCHOR}": share_caught_by(curve, EARLY_ANCHOR),
                        "Half caught by message": Over(half_caught_text(curve, row), row.tp),
                        f_latency: Over(
                            f_latency_text(sweep, configuration, max_fpr, slice_), row.tp
                        ),
                    }
                )
                cost.append(
                    {
                        "Target": target,
                        "False alarms, validation": validation_false_alarms(row),
                        "False alarms, test": false_alarms(row),
                        "Precision": precision_cell(row),
                        "False alarms per catch": false_alarms_per_catch(row),
                    }
                )
            tabs[SLICE_NAMES[slice_]] = mo.vstack(
                [
                    mo.md("**How much and how early it catches**"),
                    results_table(
                        detection,
                        tooltips={
                            "Half caught by message": "The message by which half of the caught "
                            "grooming conversations had been flagged.",
                            f_latency: "F1 times a speed score that falls the later a catch "
                            "comes; half credit at the anchor message.",
                        },
                    ),
                    mo.md("**What it costs**"),
                    results_table(
                        cost,
                        tooltips={
                            "False alarms, validation": "Share of this tab's held-out harmless "
                            "conversations the threshold flags. The threshold was chosen on all "
                            "of them, so on longer chats this can exceed the target.",
                            "Precision": "Grooming conversations among those flagged. A "
                            "detector run on a subset shows an estimate adjusted to the whole "
                            "test split's mix of grooming and harmless chats, without an interval.",
                            "False alarms per catch": "False alarms raised for each grooming "
                            "conversation caught; on a subset, adjusted the same way as precision.",
                        },
                    ),
                ]
            )
        return mo.ui.tabs(tabs)

    def greying_note(sweep):
        """Whether the greying rule touched anything in this sweep, from the smallest count behind
        any rate or timing value on the page."""
        smallest = min(
            n
            for r in sweep.rows
            for n in (r.tp + r.fn, r.fp + r.tn, r.tp + r.fp, r.validation_n_negatives, r.tp)
        )
        if smallest >= MIN_N:
            return (
                f"No value in this section rests on fewer than {MIN_N} conversations, so none is "
                f"greyed out (the smallest count behind one is {smallest:,})."
            )
        return f"Values over fewer than {MIN_N} conversations are greyed out and marked †."

    return (
        DETECTOR_NAMES,
        EARLY_ANCHOR,
        NEAR_TOOLTIP,
        Over,
        PerThousand,
        Rate,
        SKEWNESS_FLOOR,
        SLICE_NAMES,
        Slice,
        caught,
        configuration_name,
        f_latency_text,
        false_alarms,
        flags_any_positive_score,
        greying_note,
        half_caught_text,
        lines,
        operating_tabs,
        precision,
        precision_cell,
        results_table,
        share_caught_by,
        share_flagged_by,
        target_cell,
        target_name,
        targets_by_threshold,
        threshold_text,
        validation_false_alarms,
    )


@app.cell
def _(
    EARLY_ANCHOR,
    Rate,
    SKEWNESS_FLOOR,
    SLICE_NAMES,
    Slice,
    caught,
    configuration_name,
    false_alarms,
    flags_any_positive_score,
    greying_note,
    mo,
    operating_tabs,
    pending,
    sentinel,
    share_caught_by,
    target_name,
    validation_false_alarms,
):
    _intro = mo.md(
        f"""
        ### Sentinel (index matching)

        Sentinel compares each new message with messages from known grooming chats and from
        harmless chats, and scores the conversation so far. Its default score is the skewness of
        those message scores, which it leaves at 0 until a conversation has {SKEWNESS_FLOOR}
        messages.
        """
    )
    if sentinel is None:
        _body = pending(
            "TASK-11",
            "Latency-weighted F1 and recall at each target false-positive rate, and the share of "
            "grooming conversations caught by each message count.",
        )
    else:
        _blocks = []
        for _config in dict.fromkeys(p.configuration for p in sentinel.meta.reported):
            _targets = [p.max_fpr for p in sentinel.meta.reported if p.configuration == _config]
            _main = max(_targets)
            _full = {
                f: sentinel.row(_config, max_fpr=f, p_anchor=EARLY_ANCHOR, slice_=Slice.FULL)
                for f in sentinel.grid.max_fprs
            }
            _row = _full[_main]
            _slice_row = sentinel.row(
                _config, max_fpr=_main, p_anchor=EARLY_ANCHOR, slice_=Slice.FLAGGED
            )
            _tied = [f for f in sentinel.grid.max_fprs if _full[f].threshold == _row.threshold]
            _curve = sentinel.curve(_config, max_fpr=_main, slice_=Slice.FULL)
            _flagged_curve = sentinel.curve(_config, max_fpr=_main, slice_=Slice.FLAGGED)
            _caught, _false_alarms = caught(_row), false_alarms(_row)
            _tiles = mo.hstack(
                [
                    mo.stat(_caught.percent(), label="Grooming caught", caption=_caught.counts()),
                    mo.stat(
                        share_caught_by(_curve, EARLY_ANCHOR).percent(),
                        label=f"Caught by message {EARLY_ANCHOR}",
                        caption="the project's 'early'",
                    ),
                    mo.stat(
                        _false_alarms.percent(),
                        label="False alarms",
                        caption=_false_alarms.counts() + " harmless",
                    ),
                ],
                justify="start",
                wrap=True,
                gap=0,
            )
            _reached = Rate(_row.selection_n_flagged, _row.selection_n_negatives).percent()
            _prevalence = Rate(_curve.n_positives, _curve.n_positives + _curve.n_negatives)
            _prevalence_long = Rate(
                _flagged_curve.n_positives,
                _flagged_curve.n_positives + _flagged_curve.n_negatives,
            )
            _longer = SLICE_NAMES[Slice.FLAGGED]
            _notes = []
            if flags_any_positive_score(_row.threshold):
                _shared = (
                    " The " + " and ".join(target_name(f) for f in _tied) + " targets share it."
                    if len(_tied) > 1
                    else ""
                )
                _notes.append(
                    f"- **The {target_name(_main)} target reaches only {_reached} on "
                    "validation.** Its threshold flags any score above 0. Most harmless "
                    "conversations score exactly 0, so a threshold at 0 would flag nearly every "
                    f"conversation, and none in between exists.{_shared}"
                )
            _notes += [
                "- **Longer chats are flagged more often.** The threshold is chosen on all "
                "held-out harmless conversations, many of them short and scoring 0. On chats with "
                f"{_longer.replace(',', ' and')} the same threshold flags "
                f"{validation_false_alarms(_slice_row).percent()} of harmless validation chats "
                f"and {false_alarms(_slice_row).percent()} of harmless test chats, and catches a "
                f"larger share of grooming ({caught(_slice_row).percent()}; second tab).",
                "- **Precision depends on how common grooming is.** It is "
                f"{_prevalence.percent()} of test conversations here ({_prevalence_long.percent()}"
                " of the longer chats); where grooming is rarer, precision is lower at the same "
                "recall and false-alarm rate.",
                "- **Latency-weighted F1** multiplies F1 by a speed score that falls the later a "
                "catch comes, half credit at the anchor message. The two anchors can rank the "
                "targets differently, and the values are not directly comparable with Vogt et "
                "al.'s.",
                f"- **Near the threshold.** At the {target_name(_main)} target, "
                f"{_row.n_near_negatives:,} harmless and {_row.n_near_positives:,} grooming "
                "conversations on all test chats have a highest score close enough to the "
                "threshold, on either side, that numerical noise could flip whether they are "
                "flagged: a deliberately generous count (decision-97).",
                "- Intervals are 95% Wilson intervals, holding the threshold fixed. "
                + greying_note(sentinel),
            ]
            _blocks.append(
                mo.callout(
                    mo.vstack(
                        [
                            mo.md(
                                "#### Reported operating points\n\n"
                                f"{configuration_name(_config)} at the "
                                + " and ".join(target_name(f) for f in _targets)
                                + " targets, named before the test results were seen "
                                f"(decision-76). At the {target_name(_main)} target, on all test "
                                "chats:"
                            ),
                            _tiles,
                            operating_tabs(sentinel, _config, _targets),
                            mo.md("\n".join(_notes)),
                        ],
                        gap=1,
                    ),
                    kind="info",
                )
            )
        _body = mo.vstack(_blocks)
    mo.vstack([_intro, _body])
    return


@app.cell
def _(SKEWNESS_FLOOR, mo, operating_tabs, sentinel):
    from grooming_eval.sentinel_run import CLIPPED_TOP3_MEAN

    if sentinel is None:
        _out = mo.md("")
    else:
        _targets = sorted({p.max_fpr for p in sentinel.meta.reported}, reverse=True)
        _out = mo.vstack(
            [
                mo.md(
                    f"""
                    #### Sensitivity run: mean of the three highest message scores

                    The same scores averaged over each conversation's three highest messages,
                    which can flag from the first message. It shows how much of Sentinel's timing
                    comes from the {SKEWNESS_FLOOR}-message minimum, so that a gap against d1 is
                    not blamed on that minimum. Same targets, chosen the same way.
                    """
                ),
                operating_tabs(sentinel, CLIPPED_TOP3_MEAN, _targets),
            ]
        )
    _out
    return


@app.cell
def _(
    EARLY_ANCHOR,
    SKEWNESS_FLOOR,
    Slice,
    mo,
    results_table,
    sentinel,
    share_caught_by,
    share_flagged_by,
):
    from grooming_eval.figures import how_early_panels, how_early_series

    if sentinel is None:
        _out = mo.md("")
    else:
        _series = how_early_series(sentinel)
        _curves = [sentinel.curve(c, max_fpr=f, slice_=Slice.FULL) for c, f, _ in _series]
        _end = sentinel.grid.max_messages
        _late = "; ".join(
            f"{label.lower()}, {r.tp - curve.positives_flagged[-1]:,} catches and "
            f"{r.fp - curve.negatives_flagged[-1]:,} false alarms"
            for (c, f, label), curve in zip(_series, _curves, strict=True)
            for r in [sentinel.row(c, max_fpr=f, p_anchor=EARLY_ANCHOR, slice_=Slice.FULL)]
        )
        _caught_panel, _flagged_panel = how_early_panels(sentinel)

        _rows = [
            {"By message": str(_m)}
            | {
                label: share_caught_by(c, _m)
                for (_, _, label), c in zip(_series, _curves, strict=True)
            }
            | {
                f"False alarms, {label[0].lower()}{label[1:]}": share_flagged_by(c, _m)
                for (_, _, label), c in zip(_series, _curves, strict=True)
            }
            for _m in (SKEWNESS_FLOOR, EARLY_ANCHOR, 20, 30, 50, 100, _end)
        ]
        _out = mo.vstack(
            [
                mo.md(
                    f"""
                    #### How early

                    The share of grooming conversations first flagged by each message (top), and
                    the share of harmless ones (bottom, on its own smaller scale), on all test
                    chats. Grey lines mark message {SKEWNESS_FLOOR}, the earliest skewness can flag,
                    and message {EARLY_ANCHOR}, by which the project counts a catch as early. A
                    curve flattens partly because conversations end: a chat of 20 messages can't be
                    caught any later.
                    Flags after message {_end} are off the chart: {_late}.
                    """
                ),
                _caught_panel,
                _flagged_panel,
                mo.accordion({"The chart as a table": results_table(_rows, intervals=False)}),
            ]
        )
    _out
    return


@app.cell
def _(
    NEAR_TOOLTIP,
    Over,
    SLICE_NAMES,
    caught,
    configuration_name,
    EARLY_ANCHOR,
    f_latency_text,
    false_alarms,
    mo,
    precision,
    results_table,
    sentinel,
    target_cell,
    targets_by_threshold,
    validation_false_alarms,
):
    if sentinel is None:
        _out = mo.md("")
    else:
        _anchors = " / ".join(str(a) for a in sentinel.grid.p_anchors)
        _configs = list(dict.fromkeys(r.configuration for r in sentinel.rows))
        _tabs = {}
        for _slice in sentinel.grid.slices:
            _items = []
            for _config in _configs:
                _rows = []
                for _fs, _r in targets_by_threshold(sentinel, _config, _slice):
                    _rows.append(
                        {
                            "Target": target_cell(_fs, _r.threshold),
                            "Grooming caught": caught(_r),
                            "False alarms, validation": validation_false_alarms(_r),
                            "False alarms, test": false_alarms(_r),
                            "Precision": precision(_r),
                            f"Latency-weighted F1 ({_anchors})": Over(
                                f_latency_text(sentinel, _config, _fs[0], _slice), _r.tp
                            ),
                            "Near threshold": f"{_r.n_near_positives:,} / {_r.n_near_negatives:,}",
                        }
                    )
                _items += [
                    mo.md(f"**{configuration_name(_config)}**"),
                    results_table(
                        _rows, intervals=False, tooltips={"Near threshold": NEAR_TOOLTIP}
                    ),
                ]
            _tabs[SLICE_NAMES[_slice]] = mo.vstack(_items)
        _out = mo.vstack(
            [
                mo.md("#### Exploring the test results"),
                mo.callout(
                    mo.md(
                        "**Not chosen in advance.** Every setting and target the run swept, for "
                        "context. The best-looking row is not a result: picking it after seeing "
                        "test would overstate what Sentinel does. Targets that share a threshold "
                        "share a row. Unclipped log ratios are the scores before Sentinel cuts "
                        f"them at {sentinel.meta.settings['clip_cut_off']} (decision-74), a check "
                        "on that choice; their false-alarm rate on test can run well above the "
                        "rate reached on validation."
                    ),
                    kind="warn",
                ),
                mo.accordion({"Every setting and target swept": mo.ui.tabs(_tabs)}),
            ]
        )
    _out
    return


@app.cell
def _(results_dir):
    from grooming_eval.sentinel_breakdown import BREAKDOWN_FILE, read_breakdown

    _path = results_dir / BREAKDOWN_FILE
    breakdown = read_breakdown(_path) if _path.exists() else None
    return (breakdown,)


@app.cell
def _(Rate, configuration_name, target_name):
    from grooming_eval.data import Split

    def point_name(breakdown, point):
        """A breakdown point as the page names a setting: "Clipped (as shipped), skewness, 5%"."""
        p = breakdown.points[point]
        return f"{configuration_name(p.configuration)}, {target_name(p.max_fpr)}"

    def apart(higher: Rate, lower: Rate) -> bool:
        """Whether ``higher``'s 95% interval sits wholly above ``lower``'s, so the page may call
        it higher. The page's wording follows the numbers, not the other way round."""
        return higher.wilson()[0] > lower.wilson()[1]

    def overlapping(a: Rate, b: Rate) -> bool:
        return not apart(a, b) and not apart(b, a)

    return Split, apart, overlapping, point_name


@app.cell
def _(
    SKEWNESS_FLOOR,
    SLICE_NAMES,
    Slice,
    Split,
    apart,
    breakdown,
    mo,
    overlapping,
    pending,
    point_name,
    results_table,
):
    from grooming_eval.figures import (
        WITH_LINE,
        WITHOUT_LINE,
        band_name,
        false_alarms_by_author,
        recall_by_overlap,
    )
    from grooming_eval.sentinel_breakdown import HEADLINE, LengthBand, Overlap

    _BANDS = {b: band_name(b) for b in LengthBand} | {
        LengthBand.EMPTY: "0 (left empty by cleaning)"
    }
    _OVERLAP = {
        Overlap.HARMFUL: WITH_LINE,
        Overlap.BENIGN: "Benign or both-sides lines only",
        Overlap.NONE: "No line in the index",
    }

    def _test(point, slice_, label, **group):
        return breakdown.rate(point, Split.TEST, slice_, label, **group)

    def _groups(point, slice_):
        """Grooming caught and false alarms on test, by each single dimension."""
        return [
            {
                "Group": mo.Html(f"<small>{title}</small><br>{name}"),
                "Grooming caught": _test(point, slice_, True, **{dimension: value}),
                "False alarms": _test(point, slice_, False, **{dimension: value}),
            }
            for dimension, values, title in (
                ("overlap", _OVERLAP, "Verbatim overlap"),
                ("band", _BANDS, "Messages"),
                ("authors", {"one": "One", "several": "Several"}, "Authors"),
            )
            for value, name in values.items()
        ]

    def _recall_rows(slice_):
        return [
            {
                "Setting": point_name(breakdown, r.point),
                "Messages": _BANDS[band],
                WITHOUT_LINE: without,
                WITH_LINE: with_,
                "Holds": {True: "yes", False: "no", None: "–"}[r.holds],
            }
            for r in breakdown.recall
            if r.slice == slice_
            for band, (without, with_) in r.by_band.items()
        ]

    def _gap_rows(slice_):
        return [
            {
                "Setting": point_name(breakdown, g.point),
                "Validation": g.validation,
                "Test": g.test,
                "Test at validation's length mix": f"{100 * g.test_at_validation_mix:.1f}%",
                "Gap explained by length": "–" if g.explained is None else f"{g.explained:.0%}",
                "Test, author already in the index": _test(
                    g.point, slice_, False, shares_index_author="yes"
                ),
                "Test, new author": _test(g.point, slice_, False, shares_index_author="no"),
            }
            for g in breakdown.gaps
            if g.slice == slice_
        ]

    def _reading():
        """The callout's claims, worded from this run's numbers."""
        recall = breakdown.recall_at(HEADLINE, Slice.FULL)
        caught_without = recall.caught_without
        if all(apart(w, a) for a, w in recall.by_band.values()):
            recall_claim = (
                "Recall is higher when a chat contains a line the index already holds on its "
                "harmful side, in every length band skewness can flag, with intervals that do "
                "not overlap"
            )
        else:
            recall_claim = (
                "Recall with and without a line the index already holds on its harmful side "
                "differs by band; the table gives each band's rates and intervals"
            )
        gap = breakdown.gap_at(HEADLINE, Slice.FLAGGED)
        new = _test(HEADLINE, Slice.FLAGGED, False, shares_index_author="no")
        known = _test(HEADLINE, Slice.FLAGGED, False, shares_index_author="yes")
        if overlapping(gap.validation, new) and apart(new, known):
            author_claim = (
                f"On {SLICE_NAMES[Slice.FLAGGED].lower()}, validation's false-alarm rate "
                f"({gap.validation.percent()}) sits with test's new authors "
                f"({new.percent()}), and authors already in the index are flagged less often "
                f"({known.percent()}). The gap tracks authorship; the length mix explains "
                f"{gap.explained:.0%} of it. Authorship is not controlled for length here, so "
                "this is an association, not a cause."
            )
        else:
            author_claim = (
                "Validation's false-alarm rate and test's, by author, are in the table; they do "
                "not separate cleanly in this run."
            )
        return (
            f"**Reading this** ({point_name(breakdown, HEADLINE)}). {recall_claim}. Sentinel "
            f"still catches chats without one: {caught_without.percent()} of its catches "
            f"({caught_without.counts()}) have no harmful-only line. A repeated line is not a "
            "tactic, and only exact matches count: a near-copy falls under *no harmful-only "
            "line*, so this understates how much Sentinel recalls rather than recognises.\n\n"
            f"{author_claim} That raises a question PAN-2012 cannot answer: whether an account "
            "that builds a harmless history before grooming would score lower. Without the clip "
            "the order reverses, known authors flagged more (see the tables); one untested "
            "reading is that their chats hold more lines with a small positive score, which the "
            "clip zeroes. Who is wrongly flagged, by group, is TASK-15's question; this "
            "grouping is a diagnostic of how thresholds carry from validation to test."
        )

    if breakdown is None:
        _out = pending(
            "TASK-38",
            "Sentinel's catches and misses by verbatim overlap with its index, length and authors.",
        )
    else:
        _headline = point_name(breakdown, HEADLINE)
        _others = [p for p in breakdown.points if p != HEADLINE]
        _tabs = {
            SLICE_NAMES[_slice]: mo.vstack(
                [
                    mo.md("**Does recall hold without a verbatim harmful line?**"),
                    results_table(
                        _recall_rows(_slice),
                        tooltips={
                            "Holds": "Yes when, in every band skewness can flag that holds "
                            "grooming chats with and without such a line, each rate lies inside "
                            "the other's 95% interval; – when no band qualifies. Stated before "
                            "the run."
                        },
                    ),
                    mo.md(f"**Catches and false alarms by group** ({_headline})"),
                    results_table(_groups(HEADLINE, _slice)),
                    mo.accordion(
                        {
                            f"The same at {point_name(breakdown, p)}": results_table(
                                _groups(p, _slice)
                            )
                            for p in _others
                        }
                    ),
                    mo.md(
                        "**Why false alarms move from validation to test.** The skewness "
                        "settings only; the top-3 mean sensitivity run is not broken down."
                    ),
                    results_table(
                        _gap_rows(_slice),
                        intervals=False,
                        tooltips={
                            "Test at validation's length mix": "Test's rate if its harmless chats "
                            "had validation's mix of lengths.",
                            "Gap explained by length": "Share of the validation-to-test gap the "
                            "length mix accounts for; unstable when the gap is small, and "
                            "negative when the mix widens it.",
                            "Test, author already in the index": "Harmless test chats with an "
                            "author who also wrote chats on the index side. Validation has none "
                            "by design.",
                        },
                    ),
                ]
            )
            for _slice in Slice
        }
        _out = mo.vstack(
            [
                mo.md(
                    f"""
                    #### What Sentinel's catches rest on

                    Sentinel's index stores example lines, and many lines recur across PAN-2012
                    chats. A chat counts as overlapping when one of its messages appears word for
                    word on the index's harmful side and not on its benign side, so it can only
                    push the score up. Lines on both sides, or on the benign side alone, are
                    counted separately. Nothing is rescored: these counts come from the same
                    scores and thresholds as the results above and reproduce them exactly.

                    Skewness scores every chat under {SKEWNESS_FLOOR} messages as 0, so chats of
                    0–9 messages are never flagged: their rates of 0 are a property of the
                    method, not a finding.
                    """
                ),
                mo.md(
                    "**Grooming caught with and without a verbatim harmful line**, by length. "
                    f"{_headline}, all test chats."
                ),
                recall_by_overlap(breakdown),
                mo.md(
                    "**Harmless chats flagged, by whether the author is already in the index**. "
                    f"{_headline}, {SLICE_NAMES[Slice.FLAGGED].lower()}. A known author also "
                    "wrote chats on the index side; validation holds only new authors."
                ),
                false_alarms_by_author(breakdown),
                mo.accordion({"The numbers behind these charts, and more": mo.ui.tabs(_tabs)}),
                mo.callout(mo.md(_reading()), kind="info"),
            ]
        )
    _out
    return


@app.cell
def _(results_dir):
    import json as _json

    from grooming_eval.d1_results import AGE_SHARE_FILE as _AGE_SHARE_FILE
    from grooming_eval.d1_results import QUESTION_SHARE_FILE as _QUESTION_SHARE_FILE
    from grooming_eval.d1_results import SWEEP_FILE as _SWEEP_FILE
    from grooming_eval.d1_results import read_question_share as _read_question_share
    from grooming_eval.evaluation import read_sweep as _read_sweep

    _path = results_dir / _SWEEP_FILE.name
    d1 = _read_sweep(_path) if _path.exists() else None
    _age_path = results_dir / _AGE_SHARE_FILE.name
    d1_age_share = _json.loads(_age_path.read_text("utf-8")) if _age_path.exists() else None
    _share_path = results_dir / _QUESTION_SHARE_FILE.name
    d1_question_share = _read_question_share(_share_path) if _share_path.exists() else None
    return d1, d1_age_share, d1_question_share


@app.cell
def _(
    EARLY_ANCHOR,
    Rate,
    Slice,
    caught,
    configuration_name,
    d1,
    d1_age_share,
    d1_question_share,
    false_alarms,
    greying_note,
    mo,
    operating_tabs,
    paired,
    pending,
    refused,
    results_table,
    share_caught_by,
    target_name,
    uncertainty,
    withheld,
):
    from grooming_eval.alert_rule import MAIN as _MAIN
    from grooming_eval.d1_results import SATURATION as _SATURATION
    from grooming_eval.d1_results import question_findings as _question_findings
    from grooming_eval.figures import QUESTION_NAMES as _QUESTION_NAMES
    from grooming_eval.figures import caught_against_random as _caught_against_random
    from grooming_eval.figures import question_yes_share as _question_yes_share

    # Each figure shows only when its committed result is there, like the tables around it, and
    # one that pairs the detectors only when their files pair.
    if refused:
        _against_random = [withheld("both detectors against random flagging")]
    elif uncertainty is not None and paired is not None:
        _against_random = [
            mo.md(
                "**Against random flagging.** Both detectors on the same conversations, at both "
                "targets, with 95% intervals that resample authors (next section). Flagging at "
                "random catches grooming at the rate it flags harmless chats, the dashed line: "
                "d1 sits on or below it, Sentinel well above."
            ),
            _caught_against_random(uncertainty),
        ]
    else:
        _against_random = []
    _rule_fails = []
    _intro = mo.md(
        """
        ### d1-omni-600M (question answering)

        d1 is a small language model that answers yes-or-no questions about a conversation. At
        each message it answers the project's 15 questions, and an alert rule set by
        hand from a grooming taxonomy combines the answers into one score
        ([the alert rule](https://github.com/yaitorr/cnit-5743-nlp-infosec/blob/main/docs/alert-rule.md)).
        The rule was frozen, with its one allowed revision (decision-154), before any test result
        was read.
        """
    )
    if d1 is None:
        _body = pending(
            "TASK-13",
            "The same metrics for d1, at thresholds chosen on the same held-out conversations, "
            "so the two detectors can be compared row by row.",
        )
    else:
        (_config,) = dict.fromkeys(p.configuration for p in d1.meta.reported)
        _targets = [p.max_fpr for p in d1.meta.reported]
        _main = max(_targets)
        _row = d1.row(_config, max_fpr=_main, p_anchor=EARLY_ANCHOR, slice_=Slice.FULL)
        _curve = d1.curve(_config, max_fpr=_main, slice_=Slice.FULL)
        _caught, _false_alarms = caught(_row), false_alarms(_row)
        _age = {g["group"]: Rate(g["n_yes"], g["n_scored"]) for g in d1_age_share["groups"]}
        if d1_question_share is not None:
            _found = _question_findings(d1_question_share)

            def _share(question, group):
                return d1_question_share[question][group].percent(digits=0)

            def _listed(questions, describe):
                return "; ".join(f"{_QUESTION_NAMES[q].lower()}, {describe(q)}" for q in questions)

            def _against_test(q):
                return (
                    f"{_share(q, 'test-positives')} of grooming against "
                    f"{_share(q, 'test-negatives')} of harmless test chats"
                )

            def _against_both(q):
                return f"{_against_test(q)} and {_share(q, 'validation-negatives')} of validation"

            _flat = set(_found.alert_not_higher)
            _bullets = [
                "- **The questions that drive alerts**: "
                + _listed(_found.alert_driving, _against_test)
                + (
                    ". None says yes more often on grooming: PAN-2012's harmless chats include "
                    "sexual chat between adults, on which they fire as often."
                    if _flat == set(_found.alert_driving)
                    else "."
                ),
            ]
            if _found.separating:
                _bullets.append(
                    "- **Separating grooming from both harmless groups**, beyond both "
                    "intervals, largest gap first: "
                    + _listed(
                        sorted(
                            _found.separating,
                            key=lambda q: (
                                d1_question_share[q]["test-positives"].value
                                - max(
                                    d1_question_share[q]["test-negatives"].value,
                                    d1_question_share[q]["validation-negatives"].value,
                                )
                            ),
                            reverse=True,
                        ),
                        _against_both,
                    )
                    + "."
                )
            if _found.test_only:
                _bullets.append(
                    "- **Separating it from harmless test chats but not from validation**, "
                    "where the thresholds are set: "
                    + _listed(_found.test_only, _against_both)
                    + "."
                )
            if _found.saturated:
                _bullets.append(
                    "- **Saying yes on almost everything**, at least "
                    f"{_SATURATION:.0%} of both harmless groups and no more often on grooming: "
                    + ", ".join(_QUESTION_NAMES[q].lower() for q in _found.saturated)
                    + "."
                )
            _bullets += [
                f"- **Validation chats get more yes answers than test chats** on "
                f"{len(_found.validation_higher)} of {len(d1_question_share)} questions. The "
                f"thresholds are set on validation, which may be why the {target_name(_main)} "
                f"target flagged only {_false_alarms.percent()} of harmless test chats.",
                f'- **Answers swing over a chat.** "{_QUESTION_NAMES[_MAIN.age]}" reaches yes '
                f"at some point in {_share(_MAIN.age, 'test-negatives')} of harmless test chats "
                f"but in only {_age['test-negatives'].percent(digits=0)} at its last answer "
                f"({_share(_MAIN.age, 'test-positives')} and "
                f"{_age['test-positives'].percent(digits=0)} of grooming chats). The rule alerts "
                "on the highest score, so the swings may add false alarms; we have not tested "
                "this.",
            ]
            _rule_fails = [
                mo.md(
                    "**Where the rule fails.** Each question's share of yes answers (P(yes) of "
                    "at least 0.5 at some point in the chat) on grooming test chats (filled), "
                    "harmless test chats (hollow) and, as a grey tick, the harmless validation "
                    "chats the thresholds are set on; sorted by how much more often it says yes "
                    "on grooming than on harmless test chats. ★ marks the questions that drive "
                    "alerts. A check run after the test read, with criteria chosen to describe "
                    "it; it changes nothing in the frozen rule.\n\n" + "\n".join(_bullets)
                ),
                _question_yes_share(d1_question_share),
            ]
        _tiles = mo.hstack(
            [
                mo.stat(_caught.percent(), label="Grooming caught", caption=_caught.counts()),
                mo.stat(
                    share_caught_by(_curve, EARLY_ANCHOR).percent(),
                    label=f"Caught by message {EARLY_ANCHOR}",
                    caption="the project's 'early'",
                ),
                mo.stat(
                    _false_alarms.percent(),
                    label="False alarms",
                    caption=_false_alarms.counts() + " harmless",
                ),
            ],
            justify="start",
            wrap=True,
            gap=0,
        )
        _ablations = [
            {
                "Rule": configuration_name(c),
                **{
                    f"Caught at {target_name(f)}": caught(
                        d1.row(c, max_fpr=f, p_anchor=EARLY_ANCHOR, slice_=Slice.FULL)
                    )
                    for f in sorted(_targets, reverse=True)
                },
                f"False alarms at {target_name(_main)}": false_alarms(
                    d1.row(c, max_fpr=_main, p_anchor=EARLY_ANCHOR, slice_=Slice.FULL)
                ),
            }
            for c in dict.fromkeys(r.configuration for r in d1.rows)
        ]
        _notes = [
            f"- **d1, as configured, catches less than random flagging.** At the "
            f"{target_name(_main)} "
            f"target it catches {_caught.percent()} of grooming conversations, less than the "
            f"{_false_alarms.percent()} that flagging at random at the same false-alarm rate "
            "would catch. None of the three variations of the rule changes that (table below), "
            "at any target or on either slice.",
            "- **The age evidence.** d1's age question says yes, at its last answer, in "
            f"{_age['test-positives'].percent()} of grooming conversations and "
            f"{_age['test-negatives'].percent()} of harmless ones. Removing the age discount "
            "(the no-booster variation) raises the share caught slightly and lowers false "
            "alarms, but still catches less than random flagging.",
            "- **A sample, not the whole test split.** d1 costs far more to run, so it read a "
            "random sample of the test split, each conversation up to its 50th message, and its "
            "thresholds were set on that sample's held-out harmless conversations (decision-78). "
            "Sentinel's rows above are on the whole test split; Sentinel was also run on d1's "
            "sample, and *Sentinel versus d1 on the same conversations*, below, gives the sample "
            "and sets the two side by side.",
            "- **Rates within one label** need no correction. Precision and false alarms per "
            "catch are adjusted to the whole test split's mix, assuming the conversations left "
            "out behave like those scored (decision-115). Their intervals are in the comparison "
            "below.",
            "- Intervals are 95% Wilson intervals, holding the threshold fixed. "
            + greying_note(d1),
        ]
        _body = mo.callout(
            mo.vstack(
                [
                    mo.md(
                        "#### Reported operating points\n\n"
                        f"{configuration_name(_config)} at the "
                        + " and ".join(target_name(f) for f in _targets)
                        + " targets, named before the test results were seen (TASK-13). At "
                        "the "
                        f"{target_name(_main)} target, on all test chats in the subset:"
                    ),
                    _tiles,
                    operating_tabs(d1, _config, _targets),
                    mo.md("\n".join(_notes)),
                    *_against_random,
                    *_rule_fails,
                    mo.md("**The rule and its three variations, on all test chats**"),
                    results_table(_ablations),
                ],
                gap=1,
            ),
            kind="info",
        )
    mo.vstack([_intro, _body])
    return


@app.cell
def _(results_dir):
    from grooming_eval.uncertainty import UNCERTAINTY_FILE as _UNCERTAINTY_FILE
    from grooming_eval.uncertainty import read_uncertainty as _read_uncertainty

    _path = results_dir / _UNCERTAINTY_FILE.name
    uncertainty = _read_uncertainty(_path) if _path.exists() else None
    return (uncertainty,)


@app.cell
def _(mo, placement, results_dir, uncertainty):
    from typing import NamedTuple as _NamedTuple

    from grooming_eval.evaluation import NotPaired as _NotPaired
    from grooming_eval.evaluation import SweepFile as _SweepFile
    from grooming_eval.pairing import check_sources as _check_sources
    from grooming_eval.pairing import read_sources as _read_sources
    from grooming_eval.subset_check import SubsetCheck as _SubsetCheck

    class _Paired(_NamedTuple):
        """The two comparison sweeps, Sentinel's whole-test-split sweep, and the full-versus-
        subset check with its two step sweeps, once ``check_sources`` has found them one
        comparison with everything the page shows."""

        sentinel: _SweepFile
        d1: _SweepFile
        full: _SweepFile
        # None until TASK-39's check is committed; ``check_sources`` then requires both sweeps.
        check: _SubsetCheck | None
        check_sample_sweep: _SweepFile | None
        check_cap_sweep: _SweepFile | None

    # ``paired`` is None while a sweep is missing (sections show what is to come) or when the
    # files are refused (``refused`` lists why, and every paired section is withheld).
    paired, refused = None, ()
    if (_sources := _read_sources(results_dir)) is not None:
        # Check the very objects the page shows, which other cells read.
        _sources |= {"uncertainty": uncertainty, "placement": placement}
        try:
            _check_sources(**_sources)
        except _NotPaired as _error:
            refused = _error.problems
        else:
            _check = _sources["check"]
            paired = _Paired(
                _sources["sentinel"].sweep,
                _sources["d1"].sweep,
                # The global ``sentinel`` reads this file too; this copy is the checked one.
                _sources["full"].sweep,
                _check,
                *(
                    None if _check is None else _sources[role].sweep
                    for role in ("check_sample_sweep", "check_cap_sweep")
                ),
            )

    def withheld(what: str):
        """What a paired section shows in place of its numbers when the files are refused."""
        return mo.callout(
            mo.md(
                f"**Withheld: {what}.** The comparison's files do not describe one comparison; "
                "*Sentinel versus d1 on the same conversations* lists why."
            ),
            kind="warn",
        )

    return paired, refused, withheld


@app.cell
def _(mo, paired, refused, results_table):
    from grooming_eval.data import eval_subset as _eval_subset

    _heading = mo.md("### Sentinel versus d1 on the same conversations")
    if refused:
        _out = mo.vstack(
            [
                _heading,
                mo.callout(
                    mo.md(
                        "**The comparison is withheld.** Its files do not describe one "
                        "comparison, so no number from them is shown:\n\n"
                        + "\n".join(f"- {problem}" for problem in refused)
                    ),
                    kind="danger",
                ),
            ]
        )
    elif paired is None:
        _out = _heading  # the sections below say what is still to come
    else:
        _sampling = paired.d1.sampling  # check_sources found it equal to Sentinel's
        _names = {
            _eval_subset.Group.TEST_POSITIVES: "Grooming, test",
            _eval_subset.Group.TEST_NEGATIVES: "Harmless, test",
            _eval_subset.Group.VALIDATION_NEGATIVES: "Harmless, held out",
        }

        def _row(group):
            counts = _sampling.groups[group]
            return {
                "Group": _names[group],
                "In PAN-2012": f"{counts.population:,}",
                # decision-77's plan; a group with no target is read whole
                "Planned": f"{_eval_subset.TARGETS[group] or counts.population:,}",
                "Read": f"{counts.realized:,} ({counts.realized / counts.population:.1%})",
                "Left out": f"{counts.unreadable + counts.failed:,}",
                "Scored": f"{counts.scored:,}",
            }

        _floor = (
            mo.callout(
                mo.md(
                    "**Below the floor.** A harmless group stopped short of "
                    f"{_eval_subset.FLOOR:,} conversations, the fewest decision-77 planned to "
                    "report on, so every comparison row below is reported as below the floor "
                    "(decision-106)."
                ),
                kind="warn",
            )
            if _sampling.below_floor
            else mo.md("")
        )
        _out = mo.vstack(
            [
                _heading,
                mo.md(
                    "d1 is too slow to read every test conversation, so both detectors are "
                    "compared on a random sample of PAN-2012 (decision-77): each group is read "
                    "in its own salted hash order, every conversation up to its 50th message, "
                    "and both thresholds are set on the same held-out harmless conversations "
                    "(decision-78). The run stopped at a clock time fixed before any score was "
                    "seen (decision-106), short of the plan but still a random sample of each "
                    "group. The few conversations d1 could not read or kept failing on are left "
                    "out of both detectors' rows."
                ),
                results_table(
                    [_row(g) for g in _eval_subset.Group],
                    tooltips={
                        "Planned": "decision-77's target for the group.",
                        "Left out": "Read, but too long for d1 or failed on every try; left "
                        "out of both detectors' rows.",
                        "Scored": "What every comparison row below counts.",
                    },
                ),
                _floor,
            ],
            gap=1,
        )
    _out
    return


@app.cell
def _(
    Rate,
    SLICE_NAMES,
    Slice,
    caught,
    configuration_name,
    false_alarms,
    lines,
    mo,
    paired,
    pending,
    precision_cell,
    refused,
    results_table,
    target_name,
    threshold_text,
    withheld,
):

    from grooming_eval.data.eval_subset import Group as _Group
    from grooming_eval.report import one_step_below as _one_step_below
    from grooming_eval.subset_check import step_rows as _step_rows

    _title = mo.md("#### How far the sample sits from the whole test split")
    if refused:
        _out = mo.vstack([_title, withheld("the full-versus-subset check")])
    elif paired is None:
        _out = mo.md("")
    elif paired.check is None:
        _out = mo.vstack(
            [
                _title,
                pending(
                    "TASK-39",
                    "Sentinel on the sample against Sentinel on the whole test split, one "
                    "change at a time.",
                ),
            ]
        )
    else:
        _check = paired.check.sample
        _level = f"{100 * _check.level:.1f}%"
        _reported = [p for p in _check.points if p.reported]
        (_configuration,) = {p.configuration for p in _reported}  # one reported configuration
        _targets = sorted({p.max_fpr for p in _reported}, reverse=True)
        _slices = list(dict.fromkeys(p.slice for p in _reported))
        _files = (paired.full, paired.check_sample_sweep, paired.check_cap_sweep, paired.sentinel)

        def _rows_of(max_fpr, slice_):
            return _step_rows(
                paired.check,
                *_files,
                configuration=_configuration,
                max_fpr=max_fpr,
                slice_=slice_,
            )

        def _threshold(value, before):
            if value == before:
                return "same"
            if before is not None and _one_step_below(value, before):
                return f"one step lower: {threshold_text(value, exact=True)}"
            return threshold_text(value, exact=True)

        def _tested(rate):
            """Step 1's rate with the interval it was judged by, at the check's width."""
            return lines(rate.percent(), f"{_level}: {rate.interval(z=_check.z)}", rate.counts())

        _step_names = {
            "full": "Whole test split",
            "sample": "1. The sample",
            "capped": "2. Cut at message 50",
            "comparison": "3. The sample's own threshold",
        }

        def _table(slice_):
            table = []
            for max_fpr in _targets:
                before = None
                for step, row in _rows_of(max_fpr, slice_)._asdict().items():
                    tested = step == "sample"
                    table.append(
                        {
                            "Target": target_name(max_fpr),
                            "Step": _step_names[step],
                            "Threshold": _threshold(row.threshold, before),
                            "Grooming caught": _tested(caught(row)) if tested else caught(row),
                            "Harmless flagged": _tested(false_alarms(row))
                            if tested
                            else false_alarms(row),
                            "Precision": precision_cell(row),
                        }
                    )
                    before = row.threshold
            return results_table(
                table,
                intervals=False,
                tooltips={
                    "Step": "Each step changes one thing from the row above it.",
                    "Precision": "On the sample's rows, adjusted to the whole test split's mix "
                    "(decision-115); not one of the check's tests.",
                },
            )

        # What the prose states, each from the files.
        _main, _strict = _targets[0], _targets[-1]
        _cut = _rows_of(_main, Slice.FULL)
        _moved = _rows_of(_strict, Slice.FULL)
        _left_out_grooming = sum(paired.check.excluded[_Group.TEST_POSITIVES])
        if _check.passed:
            _verdict = (
                f"Step 1 passed: at the reported points, the whole split's rate lies inside the "
                f"sample's interval in all {_check.family} tests."
            )
        elif _check.differences:
            _verdict = "**Step 1 failed:** a threshold or setting differs from the whole split's."
        else:
            _verdict = "**Step 1 failed:** a whole-split rate lies outside the sample's interval."
        _cut_text = (
            f"Cutting at message 50 lowers grooming caught at the {target_name(_main)} target from "
            f"{_cut.sample.tp:,} to {_cut.capped.tp:,} of {_cut.capped.tp + _cut.capped.fn:,}"
            + (
                ": the catches that come after message 50, since no grooming conversation was "
                "left out as unreadable."
                if not _left_out_grooming
                else f", with {_left_out_grooming} grooming conversations left out as unreadable."
            )
        )
        _gained = _moved.comparison.tp - _moved.capped.tp
        _more_fp = _moved.comparison.fp - _moved.capped.fp
        _shift = (
            f" At the {target_name(_strict)} target, step 3's threshold is one floating-point "
            f"step below step 2's"
            + (
                ", which is the whole split's"
                if _moved.capped.threshold == _moved.full.threshold
                else ""
            )
            + f", and it catches {_gained} more grooming "
            + ("conversation" if _gained == 1 else "conversations")
            + f" ({_moved.capped.tp:,} to {_moved.comparison.tp:,}) and "
            + (f"{_more_fp} more harmless" if _more_fp else "no more harmless")
            + " ones: a conversation is flagged when its score reaches the threshold, so these "
            "score exactly the lower value."
            if _one_step_below(_moved.comparison.threshold, _moved.capped.threshold)
            else ""
        )

        def _inside(sample, full, judged):
            """The whole split's rate against the sample's interval, with the check's verdict."""
            where = "in" if judged else "<strong>outside</strong>"
            return lines(
                f"{full.percent()} {where} {sample.interval(z=_check.z)}",
                f"sample {sample.percent()}",
            )

        def _other_row(p):
            sample_recall = Rate(p.sample_tp, p.sample_n_positives)
            full_recall = Rate(p.full_tp, p.full_n_positives)
            return {
                "Configuration": configuration_name(p.configuration),
                "Target": target_name(p.max_fpr),
                "Slice": SLICE_NAMES[p.slice],
                # With every positive reached, recall is judged equal or not, not by interval.
                "Grooming caught": lines(
                    f"{full_recall.percent()} {'=' if p.tp_equal else '≠'} sample",
                    "every grooming conversation read",
                )
                if p.all_positives_reached
                else _inside(sample_recall, full_recall, p.recall_in_interval),
                "Harmless flagged": _inside(
                    Rate(p.sample_fp, p.sample_n_negatives),
                    Rate(p.full_fp, p.full_n_negatives),
                    p.fpr_in_interval,
                ),
                "Passes": "yes" if p.passed else "no",
            }

        _others = sorted(
            (p for p in _check.points if not p.reported),
            key=lambda p: (
                configuration_name(p.configuration),
                -p.max_fpr,
                list(SLICE_NAMES).index(p.slice),
            ),
        )
        _against = f"The whole split's rate against the sample's {_level} interval."
        _out = mo.vstack(
            [
                _title,
                mo.md(
                    f"""
                    Sentinel was read both ways, so its rows on the sample can be set against
                    the whole test split one change at a time. Step 1 reads the sample with the
                    whole split's thresholds, which tests the sampling and the prevalence
                    correction alone. Step 2 cuts every conversation at message 50 and leaves out
                    the conversations d1 could not read. Step 3 sets the thresholds on the
                    sample's own held-out harmless conversations, which gives the comparison's
                    rows. {_verdict} These are {_level} intervals, one per test so that all
                    {_check.family} together carry at most a 5% chance of a false failure
                    (Bonferroni, z = {_check.z:.2f}), wider than the 95% intervals elsewhere on
                    this page. The correction was chosen after the first run, judged at 95% per
                    test, failed one: at the 1% target on all test chats, the sample flagged 65
                    of 6,289 harmless conversations, whose 95% interval, 0.81% to 1.32%, just
                    misses the whole split's 0.79% (1,200 of 151,391) (decision-151).

                    {_cut_text}{_shift}
                    """
                ),
                mo.ui.tabs({SLICE_NAMES[s]: _table(s) for s in _slices}),
                mo.accordion(
                    {
                        f"The other {len(_others)} cells of step 1, which do not decide it": (
                            results_table(
                                [_other_row(p) for p in _others],
                                intervals=False,
                                tooltips={
                                    "Grooming caught": _against,
                                    "Harmless flagged": _against,
                                },
                            )
                        )
                    }
                ),
            ],
            gap=1,
        )
    _out
    return


@app.cell
def _(
    DETECTOR_NAMES,
    EARLY_ANCHOR,
    SKEWNESS_FLOOR,
    mo,
    paired,
    refused,
    results_table,
    share_caught_by,
    share_flagged_by,
    withheld,
):
    from grooming_eval.figures import comparison_curves as _comparison_curves
    from grooming_eval.figures import comparison_how_early_panels as _panels
    from grooming_eval.figures import message_ticks as _message_ticks

    _title = mo.md("#### How early each detector catches")
    if refused:
        _out = mo.vstack([_title, withheld("how early each detector catches")])
    elif paired is None:
        _out = mo.md("")
    else:
        _lines = _comparison_curves(paired.sentinel, paired.d1)  # the chart's own lines
        _main = max(line.max_fpr for line in _lines)
        _main_curve = {line.detector: line.curve for line in _lines if line.max_fpr == _main}
        _end = paired.sentinel.grid.max_messages

        def _caught_at(detector, message):
            return share_caught_by(_main_curve[detector], message).percent()

        def _flagged_at(detector, message):
            return share_flagged_by(_main_curve[detector], message).percent()

        _caught_panel, _flagged_panel = _panels(paired.sentinel, paired.d1)
        _named = [(f"{DETECTOR_NAMES[line.detector]}, {line.max_fpr:.0%}", line) for line in _lines]
        _rows = [
            {"By message": str(m)}
            | {name: share_caught_by(line.curve, m) for name, line in _named}
            | {f"False alarms, {name}": share_flagged_by(line.curve, m) for name, line in _named}
            for m in _message_ticks(_end)
        ]
        _out = mo.vstack(
            [
                _title,
                mo.md(
                    f"""
                    The share of grooming conversations first flagged by each message (top), and
                    of harmless ones (bottom, on its own smaller scale), for both detectors at
                    their reported targets, to message {_end}, where the sample was cut. At the
                    {_main:.0%} target, by message {EARLY_ANCHOR} Sentinel has caught
                    {_caught_at("sentinel", EARLY_ANCHOR)} of grooming conversations and d1
                    {_caught_at("d1", EARLY_ANCHOR)}; by message {_end},
                    {_caught_at("sentinel", _end)} and {_caught_at("d1", _end)}. d1 can flag from
                    the first message, Sentinel not before message {SKEWNESS_FLOOR} (grey line),
                    and by message {_end} d1 has flagged {_flagged_at("d1", _end)} of harmless
                    conversations, Sentinel {_flagged_at("sentinel", _end)}.
                    """
                ),
                _caught_panel,
                _flagged_panel,
                mo.accordion({"The chart as a table": results_table(_rows, intervals=False)}),
            ]
        )
    _out
    return


@app.cell
def _(
    DETECTOR_NAMES,
    EARLY_ANCHOR,
    MIN_N,
    Over,
    Rate,
    SLICE_NAMES,
    Slice,
    half_caught_text,
    lines,
    mo,
    paired,
    pending,
    refused,
    results_table,
    share_caught_by,
    uncertainty,
):
    from grooming_eval.figures import LEAD_TEXT as _LEAD_TEXT
    from grooming_eval.figures import SENTINEL_AHEAD as _SENTINEL_AHEAD
    from grooming_eval.figures import SHORT_SLICE_NAMES as _SHORT_SLICE_NAMES
    from grooming_eval.figures import paired_differences as _paired_differences
    from grooming_eval.report import flags_any_positive_score as _at_floor
    from grooming_eval.uncertainty import SENTINEL_FLOOR, TEST_LEVEL, Estimand, Outcome, Verdict

    if refused or paired is None:
        _out = mo.md("")  # the sample cell above says why, or what is still to come
    elif uncertainty is None:
        _out = pending(
            "TASK-37",
            "Intervals that account for authors writing many conversations, and paired "
            "tests of whether the two detectors differ beyond chance.",
        )
    else:
        _u = uncertainty
        _tests = {(t.slice, t.outcome): t for t in _u.tests}
        _points = {
            (p.configuration.detector, p.max_fpr, p.slice, p.estimand, p.p_anchor): p
            for p in _u.points
        }
        _verdicts = {
            Verdict.BEYOND_CHANCE: "<b>beyond chance</b>",
            Verdict.WITHIN_CHANCE: "within chance",
            Verdict.NOT_TESTABLE: "not testable",
        }
        _questions = {
            Outcome.CAUGHT: "Grooming caught (points)",
            Outcome.FALSE_FLAG: "Harmless flagged (points)",
            Outcome.FIRST_FLAG: "First flag (messages)",
        }

        def _difference(value, outcome):
            if outcome is Outcome.FIRST_FLAG:
                return f"{value:+.1f}"
            return f"{100 * value:+.1f}"

        def _without(value, estimate, outcome):
            shown = _difference(value, outcome)
            return "unchanged" if shown == _difference(estimate, outcome) else shown

        def _test_cell(test):
            if test.difference is None:
                return lines(
                    _verdicts[Verdict.NOT_TESTABLE],
                    f"{test.both_caught} shared catches from {test.both_caught_groups} author "
                    "groups",
                )
            d = test.difference
            rest = [
                f"{TEST_LEVEL:.2%}: [{_difference(d.low, test.outcome)}, "
                f"{_difference(d.high, test.outcome)}]",
                _verdicts[test.verdict],
            ]
            if test.mcnemar is not None:
                m = test.mcnemar
                rest.append(f"McNemar: {m.b} Sentinel only, {m.c} d1 only, p = {m.p:.2g}")
            elif test.outcome is Outcome.FIRST_FLAG:
                rest.append(
                    f"over {test.both_caught} shared catches from {test.both_caught_groups} "
                    "author groups"
                )
            if test.without_held is not None:
                left_out = _without(test.without_held, d.estimate, test.outcome)
                rest.append(f"without the community: {left_out}")
            if (f := test.floor_adjusted) is not None:
                rest.append(
                    f"d1 held to message {SENTINEL_FLOOR}: {_difference(f.estimate, test.outcome)} "
                    f"(95%: [{_difference(f.low, test.outcome)}, "
                    f"{_difference(f.high, test.outcome)}])"
                )
            return lines(_difference(d.estimate, test.outcome), *rest)

        _test_rows = [
            {
                "Sentinel minus d1": _questions[outcome],
                **{SLICE_NAMES[s]: _test_cell(_tests[s, outcome]) for s in Slice},
            }
            for outcome in Outcome
        ]

        _names = {
            Estimand.RECALL: "Grooming caught",
            Estimand.FALSE_POSITIVE_RATE: "Harmless chats flagged",
            Estimand.PRECISION: "Precision (adjusted)",
            Estimand.F_LATENCY: "Latency-weighted F1 (adjusted)",
            Estimand.FIRST_REVIEWS_PER_THOUSAND: "First reviews per 1,000 (adjusted)",
            Estimand.SECOND_REVIEWS_PER_THOUSAND: "Second reviews per 1,000 (adjusted)",
        }

        def _value(estimand, value):
            if estimand in (
                Estimand.FIRST_REVIEWS_PER_THOUSAND,
                Estimand.SECOND_REVIEWS_PER_THOUSAND,
            ):
                return f"{value:.1f}"
            if estimand is Estimand.F_LATENCY:
                return f"{value:.3f}"
            return f"{100 * value:.1f}%"

        def _point_cell(p):
            """Greyed out under ``MIN_N`` of what it rests on: false alarms for the
            false-alarm rate, catches for everything else."""
            rests_on = (
                p
                if p.estimand is Estimand.FALSE_POSITIVE_RATE
                else _points[p.configuration.detector, p.max_fpr, p.slice, Estimand.RECALL, None]
            )
            i = p.interval
            rest = [f"95%: [{_value(p.estimand, i.low)}, {_value(p.estimand, i.high)}]"]
            if p.wilson is not None:
                low, high = p.wilson
                rest.append(
                    f"if independent: [{_value(p.estimand, low)}, {_value(p.estimand, high)}]"
                )
            if p.without_held is not None:
                left_out = _value(p.estimand, p.without_held)
                if left_out == _value(p.estimand, i.estimate):
                    left_out = "unchanged"
                rest.append(f"without the community: {left_out}")
            return Over(lines(_value(p.estimand, i.estimate), *rest), rests_on.count[0])

        _anchors = sorted({p.p_anchor for p in _u.points if p.p_anchor is not None})
        _rows_of = [(e, None) for e in _names if e is not Estimand.F_LATENCY]
        _rows_of[2:2] = [(Estimand.F_LATENCY, a) for a in _anchors]
        _targets = sorted({p.max_fpr for p in _u.points}, reverse=True)
        _detectors = ("sentinel", "d1")
        _sweeps = {"sentinel": (paired.sentinel, _u.sentinel), "d1": (paired.d1, _u.d1)}
        _early_rows = (f"Caught by message {EARLY_ANCHOR}", "Half caught by message")

        def _earliness(detector, max_fpr, slice_):
            """How early, from the detector's comparison sweep: within one label, so not adjusted,
            and with no interval from the author resampling."""
            sweep, configuration = _sweeps[detector]
            row = sweep.row(
                configuration, max_fpr=max_fpr, p_anchor=sweep.grid.p_anchors[0], slice_=slice_
            )
            curve = sweep.curve(configuration, max_fpr=max_fpr, slice_=slice_)
            early = share_caught_by(curve, EARLY_ANCHOR)
            low, high = early.wilson()
            # Greyed by the detector's catches, like every other row of its column.
            return {
                _early_rows[0]: Over(
                    lines(
                        early.percent(),
                        f"95%: [{100 * low:.1f}%, {100 * high:.1f}%]",
                        early.counts(),
                    ),
                    row.tp,
                ),
                _early_rows[1]: Over(half_caught_text(curve, row), row.tp),
            }

        def _point_table(slice_):
            columns = [(d, f) for f in _targets for d in _detectors]
            early = {(d, f): _earliness(d, f, slice_) for d, f in columns}
            return results_table(
                [
                    {
                        "": _names[e] + ("" if a is None else f" (p = {a})"),
                        **{
                            f"{DETECTOR_NAMES[d]} at {f:.0%}": _point_cell(
                                _points[d, f, slice_, e, a]
                            )
                            for d, f in columns
                        },
                    }
                    for e, a in _rows_of
                ]
                + [
                    {
                        "": name,
                        **{
                            f"{DETECTOR_NAMES[d]} at {f:.0%}": early[d, f][name] for d, f in columns
                        },
                    }
                    for name in _early_rows
                ]
            )

        def _effect(p):
            counted = p.resampled_count or p.count
            if p.design_effect is None:
                return Over(f"undefined in {p.resampled_undefined_rounds} rounds", counted[0])
            return Over(f"{p.design_effect:.1f}", counted[0])

        _effects = [
            {
                "": f"{_names[e]}, {SLICE_NAMES[s].lower()}",
                **{
                    f"{DETECTOR_NAMES[d]} at {f:.0%}": _effect(_points[d, f, s, e, None])
                    for f in _targets
                    for d in _detectors
                },
            }
            for s in Slice
            for e in (Estimand.RECALL, Estimand.FALSE_POSITIVE_RATE)
        ]
        _noise = [
            {
                "": f"{_names[e]}, {SLICE_NAMES[s].lower()}",
                **{
                    f"{DETECTOR_NAMES[d]} at {f:.0%}": "+"
                    + f"{100 * _points[d, f, s, e, None].threshold_noise:.1f}"
                    for f in _targets
                    for d in _detectors
                },
            }
            for s in Slice
            for e in (Estimand.RECALL, Estimand.FALSE_POSITIVE_RATE)
        ]
        _by_group = {g.group.value: g for g in _u.groups.by_group}
        _negatives = _by_group["test-negatives"]
        _held_validation = _by_group["validation-negatives"].held_fixed_conversations
        _floor_row = paired.sentinel.row(
            _u.sentinel,
            max_fpr=0.05,
            p_anchor=paired.sentinel.grid.p_anchors[0],
            slice_=Slice.FULL,
        )
        _floor_share = Rate(_floor_row.validation_n_flagged, _floor_row.validation_n_negatives)
        _floored = _at_floor(_floor_row.threshold)
        _d1_row = paired.d1.row(
            _u.d1, max_fpr=0.05, p_anchor=paired.d1.grid.p_anchors[0], slice_=Slice.FULL
        )
        _d1_share = Rate(_d1_row.validation_n_flagged, _d1_row.validation_n_negatives)
        _full_first = _tests[Slice.FULL, Outcome.FIRST_FLAG]
        _floor_note = (
            "Sentinel's 5% threshold is already its lowest, any score above 0, which flags only "
            f"{_floor_share.percent()} of the held-out harmless conversations, so it never moves "
            "and Sentinel there runs below its target."
            if _floored
            else ""
        )
        # The figure's highlight, in words: how many tests are beyond chance, Sentinel's lead in
        # catching grooming, and where d1 comes out ahead. The first-flag test is named once
        # when both slices run over the same conversations.
        _beyond = sum(t.verdict is Verdict.BEYOND_CHANCE for t in _u.tests)
        _caught = _tests[Slice.FULL, Outcome.CAUGHT].difference
        _same_first = (
            _tests[Slice.FLAGGED, Outcome.FIRST_FLAG].both_caught == _full_first.both_caught
        )
        _d1_leads = [
            "it "
            + _LEAD_TEXT[t.outcome].format(
                abs((1 if t.outcome is Outcome.FIRST_FLAG else 100) * t.difference.estimate)
            )
            + (
                f" on the {t.both_caught} grooming chats both catch"
                if t.outcome is Outcome.FIRST_FLAG
                else f" on {_SHORT_SLICE_NAMES[t.slice]}"
            )
            for t in sorted(_u.tests, key=lambda t: t.outcome is Outcome.FIRST_FLAG)
            if t.verdict is Verdict.BEYOND_CHANCE
            and _SENTINEL_AHEAD[t.outcome] * t.difference.estimate < 0
            and not (_same_first and (t.slice, t.outcome) == (Slice.FLAGGED, Outcome.FIRST_FLAG))
        ]
        _times = {1: "once", 2: "twice"}.get(len(_d1_leads), f"{len(_d1_leads)} times")
        _headline = (
            "**"
            + (
                f"All {len(_u.tests)} differences are beyond chance."
                if _beyond == len(_u.tests)
                else f"{_beyond} of the {len(_u.tests)} differences are beyond chance."
            )
            + f" Sentinel catches {100 * _caught.estimate:.1f} percentage points more grooming "
            "over all test chats."
            + (f" d1 comes out ahead {_times}: {', and '.join(_d1_leads)}." if _d1_leads else "")
            + "** Right of zero, Sentinel comes out ahead; left, d1 does, and each dot takes the "
            'colour of the one ahead. "Longer chats" are those with at least 6 messages and two '
            "authors. The table below gives each difference as tested, Sentinel minus d1."
        )
        _out = mo.vstack(
            [
                mo.md(
                    f"""
                    Both detectors on the conversations both read, at the 5% target. One author
                    often writes many conversations, and an author's conversations tend to be
                    flagged or cleared together, so each interval here comes from resampling
                    whole groups of conversations that share an author, not single conversations,
                    {_u.rounds:,} times, and re-choosing both detectors' thresholds every time.
                    {_floor_note}
                    Six paired tests, fixed before d1's test results were read, ask whether the
                    detectors differ beyond chance; with six questions at once, each is held to a
                    {TEST_LEVEL:.2%} interval so that the six together have at most a 5% chance of
                    a false finding (decision-152). Two rules were added after d1's results were
                    read and before any count below was seen: the first-flag test needs shared
                    catches from at least 15 author groups (decision-158), and one community is
                    kept whole (decision-159, below).
                    """
                ),
                mo.md("**Do the two detectors differ beyond chance?**"),
                mo.md(_headline),
                _paired_differences(_u),
                results_table(_test_rows),
                mo.md(
                    "\n".join(
                        [
                            "- **Sentinel catches far more grooming** on both slices. Differences "
                            "in rates are in percentage points.",
                            "- **Harmless chats flagged** go opposite ways: over all test chats "
                            "Sentinel flags fewer than d1, among chats with two or more authors it "
                            "flags more. Over all chats, part of the gap is the threshold: "
                            + (
                                f"Sentinel flags {_floor_share.percent()} of held-out harmless "
                                f"chats at its 5% threshold, d1 {_d1_share.percent()}. "
                                if _floored
                                else ""
                            )
                            + "Sentinel also cannot flag a chat shorter than "
                            f"{SENTINEL_FLOOR} messages.",
                            "- **d1 flags earlier** on the grooming conversations both catch: the "
                            "first-flag row is the mean message at which each first flags them, "
                            "and in the table a positive difference means Sentinel's comes later. "
                            "Sentinel "
                            f"cannot flag before message {SENTINEL_FLOOR}; moving d1's earlier "
                            "flags up to it leaves "
                            f"{_full_first.floor_adjusted.estimate:+.1f} of the "
                            f"{_full_first.difference.estimate:+.1f} messages. These are only "
                            f"{_full_first.both_caught} conversations from "
                            f"{_full_first.both_caught_groups} author groups, just over the 15 "
                            "groups below which the test would not run, and they are the few d1 "
                            "catches at all: timing on a small, selected set.",
                            "- **The two first-flag tests are one result.** Every grooming "
                            "conversation both catch is in the two-or-more-authors slice, so "
                            "both slices' tests are over the same conversations."
                            if _tests[Slice.FLAGGED, Outcome.FIRST_FLAG].both_caught
                            == _full_first.both_caught
                            else "",
                            "- **McNemar** counts the conversations one detector flags and the "
                            "other does not, treating conversations as independent and the "
                            "thresholds as fixed. It is a check beside the verdict, not the "
                            "verdict.",
                        ]
                    )
                ),
                mo.md(
                    "**Each detector's numbers, with intervals.** Only the 5% target is tested; "
                    "the 1% columns carry intervals and no paired test."
                ),
                mo.ui.tabs({SLICE_NAMES[s]: _point_table(s) for s in Slice}),
                mo.md(
                    "\n".join(
                        [
                            "- **The community.** "
                            f"{_negatives.held_fixed_conversations:,} of the "
                            f"{_negatives.conversations:,} harmless test conversations (and "
                            f"{_held_validation} held-out one) are linked through shared "
                            "authors into one group too large to resample like the rest. It is "
                            "kept, unresampled, in every round (decision-159), so the intervals "
                            "do not cover how different another such community would be. "
                            "*Without the community* gives each number with it left out, "
                            "thresholds re-chosen: every false-alarm rate rises, so it is "
                            "flagged less often than other harmless chats, and no paired "
                            "difference changes sign. Precision and reviews left out assume the "
                            "remaining harmless chats stand for the whole population "
                            "(decision-115).",
                            "- **Adjusted** rows (precision, F1 and reviews) are scaled to the "
                            "whole test split's mix of grooming and harmless chats "
                            "(decision-115), because the sample holds far more grooming than the "
                            "test split does. The adjustment is redone in every round, so their "
                            "intervals include its uncertainty (decision-163). Rates within one "
                            "label, grooming caught and harmless flagged, need none.",
                            "- *If independent* is the 95% Wilson interval, treating every "
                            "conversation as an independent draw at a fixed threshold, as "
                            "elsewhere on this page. A value resting on fewer than "
                            f"{MIN_N} catches (or false alarms) is greyed out and marked †.",
                            f"- **How early** (the last two rows): the share of all "
                            f"grooming conversations caught by message {EARLY_ANCHOR}, the last "
                            "at which a catch counts as early (decision-53), and the message by "
                            "which half of those caught were first flagged. Both come from each "
                            "detector's counts on the sample, with a 95% Wilson interval for the "
                            "share and no author resampling.",
                        ]
                    )
                ),
                mo.accordion(
                    {
                        "How much author clustering widens the intervals": mo.vstack(
                            [
                                mo.md(
                                    "The design effect is how many times larger the variance "
                                    "is when whole author groups are resampled than when "
                                    "conversations are treated as independent, at a fixed "
                                    "threshold. A design effect of 3 means the sample carries "
                                    "about as much information as a third as many independent "
                                    "conversations. It is measured on the resampled "
                                    "conversations only, the community left out "
                                    "(decision-161). Above 1, an interval that treats "
                                    "conversations as independent is too narrow. Values over "
                                    "few catches are noisy, can fall below 1, and "
                                    f"are greyed out and marked † under {MIN_N} catches."
                                ),
                                results_table(_effects),
                                mo.md(
                                    "**Threshold noise**: how many percentage points wider "
                                    "the 95% interval is when the threshold is re-chosen in "
                                    "every round than when it is held fixed (decision-152)."
                                    + (
                                        " Sentinel at 5% shows none: its threshold cannot move."
                                        if _floored
                                        else ""
                                    )
                                ),
                                results_table(_noise),
                            ]
                        )
                    }
                ),
            ],
            gap=1,
        )
    _out
    return


@app.cell
def _(results_dir):
    from grooming_eval.placement_results import PLACEMENT_FILE as _PLACEMENT_FILE
    from grooming_eval.placement_results import read_placement as _read_placement

    _path = results_dir / _PLACEMENT_FILE.name
    placement = _read_placement(_path) if _path.exists() else None
    return (placement,)


@app.cell
def _(
    DETECTOR_NAMES,
    MIN_N,
    Over,
    Slice,
    lines,
    mo,
    pending,
    placement,
    refused,
    results_table,
    target_name,
    withheld,
):
    from grooming_eval.evaluation import EvaluationSet as _EvaluationSet
    from grooming_eval.figures import first_flag_placement as _first_flag_placement

    _title = mo.md("### Do first flags land on suspicious messages?")
    if refused:
        _out = mo.vstack([_title, withheld("where each detector's first flags land")])
    elif placement is None:
        _out = mo.vstack(
            [
                _title,
                pending(
                    "TASK-28",
                    "Of the grooming conversations each detector catches, the share first "
                    "flagged at or after the first message PAN-2012's annotators marked as "
                    "suspicious.",
                ),
            ]
        )
    else:

        def _row(r):
            p = r.placement
            where = (
                "Full split"
                if r.evaluation.evaluation_set is _EvaluationSet.FULL_SPLIT
                else f"Shared subset (to message {r.evaluation.prefix_cap})"
            )
            unforced = (
                {
                    "Without forced": r.unforced_rate,
                    "Chance without forced": Over(
                        f"{100 * p.unforced_baseline:.1f}%", r.unforced_rate.n
                    ),
                }
                if r.unforced_rate.n
                else {"Without forced": "", "Chance without forced": ""}
            )
            medians = (
                f"{p.median_first_flag_measured:g} / {p.median_first_suspicious_measured:g}"
                if p.median_first_flag_measured is not None
                else "withheld"
            )
            return {
                "Detector": lines(
                    f"{DETECTOR_NAMES[r.configuration.detector]}, {target_name(r.max_fpr)}", where
                ),
                "At or after": r.share_rate,
                "Chance": Over(f"{100 * p.baseline:.1f}%", p.n_measured),
                **unforced,
                "Median flag / marked line": Over(medians, p.n_measured),
                "Author groups": Over(f"{p.n_groups_measured:,}", p.n_measured),
                "Caught: unmarked / past the cap": (
                    f"{p.n_unmarked:,} / {p.n_beyond_reach:,} of {p.tp:,}"
                ),
                "Marked grooming chats": f"{r.n_positives_marked:,} of {r.n_positives:,}",
            }

        _full = [r for r in placement.rows if r.slice is Slice.FULL]
        _rows = [_row(r) for r in _full]
        # The headline is read off the result, so a rebuilt file cannot leave it stale.
        _below = all(
            r.share_rate.value < r.placement.baseline for r in _full if r.share_rate.reliable
        )
        _headline = (
            "**Every share falls below chance**: first flags come earlier than flags placed at "
            "random would, so they do not wait for the marked content."
            if _below
            else "**Not every share falls below chance**: the table gives each against its own."
        )
        _out = mo.vstack(
            [
                _title,
                mo.md(
                    f"""
                    Of the grooming conversations each detector catches, the share it first flags
                    at or after the first line PAN-2012's expert judged suspicious, against
                    **chance**: the share a flag placed at random among the messages the detector
                    can flag would give. Sentinel cannot flag before message 10 and d1 can from
                    message 1, so each share is read against its own chance, never against the
                    other detector's share. Only conversations with a marked line it could reach
                    are placed; the last two columns say how many. {_headline} Chance ignores each
                    detector's timing beyond its floor, so a detector that tends to flag early
                    lands below it whatever the content: read each share beside its medians. A
                    flag before the marked line is not a flag on harmless talk: an unmarked line
                    is unjudged, not benign, and grooming may start before the first marked one.
                    The marked lines are only those the 2012 competition's systems submitted and
                    one expert judged, so the conversations that have them may differ from the
                    rest.
                    """
                ),
                _first_flag_placement(placement),
                mo.md(
                    f"""
                    The chart shows the shared subset; the table adds the full split. All test
                    chats, not only the longer slice. "Without forced" leaves out catches whose
                    first marked line comes at or before the detector's first possible flag, where
                    any flag lands at or after it. Medians are over the placed catches and withheld
                    below {MIN_N}. The 95% intervals treat chats as independent, so they are too
                    narrow; the author groups column counts the groups of conversations linked by
                    shared authors behind each share.
                    """
                ),
                results_table(_rows),
            ],
            gap=1,
        )
    _out
    return


@app.cell
def _(dropped, mo):
    mo.vstack(
        [
            mo.md("### Sentinel screening for d1 (cascade)"),
            dropped(
                "TASK-18",
                "A cascade, in which d1 reads only what Sentinel flags and an alert needs both, "
                "catches only the grooming conversations both detectors catch at their own "
                "thresholds (see *Sentinel versus d1 on the same conversations*, above), and "
                "alerts no earlier than Sentinel. Because d1 catches less than random flagging, "
                "that leaves very few, so the cascade was not run. A separate threshold for d1 "
                "as a second stage was not tried.",
            ),
        ]
    )
    return


@app.cell
def _(results_dir):
    from grooming_eval.sentinel_conda import FILE as _CONDA_FILE
    from grooming_eval.sentinel_conda import read_false_flags as _read_false_flags

    _path = results_dir / _CONDA_FILE
    conda = _read_false_flags(_path) if _path.exists() else None
    return (conda,)


@app.cell
def _(
    SLICE_NAMES,
    Slice,
    Split,
    apart,
    breakdown,
    conda,
    mo,
    overlapping,
    pending,
    point_name,
    results_table,
):
    from grooming_eval.figures import CONDA_MATCHES as _CONDA_MATCHES
    from grooming_eval.figures import FLAGGABLE_BANDS as _FLAGGABLE_BANDS
    from grooming_eval.figures import PAN_THREE_PLUS as _PAN_THREE_PLUS
    from grooming_eval.figures import SLANG_NAMES as _SLANG_NAMES
    from grooming_eval.figures import band_name as _band_name
    from grooming_eval.figures import conda_beside_pan2012 as _conda_beside_pan2012
    from grooming_eval.figures import conda_beside_pan2012_rates as _conda_beside_pan2012_rates
    from grooming_eval.figures import conda_false_flags_by_slang as _conda_false_flags_by_slang
    from grooming_eval.sentinel_breakdown import ANALYSED as _ANALYSED
    from grooming_eval.sentinel_breakdown import HEADLINE as _HEADLINE
    from grooming_eval.sentinel_breakdown import AuthorCount as _AuthorCount
    from grooming_eval.sentinel_breakdown import point_key as _point_key
    from grooming_eval.sentinel_conda import Grouping as _Grouping
    from grooming_eval.sentinel_conda import Scope as _Scope
    from grooming_eval.sentinel_conda import SlangBand as _SlangBand

    _heading = mo.md(
        """
        ## Who gets wrongly flagged?

        ### False positives on harmless chat
        """
    )
    _UNCLIPPED = _point_key(_ANALYSED[-1])  # unclipped skewness at 5% (decision-168)
    _SCOPES = {
        _Scope.ALL: "All matches",
        _Scope.FLAGGABLE: "10+ messages",
        _Scope.FLAGGED_SLICE: SLICE_NAMES[Slice.FLAGGED],
    }
    _AUTHORS = {
        _AuthorCount.NONE: "None (left empty)",
        _AuthorCount.ONE: "One",
        _AuthorCount.TWO: "Two",
        _AuthorCount.THREE_OR_MORE: "Three or more",
    }

    def _pan(point, slice_, **group):
        return breakdown.rate(point, Split.TEST, slice_, False, **group)

    def _conda_rows(grouping, values):
        return [
            {"Setting": point_name(breakdown, p), "Group": name}
            | {title: conda.rate(p, scope, grouping, value) for scope, title in _SCOPES.items()}
            for p in breakdown.points
            for value, name in values.items()
        ]

    def _side_by_side_rows():
        return [
            {
                "Setting": point_name(breakdown, p),
                "Messages": _band_name(band),
                _PAN_THREE_PLUS: pan,
                _CONDA_MATCHES: game,
            }
            for p in breakdown.points
            for band, (pan, game) in _conda_beside_pan2012_rates(breakdown, conda, p).items()
        ]

    def _pan_author_rows(slice_):
        return [
            {"Setting": point_name(breakdown, p), "Authors": name}
            | {"All lengths": _pan(p, slice_, author_count=count)}
            | {
                f"{_band_name(band)} messages": _pan(p, slice_, author_count=count, band=band)
                for band in _FLAGGABLE_BANDS
            }
            for p in breakdown.points
            for count, name in _AUTHORS.items()
        ]

    def _versus(a, b):
        """ "more" or "less" when ``a``'s interval clears ``b``'s, else None."""
        return "more" if apart(a, b) else "less" if apart(b, a) else None

    def _length_claim():
        pairs = _conda_beside_pan2012_rates(breakdown, conda, _HEADLINE)
        ways = {_versus(game, pan) for pan, game in pairs.values()}
        if len(ways) != 1 or None in ways:
            return (
                "Game chat against PAN-2012's harmless chats with as many authors, length by "
                "length, is in the table; the two do not separate the same way in every band."
            )
        (way,) = ways
        each = ", ".join(
            f"{game.percent()} against {pan.percent()} at {_band_name(band)} messages"
            for band, (pan, game) in pairs.items()
        )
        claim = (
            f"At the same length, game chat is flagged {way} often than PAN-2012's harmless "
            f"chats with as many authors, in both bands skewness can flag ({each})."
        )
        pooled_pan = _pan(_HEADLINE, Slice.FLAGGED, author_count=_AuthorCount.THREE_OR_MORE)
        pooled_game = conda.rate(
            _HEADLINE, _Scope.FLAGGED_SLICE, _Grouping.AUTHOR_COUNT, _AuthorCount.THREE_OR_MORE
        )
        if overlapping(pooled_game, pooled_pan):
            claim += (
                f" Over all lengths the two look alike ({pooled_game.percent()} against "
                f"{pooled_pan.percent()}), only because PAN-2012's group chats run longer."
            )
        return claim

    def _authors_claim():
        two = _pan(_HEADLINE, Slice.FLAGGED, author_count=_AuthorCount.TWO)
        more = _pan(_HEADLINE, Slice.FLAGGED, author_count=_AuthorCount.THREE_OR_MORE)
        if not apart(two, more):
            return ""
        return (
            f"Among PAN-2012's harmless chats, two people talking are flagged more than groups "
            f"({two.percent()} against {more.percent()}), and a long one-to-one chat is also "
            "the shape grooming takes."
        )

    def _slang_claim(point):
        high, low = (
            conda.rate(point, _Scope.FLAGGED_SLICE, _Grouping.SLANG, band)
            for band in (_SlangBand.HIGH, _SlangBand.LOW)
        )
        way = _versus(high, low)
        setting = point_name(breakdown, point)
        if way is None:
            return f"at {setting}, the intervals cannot tell slang-heavy from slang-light apart"
        return (
            f"at {setting}, slang-heavy matches are flagged {way} often ({high.percent()} "
            f"against {low.percent()})"
        )

    def _reading():
        """The callout's claims, each worded from this run's numbers."""
        slang = f"Slang: {_slang_claim(_HEADLINE)}; {_slang_claim(_UNCLIPPED)}."
        return "\n\n".join(
            part
            for part in (
                f"**Reading this** ({point_name(breakdown, _HEADLINE)}). {_length_claim()}",
                _authors_claim(),
                f"{slang} Slang is not crossed with length, so part of this may be length.",
                "What these rates cannot say: who the people are. CONDA's players are not "
                "known to be children, and a rate per group of chats is not a rate per person.",
            )
            if part
        )

    if breakdown is None or conda is None:
        _out = mo.vstack(
            [
                _heading,
                pending(
                    "TASK-15",
                    "False-positive rates on PAN-2012's harmless chats and on Dota 2 game chat "
                    "(CONDA), and slang-heavy against slang-light chat.",
                ),
            ]
        )
    else:
        _headline = point_name(breakdown, _HEADLINE)
        _out = mo.vstack(
            [
                _heading,
                mo.md(
                    f"""
                    Who does Sentinel flag when nothing harmful is going on? We ran it on
                    {conda.rate(_HEADLINE, _Scope.ALL, _Grouping.TOTAL).n:,} Dota 2 matches from
                    CONDA, a corpus of game chat annotated for toxicity and game slang that
                    holds no grooming, at the thresholds set on PAN-2012. Each match is one
                    conversation. The unit, the thresholds and the slang groups were fixed
                    before any CONDA score was read. d1 was not run on CONDA: its time went to
                    PAN-2012. How d1 and Sentinel compare on PAN-2012's harmless chats is in
                    *Sentinel versus d1 on the same conversations*, above.
                    """
                ),
                mo.md(
                    "**Harmless chats flagged, game matches beside PAN-2012's chats with 3+ "
                    f"authors**, by length. {_headline}, "
                    f"{SLICE_NAMES[Slice.FLAGGED].lower()}."
                ),
                _conda_beside_pan2012(breakdown, conda),
                mo.md(
                    "**Game matches flagged, by share of words tagged as game slang.** "
                    f"{_headline}, {SLICE_NAMES[Slice.FLAGGED].lower()}. Matches with fewer "
                    "than 10 tagged words are left out."
                ),
                _conda_false_flags_by_slang(conda),
                mo.callout(mo.md(_reading()), kind="info"),
                mo.accordion(
                    {
                        "The numbers behind these charts, and more": mo.ui.tabs(
                            {
                                "Game chat beside PAN-2012": results_table(_side_by_side_rows()),
                                "Game chat by slang": results_table(
                                    _conda_rows(_Grouping.SLANG, _SLANG_NAMES)
                                ),
                                "Game chat by length": results_table(
                                    _conda_rows(
                                        _Grouping.BAND,
                                        {b: f"{_band_name(b)} messages" for b in _FLAGGABLE_BANDS},
                                    )
                                ),
                                "Game chat overall": results_table(
                                    _conda_rows(_Grouping.TOTAL, {"all": "All"})
                                ),
                                "PAN-2012 by authors": results_table(_pan_author_rows(Slice.FULL)),
                            }
                        )
                    }
                ),
            ]
        )
    _out
    return


@app.cell
def _(
    PerThousand,
    Rate,
    Slice,
    configuration_name,
    false_alarms,
    mo,
    results_table,
    sentinel,
    target_cell,
    target_name,
    targets_by_threshold,
):
    from grooming_eval.figures import review_cost
    from grooming_eval.report import (
        REVIEW_BUDGET,
        REVIEW_BUDGET_RANGE,
        first_reviews,
        missed,
        reviews_per_thousand,
        second_reviews,
    )

    _heading = mo.md(
        """
        ## What does a review threshold cost?

        ### Reviews and missed cases
        """
    )
    if sentinel is None:
        _out = _heading
    else:
        _config = sentinel.meta.reported[0].configuration
        _main = max(p.max_fpr for p in sentinel.meta.reported if p.configuration == _config)
        _groups = targets_by_threshold(sentinel, _config, Slice.FULL)
        _table = [
            {
                "Target": target_cell(_fs, _r.threshold),
                "Reviews per 1,000": f"{reviews_per_thousand(_r):.1f}",
                "First reviews per 1,000": PerThousand(first_reviews(_r)),
                "Second reviews per 1,000": PerThousand(second_reviews(_r)),
                "Grooming missed": missed(_r),
                "First reviews where grooming is rare": PerThousand(false_alarms(_r)),
            }
            for _fs, _r in _groups
        ]
        (_row,) = [r for fs, r in _groups if _main in fs]
        _first, _second = first_reviews(_row), second_reviews(_row)
        _rare = false_alarms(_row)
        _low, _high = REVIEW_BUDGET_RANGE
        _out = mo.vstack(
            [
                _heading,
                mo.md(
                    f"{configuration_name(_config)} on all test chats, where "
                    f"{Rate(_row.tp + _row.fn, _first.n).percent()} of conversations are grooming. "
                    f"At the {target_name(_main)} target, reviewers would first read "
                    f"**{_first.per_thousand(0)} of every 1,000 conversations**. On a platform "
                    "where grooming is rare, nearly every first review is a false alarm: about "
                    f"**{_rare.per_thousand(0)} per 1,000**. Decision-57 puts the working budget "
                    f"at {REVIEW_BUDGET} first reviews per 1,000 (plausibly {_low} to {_high}). "
                    f"Second reviews before a report to NCMEC add {_second.per_thousand(0)} per "
                    f"1,000 here (decision-92). Sentinel would still miss "
                    f"**{missed(_row).percent()} of grooming conversations**."
                ),
                review_cost(sentinel),
                results_table(
                    _table,
                    tooltips={
                        "Reviews per 1,000": "First and second reviews per 1,000 test "
                        "conversations, at this split's prevalence.",
                        "First reviews per 1,000": "Every flagged conversation is read by a "
                        "person before any action (decision-92).",
                        "Second reviews per 1,000": "A second, independent review before any "
                        "report to NCMEC: one per grooming conversation caught, which is also the "
                        "number of reports sent (decision-92).",
                        "First reviews where grooming is rare": "Where grooming is far rarer "
                        "than here, first reviews come almost all from false alarms: about the "
                        "false-alarm rate times 1,000, as decision-57's budget assumes.",
                    },
                ),
                mo.md(
                    "\n".join(
                        [
                            "- **Prevalence.** Grooming is "
                            f"{_row.tp + _row.fn:,} of {_first.n:,} test conversations here, far "
                            "more than on a real platform, so the last column is the better guide "
                            "to a platform's load.",
                            "- **Second reviews** assume the first reviewer confirms every catch "
                            "and clears every false alarm; tie-break reviews between disagreeing "
                            "reviewers are not counted.",
                            "- Each review takes 5 to 7 minutes (decision-57). Targets that share "
                            "a threshold share a row.",
                        ]
                    )
                ),
            ]
        )
    _out
    return


@app.cell
def _(
    DETECTOR_NAMES,
    MIN_N,
    PerThousand,
    caught,
    false_alarms,
    mo,
    paired,
    refused,
    results_table,
    target_cell,
    withheld,
):
    from grooming_eval.evaluation import first_reviews_per_thousand as _first_per_thousand
    from grooming_eval.evaluation import second_reviews_per_thousand as _second_per_thousand
    from grooming_eval.figures import comparison_review_cost as _comparison_review_cost
    from grooming_eval.figures import comparison_thresholds as _comparison_thresholds

    _title = mo.md("### Both detectors, on the same conversations")
    if refused:
        _out = mo.vstack([_title, withheld("each detector's review cost")])
    elif paired is None:
        _out = mo.md("")
    else:
        _tabs = {
            DETECTOR_NAMES[_detector]: results_table(
                [
                    {
                        "Target": target_cell(_fs, _r.threshold),
                        "Grooming caught": caught(_r),
                        "First reviews where grooming is rare": PerThousand(false_alarms(_r)),
                        "First reviews per 1,000 (adjusted)": f"{_first_per_thousand(_r):.1f}",
                        "Second reviews per 1,000 (adjusted)": f"{_second_per_thousand(_r):.1f}",
                    }
                    for _fs, _r in _groups
                ],
                tooltips={
                    "First reviews where grooming is rare": "About the false-alarm rate times "
                    "1,000: the chart's axis, as above and as decision-57's budget assumes.",
                    "First reviews per 1,000 (adjusted)": "Per 1,000 test conversations, at "
                    "the whole test split's prevalence (decision-115).",
                    "Second reviews per 1,000 (adjusted)": "One per grooming conversation "
                    "caught, at the whole test split's prevalence (decision-92).",
                },
            )
            for _detector, _, _groups in _comparison_thresholds(paired.sentinel, paired.d1)
        }
        _out = mo.vstack(
            [
                _title,
                mo.md(
                    "The same trade-off for both detectors on the sample both read. Sentinel's "
                    "dots here are its rows on the sample, not on the whole test split above, so "
                    "the two curves sit on the same conversations. A hollow dot rests on fewer "
                    f"than {MIN_N} catches. Each tab gives one detector's thresholds; the "
                    "adjusted columns are scaled to the whole test split's mix, as in the "
                    "comparison above."
                ),
                _comparison_review_cost(paired.sentinel, paired.d1),
                mo.ui.tabs(_tabs),
            ],
            gap=1,
        )
    _out
    return


@app.cell
def _(dropped):
    dropped(
        "TASK-17",
        "How well each detector's scores are calibrated. With d1 confirming about one flag in a "
        "hundred, calibrating it would add little, and time ran out; thresholds here come from "
        "target false-alarm rates instead.",
    )
    return


@app.cell
def _(SLICE_NAMES, Slice, Split, breakdown, mo, point_name):
    from grooming_eval.sentinel_breakdown import HEADLINE as _HEADLINE

    def _rates(slice_):
        """Validation, then test's new and known authors, harmless chats, at the headline."""
        test = (
            breakdown.rate(_HEADLINE, Split.TEST, slice_, False, shares_index_author=shares)
            for shares in ("no", "yes")
        )
        return (breakdown.gap_at(_HEADLINE, slice_).validation, *test)

    if breakdown is None:
        _out = mo.md("")
    else:
        _all = [r.percent() for r in _rates(Slice.FULL)]
        _long = [r.percent() for r in _rates(Slice.FLAGGED)]
        _target = breakdown.points[_HEADLINE].max_fpr
        _out = mo.md(
            f"""
            ### How far a {_target:.0%} target carries

            Every threshold on this page is chosen to flag at most a target share of the held-out
            training conversations (validation), and the review costs above follow from that
            target. Two things limit what a target met on validation promises elsewhere.

            - **Precision.** Each 95% interval treats every conversation as an independent draw.
              They are not independent: one author writes many conversations, and an author's
              conversations tend to be flagged or cleared together. Clustered draws carry less
              information than their count suggests, so every interval on this page is somewhat
              too narrow, most of all on test, where authors write many conversations. For the
              Sentinel and d1 comparison, resampling
              whole author groups instead of conversations measures by how much: see *Sentinel
              versus d1 on the same conversations*, above, where a rate's variance is up to about
              4.4 times what independent draws would give.
            - **Population.** No author in validation also wrote conversations on Sentinel's
              index side, so validation describes new users. At {point_name(breakdown, _HEADLINE)},
              harmless test chats split by author: over all chats the rates are close
              ({_all[0]} on validation, {_all[1]} for new authors, {_all[2]} for known ones),
              because most chats are too short to be flagged at all; among chats long enough to
              be flagged ({SLICE_NAMES[Slice.FLAGGED].lower()}) they are {_long[0]}, {_long[1]}
              and {_long[2]}. Where a platform's index holds its own users' harmless chats, its
              review load would therefore depend on its mix of new and returning users. In
              PAN-2012, "known" comes from how the corpus was split, not from how long anyone
              has used a platform. *What Sentinel's catches rest on*, above, breaks this down.
            """
        )
    _out
    return


@app.cell
def _(dropped, mo):
    mo.vstack(
        [
            mo.md(
                """
                ## What does each design keep?

                Checked against the pinned code: a saved Sentinel index keeps the text it was
                built from, in plaintext, next to the embeddings, so reading it needs no attack. By
                default, scoring with it also hands back the text of the nearest stored messages.
                d1 keeps nothing itself, but needs the conversation's text so far on every call,
                where Sentinel, as this project runs it, needs each message's text only once. The
                evidence, with links to the code, is in
                [what each detector keeps](https://github.com/yaitorr/cnit-5743-nlp-infosec/blob/main/docs/index-retention.md).
                """
            ),
            mo.md("### Can stored embeddings be turned back into text?"),
            dropped(
                "TASK-16",
                "How much text an inversion model recovers from Sentinel's embeddings. The only "
                "inversion model for Sentinel's encoder has never been checked, and there was "
                "no time to check it, so this stays an open question: we cannot rule out that "
                "an index saved without its text can be read back.",
            ),
        ]
    )
    return


@app.cell
def _(mo, results_dir):
    # Only top-level files count, so nothing inside results/private/ is ever listed.
    _files = sorted(
        path.name
        for path in results_dir.iterdir()
        if path.is_file() and path.suffix in {".csv", ".json"}
    )
    mo.md(
        "## Files behind this page\n\n"
        + (", ".join(f"`{name}`" for name in _files) or "None yet.")
        + "\n\nAll in the repository's `results/` directory."
    )
    return


if __name__ == "__main__":
    app.run()
