# The final report

The final report and the 10-minute video's slides ([TASK-34]) are drafted here, so drafts are reviewed
in pull requests like the code. The draft's format is [TASK-34]'s choice. The exported PDF goes to
`dist/`, not here.

## The video

[`video/slides.md`](video/slides.md) was the working copy of the video's slides and script, one `##`
heading per slide. It moved into PowerPoint on 2026-12-16 ([decision-146]): the shared deck is now the
working copy, and this file is a historical draft.

## Markers in the drafts

Bold markers in `report.md` and `video/slides.md` flag what is missing: 🔴 a result that does not exist
yet, 🟡 something to check, 🔵 a call for the authors to make. They come out before export.

## Keeping the drafts current

Until a draft moves into Office, a task that lands or changes a result it cites, or a decision that
changes something it claims, updates the draft or flags it; the editorial reviewer checks this. When a
draft moves into PowerPoint or Word for good, add a line at its top, "Moved into PowerPoint (or Word) on
YYYY-MM-DD; the Office file is now the working copy", and stop updating it ([decision-146]).

## Results page

The [results page](http://www.yaitorr.me/cnit-5743-nlp-infosec/) carries the full tables, intervals
and method notes behind each figure. The report can point readers there for detail it has no room for.

## Figures

Each figure below is drawn from committed results only ([decision-39]), and names the result files it
reads ([decision-144], [decision-172]). A figure that reads two results of one type, such as both
detectors' sweeps, names each from its own contents, so the two cannot be swapped ([decision-182]).
The results page draws it from the same code, at the page's width, so the page, the report and the slides show the same chart. Cite
a figure by its file name.

Colour names the detector and nothing else: Sentinel blue, d1 orange. Within one detector, a line
pattern names the target or variant and a marker shape names a group, so the same colour never means
two things across figures ([decision-187]).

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
conversations it has flagged. There are three lines, all Sentinel's blue: the reported operating
points (skewness at the 5% target, solid, and the 1% target, dashed) and the top-3 mean at 5%, dotted,
a sensitivity run on timing ([decision-76]). Grey lines mark message 10, before which skewness cannot score, and message 15, by
which a catch counts as early ([decision-53]).

### How early each detector catches, on the sample both read

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-how-early.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-how-early.png) ·
[spec](figures/comparison-how-early.vl.json)

`comparison-how-early` is `sentinel-how-early` for both detectors on PAN-2012's shared subset, the
random sample d1 read ([decision-77]), where both are cut at message 50. Colour names the detector
(Sentinel blue, d1 orange) and the line pattern the target: solid at 5%, dashed at 1%. The key names
all four lines. The same grey lines mark messages 10 and 15. The figure reads Sentinel's comparison
sweep and d1's, and refuses to draw unless they are one comparison (same sample, grid, evaluation and
reported targets); each line takes its name from its own file, so the two cannot be swapped. Whether
the results drawn from those sweeps (the intervals, the subset check) still match them is checked by
the test suite over the committed files, not by the figure.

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
review budget of 10 to 50 per 1,000; the labelled line is its working value, 25.

The second reviews before a report to NCMEC ([decision-92]) and the load at the test split's own, much
higher, prevalence are on the results page's table, not in the figure.

### What a review threshold costs, both detectors

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-review-cost.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-review-cost.png) ·
[spec](figures/comparison-review-cost.vl.json)

`comparison-review-cost` sets d1's curve beside Sentinel's on the same axes and the same budget, on
the shared subset, so Sentinel's dots here are its comparison rows, not the whole test split's above.
Only the reported targets, 5% and 1%, are labelled; the others are in the page's tooltip. A hollow dot,
its label marked †, rests on fewer than 10 catches (d1 at 1%), as the page's tables grey such values.
It reads the same two sweeps as `comparison-how-early`, with the same check.

### What Sentinel's catches rest on

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.png) ·
[spec](figures/sentinel-recall-by-overlap.vl.json)

`sentinel-recall-by-overlap` bears on the brief's open question about Sentinel: does it miss tactics
that look like nothing in its index? Each row is a length band skewness can flag; its two dots, a
circle and a square, are the share of grooming conversations caught with and without a message found word for word on the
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
flagged or cleared together, so they are too narrow: on the comparison subset, resampling authors made
this rate's variance 2.5 times as large ([TASK-37]).

### Two people beside groups

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author-count.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author-count.png) ·
[spec](figures/sentinel-false-alarms-by-author-count.vl.json)

