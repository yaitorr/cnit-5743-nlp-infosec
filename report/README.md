# The final report

The final report and the 10-minute video's slides (TASK-34) are drafted here, so drafts are reviewed
in pull requests like the code. The draft's format is TASK-34's choice. The exported PDF goes to
`dist/`, not here.

The [results page](http://www.yaitorr.me/cnit-5743-nlp-infosec/) carries the full tables, intervals
and method notes behind each figure. The report can point readers there for detail it has no room for.

## Figures

Each figure below is drawn from committed results only (decision-39). The results page draws it from
the same code, at the page's width, so the page, the report and the slides show the same chart. Cite
a figure by its file name.

Each figure comes in three forms. The SVG is a vector graphic that Word and PowerPoint place
directly; the PNG, three times the size, is the fallback for anything that does not take SVG. Both
are published with the results site after every merge to main. The spec, the Vega-Lite chart both
are rendered from, is the one committed here.

### How early Sentinel catches grooming

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-how-early.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-how-early.png) ·
[spec](figures/sentinel-how-early.vl.json)

`sentinel-how-early` serves the brief's first question, *how early*. The top panel shows the share of
grooming conversations Sentinel has flagged by each message; the bottom panel, the share of harmless
conversations it has flagged. There are three lines: the reported operating points (skewness at the
5% and 1% target false-positive rates) and the top-3 mean at 5%, a sensitivity run on timing
(decision-76). Grey lines mark message 10, before which skewness cannot score, and message 15, by
which a catch counts as early (decision-53).

### What a review threshold costs

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.png) ·
[spec](figures/sentinel-review-cost.vl.json)

`sentinel-review-cost` serves the brief's second question, *who is wrongly flagged*, as a trade-off.
Each dot is one threshold Sentinel could run at: across, the first reviews it would cost per 1,000
conversations on a platform where grooming is rare (a person reads every flag, and nearly every flag
there is a false alarm); up, the share of grooming it catches. Targets that chose the same threshold
share a dot ("5% = 10% target"). A key above the plot names the shaded band, decision-57's plausible
review budget of 10 to 50 per 1,000; the labelled line is its working value, 25. When d1's results
land (TASK-13), it is a second curve on the same axes.

The second reviews before a report to NCMEC (decision-92) and the load at the test split's own, much
higher, prevalence are on the results page's table, not in the figure.

### Figures still to come

A figure for a result that has not landed (d1 against Sentinel, TASK-13; false positives on harmless
chat, TASK-15) is added to `grooming_eval.figures.FIGURES` and to this section with that result. A test
fails if a figure in `FIGURES` has no SVG, PNG and spec link here.

## Building the figures

```bash
uv run --group notebooks python scripts/build_figures.py
```

This writes each figure's spec, SVG and PNG to `report/figures/`; git keeps only the spec. Rebuild
and commit after changing a figure or the results it draws from: the `figures` CI workflow fails a
pull request whose committed spec is out of date. Before a merge, the SVG and PNG are only on the
machine that built them.

Each figure is about 700 by 400 pixels with 12- to 14-pixel text. Stretched across a 13.33-inch
slide, text reads at about 16 to 19 points. The SVG keeps its text as text in Helvetica or Arial, so a
machine without either substitutes a similar sans-serif.

## What may go here

The repository is public. Like the rest of it, this directory holds no chat text, quoted or
paraphrased, no single conversation's scores, and no figure drawn from `results/private/`.
