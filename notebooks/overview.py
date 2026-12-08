"""Results overview: the static page published to GitHub Pages.

Rules for any notebook that gets exported (the site is PUBLIC); see AGENTS.md:
  * Read only aggregate files from results/ -- never data/ or artifacts/.
  * Never display raw chat text, not even a "sample message".
  * Code is stripped from the export (--no-include-code). Opt a cell in with
    mo.show_code(...) only when it strengthens a point or informs the reader.

Layout (decision-39, TASK-11 AC #9): one section per question of the project brief, one subsection
per experiment task. A task fills its subsection when it lands; until then the subsection says what
it will show. Results are read from committed sweeps through grooming_eval.evaluation.read_sweep,
so every detector's file is read the same way.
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

    return (pending,)


@app.cell
def _(mo):
    mo.md(
        """
        # Catching grooming early, and what it costs kids' privacy

        Roblox Sentinel and Liquid AI d1-omni-600M, run on the same PAN-2012 conversations. The
        datasets can't be redistributed, so this page shows **aggregate results only**: counts,
        rates and curves, never a conversation. Methods and conclusions are in the final report.

        Every threshold is chosen on held-out training conversations for a target false-positive
        rate (5% preferred; 2.5%, 10% and 1% alongside) and then applied unchanged to the test
        split. A value computed over fewer than 10 conversations is greyed out: it is mostly noise.
        """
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
def _(mo, pending, results_dir):
    _sweep = results_dir / "sentinel_pan2012_sweep.json"
    _intro = mo.md(
        """
        ### Sentinel (index matching)

        Sentinel's default score (skewness over every message so far) and a sensitivity run
        (mean of the three highest message scores), which has no 10-message minimum.
        """
    )
    if _sweep.exists():
        _body = mo.md("_Results are being added (TASK-11)._")
    else:
        _body = pending(
            "TASK-11",
            "Latency-weighted F1 and recall at each target false-positive rate, and the share of "
            "grooming conversations caught by each message count.",
        )
    mo.vstack([_intro, _body])
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md("### d1-omni-600M (question answering)"),
            pending(
                "TASK-13",
                "The same metrics for d1, at thresholds chosen on the same held-out conversations, "
                "so the two detectors can be compared row by row.",
            ),
        ]
    )
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md("### Do first flags land on suspicious messages?"),
            pending(
                "TASK-28",
                "Of the grooming conversations each detector catches, the share first flagged at "
                "or after the first message PAN-2012's annotators marked as suspicious. Only test "
                "conversations with such a mark count; the rest are reported separately.",
            ),
        ]
    )
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md("### Sentinel screening for d1 (cascade)"),
            pending(
                "TASK-18, if time allows",
                "Whether letting d1 look only at what Sentinel flags keeps the catches and cuts "
                "the false alarms, compared with each detector alone.",
            ),
        ]
    )
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md(
                """
                ## Who gets wrongly flagged?

                ### False positives on harmless chat
                """
            ),
            pending(
                "TASK-15",
                "False-positive rates at the operating threshold on PAN-2012's non-grooming "
                "conversations and on Dota 2 game chat (CONDA), and slang-heavy versus "
                "standard-English chat compared.",
            ),
        ]
    )
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md(
                """
                ## What does a review threshold cost?

                ### Reviews and missed cases
                """
            ),
            pending(
                "TASK-17, if time allows",
                "At each operating point: reviews per 1,000 conversations and missed grooming "
                "conversations, and how well each detector's scores are calibrated.",
            ),
        ]
    )
    return


@app.cell
def _(mo, pending):
    mo.vstack(
        [
            mo.md(
                """
                ## What does each design keep?

                A saved Sentinel index keeps the raw text it was built from, so reading it needs no
                attack; the report compares that with what d1 needs as input.

                ### Can stored embeddings be turned back into text?
                """
            ),
            pending(
                "TASK-16, stretch goal",
                "How much text an inversion model recovers from Sentinel's embeddings, measured "
                "first on harmless text and reported in aggregate only.",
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