`sentinel-false-alarms-by-author-count` bears on *who is wrongly flagged* ([TASK-15]). Each row is a
length band skewness can flag; its two dots are the share of PAN-2012's harmless test chats Sentinel
flags among three or more authors (circle, as in the game-chat figure) and between exactly two
(square), at clipped skewness and the 5% target. Two-person chats are flagged about three times as often in both bands, so length does
not explain the gap. A long one-to-one chat is also the form grooming takes. Intervals are in the
tooltip and the results page's table, and like the chart above they treat chats as independent, so
they are too narrow.

### d1 against random flagging

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-caught-against-random.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-caught-against-random.png) ·
[spec](figures/comparison-caught-against-random.vl.json)

`comparison-caught-against-random` puts both detectors on the same conversations of PAN-2012's shared
subset, all test chats, at the 5% and 1% targets: across, the share of harmless chats flagged; up, the
share of grooming caught. Each bar is a 95% interval from the author-group bootstrap ([TASK-37]). A
detector that flags chats at random catches grooming at the rate it flags harmless chats, the dashed
diagonal. d1's points sit on or below it, Sentinel's well above.

### Where d1's rule fails

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/d1-question-yes-share.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/d1-question-yes-share.png) ·
[spec](figures/d1-question-yes-share.vl.json)

`d1-question-yes-share` explains d1's result. For each of its 15 questions, the share of grooming
(circle) and harmless (square) test chats on which it answers yes, P(yes) of at least 0.5 at some
prefix, with 95% Wilson intervals, sorted by how much more often it says yes on grooming. A grey tick
gives the share on harmless validation chats, where the thresholds are set: on 12 of 15 questions it
sits right of the test chats'. Three questions separate grooming from both harmless groups, their
intervals apart ([decision-167]): probing supervision by most, asking to be alone and gifts or
flattery by a few points. ★ marks the three questions that drive alerts ([decision-113]): they say
yes as often on harmless chats, or more often. It is a check run after the test read ([TASK-13])
and changes nothing in the frozen rule. The intervals treat chats as independent, so they are too
narrow. The check is [TASK-13]'s; [TASK-37] added the figure.

### Sentinel against d1, paired

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-paired-differences.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-paired-differences.png) ·
[spec](figures/comparison-paired-differences.vl.json)

`comparison-paired-differences` shows the six paired tests at the 5% target as leads, each with its
Bonferroni-corrected 99.17% interval ([TASK-37]): right of zero Sentinel comes out ahead, left d1 does,
whatever the outcome, and each dot takes the colour of the detector ahead. Each row names the leader in
words ("Sentinel catches 21.3 points more grooming"), with grooming caught first, the comparison's
headline. Rates are in percentage points above and the first flag in messages below, so there is no
second axis. The tests themselves are Sentinel minus d1, as the results page's table gives them; the
chart only turns the false-alarm and first-flag differences round so that every row reads the same way.
On PAN-2012 both slices' first-flag tests run over the same 26 shared catches, so they are drawn once.
The hollow dot is a sensitivity outside the family ([decision-166]): d1's earlier flags moved up to
message 10, the first message Sentinel's skewness can score, with a 95% interval.

### Where first flags land

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-first-flag-placement.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-first-flag-placement.png) ·
[spec](figures/comparison-first-flag-placement.vl.json)

`comparison-first-flag-placement` answers whether an early flag comes at or after the first line
PAN-2012's expert judged suspicious ([TASK-28]). On the shared subset, all test chats, each row is a detector
at a target: the coloured dot is the share of its caught chats, among those with a marked line it could
reach, first flagged at or after that line, with a 95% Wilson interval; the grey dot is the share a
flag placed at random among the messages the detector can flag would give ([decision-174]). Each share
is read against its own chance, never against the other detector's share: chance differs because
Sentinel cannot flag before message 10. Both detectors sit below chance: first flags come earlier than
flags placed at random would. Chance ignores each detector's timing beyond its floor, so an early-flagging
detector lands below it whatever the content; the results page gives the medians beside it. d1 at 1%
measures 3 chats, below the minimum of 10 ([decision-177]), and is left out. Only 702 of the subset's
3,220 grooming chats have a marked line, and those lines are only what the 2012 systems submitted and one
expert judged, so they may differ from the rest; grooming may start before them. The intervals treat
chats as independent, so they are too narrow.

### Game chat beside PAN-2012

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-conda-beside-pan2012.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-conda-beside-pan2012.png) ·
[spec](figures/sentinel-conda-beside-pan2012.vl.json)

