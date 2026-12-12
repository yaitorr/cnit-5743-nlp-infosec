# The final report

The final report and the 10-minute video's slides ([TASK-34]) are drafted here, so drafts are reviewed
in pull requests like the code. The draft's format is [TASK-34]'s choice. The exported PDF goes to
`dist/`, not here.

The [results page](http://www.yaitorr.me/cnit-5743-nlp-infosec/) carries the full tables, intervals
and method notes behind each figure. The report can point readers there for detail it has no room for.

## Figures

Each figure below is drawn from committed results only ([decision-39]), and names the result file it
reads ([decision-144]). The results page draws it from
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
([decision-76]). Grey lines mark message 10, before which skewness cannot score, and message 15, by
which a catch counts as early ([decision-53]).

### What a review threshold costs

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.png) ·
[spec](figures/sentinel-review-cost.vl.json)

`sentinel-review-cost` shows what a review threshold costs, where the brief's two halves meet, as a
trade-off.
Each dot is one threshold Sentinel could run at: across, the first reviews it would cost per 1,000
conversations on a platform where grooming is rare (a person reads every flag, and nearly every flag
there is a false alarm); up, the share of grooming it catches. Targets that chose the same threshold
share a dot ("5% = 10% target"). A key above the plot names the shaded band, [decision-57]'s plausible
review budget of 10 to 50 per 1,000; the labelled line is its working value, 25. When d1's results
land ([TASK-13]), it is a second curve on the same axes.

The second reviews before a report to NCMEC ([decision-92]) and the load at the test split's own, much
higher, prevalence are on the results page's table, not in the figure.

### What Sentinel's catches rest on

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.png) ·
[spec](figures/sentinel-recall-by-overlap.vl.json)

`sentinel-recall-by-overlap` bears on the brief's open question about Sentinel: does it miss tactics
that look like nothing in its index? Each row is a length band skewness can flag; its two dots are
the share of grooming conversations caught with and without a message found word for word on the
index's harmful side and not its benign side ([decision-135]). Clipped skewness at the 5% target,
all test chats. In both bands, recall is higher where such a line is present: chats without one are caught less often
([decision-139]). That is an association: a line can also appear after Sentinel's first flag. A verbatim line is not
a tactic, so the figure supports "leans on repeated lines", not "misses unseen tactics". Intervals,
the 0–9-message bands (which skewness cannot flag) and the other analysed settings are on the results
page.

### Who a 5% target describes

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author.png) ·
[spec](figures/sentinel-false-alarms-by-author.vl.json)

`sentinel-false-alarms-by-author` bears on *who is wrongly flagged* and on what a target false-positive
rate means. Each row is a share of harmless chats flagged, with its 95% Wilson interval: validation,
whose chats share no author with the conversations Sentinel's index is built from ([decision-72]), then test chats split by whether
an author also wrote a conversation on the index side ([decision-141]). Clipped skewness at the 5%
target, chats of 6 or more messages with 2 or more authors. Test chats by new authors sit with
validation; chats by known authors are flagged far less often. This is the long-chat result: over all
chats the two rates are close (2.8% and 2.4%). The length mix explains almost none of the gap between
validation and test as a whole (18.0% to 10.8%, [decision-140]), but authorship is not controlled for
length here. It is an association, not a cause, and "known" comes from how PAN-2012 was split, not
from account age. The intervals treat chats as independent although an author's chats tend to be
flagged or cleared together, so they are somewhat too narrow ([TASK-37]).

### Figures still to come

A figure for a result that has not landed (d1 against Sentinel, [TASK-13]; false positives on harmless
chat, [TASK-15]) is added to `grooming_eval.figures.FIGURES` and to this section with that result. A test
fails if a figure in `FIGURES` has no SVG, PNG and spec link here.

## Building the figures

```bash
uv run --group notebooks python scripts/build_figures.py
```

This writes each figure's spec, SVG and PNG to `report/figures/`; git keeps only the spec. Rebuild
and commit after changing a figure or the results it draws from: the `figures` CI workflow fails a
pull request whose committed spec is out of date. Before a merge, the SVG and PNG are only on the
machine that built them.

Each figure is about 700 pixels wide (the two dot plots about 770) with 12- to 14-pixel text: about
400 high for the first two and 200 for the dot plots, which leaves room for a slide title. The dot
plots' text, stretched across a slide, reads slightly smaller than the others'. Stretched across a 13.33-inch
slide, text reads at about 16 to 19 points. The SVG keeps its text as text in Helvetica or Arial, so a
machine without either substitutes a similar sans-serif.

## What may go here

The repository is public. Like the rest of it, this directory holds no chat text, quoted or
paraphrased, no single conversation's scores, and no figure drawn from `results/private/`.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-39]: <../backlog/decisions/decision-39 - The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-57]: <../backlog/decisions/decision-57 - Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-76]: <../backlog/decisions/decision-76 - TASK-11s-sweep-grid-file-formats-environment-and-notebook-are-fixed-before-the-first-run.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-135]: <../backlog/decisions/decision-135 - TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md>
[decision-139]: <../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-140]: <../backlog/decisions/decision-140 - TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md>
[decision-141]: <../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[decision-144]: <../backlog/decisions/decision-144 - Each-report-figure-names-the-committed-result-it-is-drawn-from-with-the-reader-that-loads-it-so-a-figure-from-a-new-result-file-needs-only-a-new-FIGURES-entry.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-34]: <../backlog/tasks/task-34 - Write-the-final-report-and-record-the-10-minute-video.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