`sentinel-conda-beside-pan2012` answers *who is wrongly flagged* for game chat ([TASK-15]). Each row is
a length band skewness can flag; its two dots are the share of harmless chats Sentinel flags among
PAN-2012's test chats with three or more authors (circle) and among CONDA's Dota 2 matches (square), at clipped skewness
and the 5% target, on chats of 6 or more messages with 2 or more authors ([decision-169]). Game chat is
flagged more in both bands. Over all lengths the two rates look alike only because PAN-2012's group
chats run longer, which is why the chart compares within each band. It reads two result files, the
PAN-2012 breakdown and CONDA's false flags ([decision-172]). Intervals are in the tooltip and the
results page's table; CONDA's 50+ band holds only 160 matches, so its interval is wide (13.5–25.5%).

### Game chat by slang

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-conda-by-slang.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-conda-by-slang.png) ·
[spec](figures/sentinel-conda-by-slang.vl.json)

`sentinel-conda-by-slang` asks whether slang-heavy game chat is flagged more. Each row is a band of
CONDA's matches by share of labelled words tagged as game slang, with cut points fixed before any
score ([decision-168]); matches with fewer than 10 labelled words are left out. Same setting and slice
as above. At this setting the slang-heaviest matches are flagged least; without the clip the order
reverses among matches of 10 or more messages, and slang is not crossed with length.

A test fails if a figure in `FIGURES` has no SVG, PNG and spec link here.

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

## Diagrams

Two drawn diagrams explain the method; they are not charts of results, so they are not on the
results page. Each is plain SVG drawn by `grooming_eval.diagrams`, with every count read from
committed results and every marked message from the code constant that defines it
([decision-145]). Git keeps the SVG here, in [`diagrams/`](diagrams/), so it can be linked before
a merge; the published SVG and the PNG, three times the size, appear with the results site after
every merge to main. Cite a diagram by its file name.

### Where each conversation goes

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/diagrams/data-flow.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/diagrams/data-flow.png) ·
[committed SVG](diagrams/data-flow.svg)

`data-flow` follows PAN-2012 from its two splits to the results. Train is split by author group
into the index side and the validation carve-out ([decision-72]). The index side becomes
Sentinel's index, less the chats of 6 or more messages that repeat, contain or sit inside a test
chat ([decision-73]); shorter exact repeats are counted but kept ([decision-81]). Test is never
used to tune: every threshold is set on validation's harmless chats and applied unchanged to test,
on the whole split for Sentinel and on the shared subset, read to message 50, for both detectors
([decision-77], [decision-78]). The subset's sizes are the planned ones; what a run realizes is in
its sweep (for the 2026-12-14 run, `results/sentinel_pan2012_check_sample.json`). d1 has nothing to build. Counts come from `results/pan2012_structure.json`, the carve-out
and leakage counts in `results/sentinel_pan2012_sweep.json`, and
`results/pan2012_eval_subset_counts.json`.

### How a conversation is read

[SVG](http://www.yaitorr.me/cnit-5743-nlp-infosec/diagrams/protocol.svg) ·
[PNG](http://www.yaitorr.me/cnit-5743-nlp-infosec/diagrams/protocol.png) ·
[committed SVG](diagrams/protocol.svg)

`protocol` shows one conversation read message by message. The top panel is the credit that
latency-weighted F1 gives one catch at each message, one half at message 15, the project's "early"
([decision-53]); the metric's speed factor is the median of this credit over catches. An example
first flag sits at message 12. The bottom panel shows which messages each detector scores:
Sentinel's skewness from message 10, before which it cannot score, and d1 up to the subset's
50-message cap.

## Building the diagrams

```bash
uv run --group notebooks python scripts/build_diagrams.py
```

This writes each diagram's SVG and PNG to `report/diagrams/`; git keeps only the SVG. Rebuild and
commit after changing a diagram or the results it reads: a test fails while a committed SVG is out
of date. Each diagram is 1,200 pixels wide with 12- to 18-pixel text, twice as much drawing per
pixel as a figure. Stretched across a 13.33-inch slide its text reads at about 10 to 14 points;
across a 6.5-inch page, at about 5 to 7, so in a document it needs the full page width.

## The draft

`report.md` was the report's draft, in Markdown. It moved into Word on 2026-12-17 ([decision-188]):
the shared Word document is now the working copy, and `report.md` records the text as exported that
day, without the edits made in Word since. [TASK-34] chose
Markdown in the repository; [decision-147] builds it to PDF or to Word with the same script, one
format per run:

```bash
uv run --no-project scripts/build_report.py              # PDF
uv run --no-project scripts/build_report.py --to docx    # Word
```

Each writes `dist/<today>_baughm16-ytorresv_CNIT-57400_final-report.pdf` (or `.docx`), named as
`AGENTS.md` sets out for work by both authors. The script is standard library only, like
`doctor.py`, so it needs no project environment, only the tools below. A build that fails writes nothing. Open the result and look at
it before you share it: a build that succeeds can still be laid out wrong.

- **PDF:** pandoc and LuaLaTeX, in APA 7's student-paper style as far as a pandoc template goes:
  a Times face at 12 points, double spacing, 1-inch margins, the page number top right, and
  centred bold first-level headings. The title block is pandoc's, not an APA title page.
- **Word:** styled by `reference.docx`, which holds only styles (APA 7, Times New Roman 12, double
  spacing), for final formatting by hand. It lands in the git-ignored `dist/`, so it cannot be
  committed by accident. The shared Word copy has since been restyled to Georgia 11, APA 7's other
  student-paper font, so a fresh export does not match its look.

The draft has one `#` heading, the title, right after the front matter and before any other block,
and its sections start at `##`. Both exports shift headings up one level, so the title becomes the
document's title and the sections APA level-1 headings. Keep the title first, or the export loses
it. Once a draft moves into Word ([decision-146]), the Word file is the working copy: build the
`.docx` once to start it.

Both share their settings in [`pandoc/`](pandoc/): `common.yaml` for both formats, stacked with
`pdf.yaml` or `docx.yaml`. `apa.csl` is the Citation Style Language project's APA 7 style, pinned
at [`3c6698d`](https://github.com/citation-style-language/styles/blob/3c6698d791a83016d699f50cbbea857f6ee3d2f8/apa.csl)
(CC BY-SA 3.0); replace the whole file to update it, and the pin in the top-level README.

### Tools

Install once:

```bash
brew install pandoc librsvg   # librsvg gives rsvg-convert, which places SVG figures in the PDF
curl -sL "https://yihui.org/tinytex/install-bin-unix.sh" | sh   # TinyTeX, for the PDF only
```

On Windows, `winget install JohnMacFarlane.Pandoc`, and TinyTeX from its
[installation page](https://yihui.org/tinytex/). The Word export needs only pandoc. Tested with
pandoc 3.10 and TinyTeX 2026; the defaults files need pandoc 3.0 or newer.

### Placing figures

Place a figure with an image link relative to this directory, for example
`![Caption](diagrams/data-flow.svg){width=100%}`. Diagrams are committed; a figure's SVG exists
only after `build_figures.py` has run on your machine (see [Building the figures](#building-the-figures)).
A diagram needs the full page width to stay readable.

### References

References follow **APA 7** and live in one place, the project's
[`references.bib`](../docs/references/references.bib), beside the notes on each source in
[`docs/references/`](../docs/references/README.md). Never type a reference into `report.md`. pandoc's
citeproc formats the in-text citations and the reference list, placed where `::: {#refs}` sits,
with the APA 7 style in [`pandoc/apa.csl`](pandoc/apa.csl). Every source the draft cites is
in it; add new ones as the report cites them.

- **Cite** with `@key` for a narrative citation (`@vogt2021early` gives "Vogt et al. (2021)") or
  `[@key]` for a parenthetical one ("(Vogt et al., 2021)"). A bare `@` in prose starts a citation,
  so write `\@` for a literal at sign.
- **Two authors in running text** take "and", which the style does not produce: write
  `Hovy and Yang [-@hovy2021importance]`, where `-@` prints the year alone. The same form gives a
  possessive, `Ringenberg et al.'s [-@ringenberg2022scoping]`.
- **Laws and cases** are cited in running text, with their pinpoints ("18 U.S.C. § 2256(8)"), and
  listed through `nocite` in the front matter of `report.md`; add a new one there too.
- **Add a source** from the publisher's own BibTeX, adapted as the comment at the top of
  `references.bib` says, with its notes in `docs/references/README.md`.
- A mistyped key stops the build, and the warning names it; `tests/test_references.py` catches
  it in CI too, where nothing builds the report. A citation typed by hand, "(Song et al., 2025)",
  is caught by neither, so cite every source by key.
- **Check the result** in the reference list against the
  [APA 7 reference examples](https://apastyle.apa.org/style-grammar-guidelines/references/examples).

## What may go here

The repository is public. Like the rest of it, this directory holds no chat text, quoted or
paraphrased, no single conversation's scores, and no figure drawn from `results/private/`.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-39]: <../backlog/decisions/decision-39 - The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-57]: <../backlog/decisions/decision-57 - Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-73]: <../backlog/decisions/decision-73 - Index-side-chats-that-equal-contain-or-are-contained-in-a-test-chat-are-dropped-verbatim-message-overlap-is-only-counted.md>
[decision-76]: <../backlog/decisions/decision-76 - TASK-11s-sweep-grid-file-formats-environment-and-notebook-are-fixed-before-the-first-run.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-113]: <../backlog/decisions/decision-113 - The-d1-alert-rule-for-question-set-version-4-is-decision-65s-weighted-sum-with-age-discount-and-decision-66s-weights-with-q13-at-0-and-the-two-overlapping-pairs-counted-once.md>
[decision-135]: <../backlog/decisions/decision-135 - TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md>
[decision-139]: <../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-140]: <../backlog/decisions/decision-140 - TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md>
[decision-141]: <../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[decision-144]: <../backlog/decisions/decision-144 - Each-report-figure-names-the-committed-result-it-is-drawn-from-with-the-reader-that-loads-it-so-a-figure-from-a-new-result-file-needs-only-a-new-FIGURES-entry.md>
[decision-145]: <../backlog/decisions/decision-145 - The-reports-explanatory-diagrams-are-plain-SVG-drawn-in-grooming_eval.diagrams-from-committed-results-git-keeps-each-SVG-and-the-Pages-workflow-renders-a-PNG-and-publishes-both-beside-the-report-figures.md>
[decision-146]: <../backlog/decisions/decision-146 - The-editorial-reviewer-keeps-the-reports-working-drafts-in-report-current-until-each-is-moved-into-Office-after-which-the-Office-file-is-the-working-copy.md>
[decision-147]: <../backlog/decisions/decision-147 - The-report-builds-to-PDF-through-LuaLaTeX-or-to-Word-through-reference.docx-with-one-uv-script-citing-from-the-projects-single-APA-7-bibliography-in-docs-references.md>
[decision-166]: <../backlog/decisions/decision-166 - TASK-37-reports-the-first-flag-difference-with-d1s-flags-moved-up-to-Sentinels-skewness-floor-as-a-sensitivity-with-a-95-bootstrap-interval-and-no-verdict.md>
[decision-167]: <../backlog/decisions/decision-167 - d1s-post-hoc-question-check-calls-a-question-separating-when-its-Wilson-interval-on-grooming-clears-both-harmless-groups-intervals-with-no-minimum-gap.md>
[decision-168]: <../backlog/decisions/decision-168 - CONDA-is-scored-by-Sentinel-only-one-conversation-per-match-at-PAN-2012s-full-split-thresholds-and-grouped-by-fixed-slang-bands-chosen-before-any-score.md>
[decision-169]: <../backlog/decisions/decision-169 - CONDA-counts-are-also-given-on-PAN-2012s-flagged-slice-and-the-PAN-2012-breakdown-gains-an-author_count-dimension-of-0-1-2-and-3-authors-beside-its-one-or-several-authors.md>
[decision-172]: <../backlog/decisions/decision-172 - A-report-figure-names-one-or-more-committed-results-it-is-drawn-from-each-with-its-reader-so-a-figure-may-set-two-results-side-by-side.md>
[decision-174]: <../backlog/decisions/decision-174 - TASK-28s-chance-baseline-is-uniform-over-the-messages-each-detector-can-flag-from-message-10-for-Sentinel-and-message-1-for-d1-and-the-conversations-whose-first-suspicious-line-comes-before-Sentinel-can-flag-are-counted.md>
[decision-177]: <../backlog/decisions/decision-177 - TASK-28-builds-author-groups-over-validation-and-test-together-as-decision-153-does-and-greys-and-intervals-each-share-by-its-own-denominator.md>
[decision-182]: <../backlog/decisions/decision-182 - A-report-figure-that-reads-two-results-of-one-type-names-each-from-its-own-contents-and-a-test-draws-it-with-its-sources-in-every-order-and-requires-the-same-chart-sources-stay-positional.md>
[decision-187]: <../backlog/decisions/decision-187 - In-every-figure-colour-names-the-detector-and-nothing-else-within-one-detector-a-line-pattern-names-the-target-or-variant-and-a-marker-shape-names-a-group.md>
[decision-188]: <../backlog/decisions/decision-188 - The-report-moves-into-Word-on-2026-12-17-the-shared-Word-document-is-the-working-copy-and-every-remaining-edit-and-refinement-is-made-there-not-in-report-report.md.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-34]: <../backlog/tasks/task-34 - Write-the-final-report-and-record-the-10-minute-video.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
