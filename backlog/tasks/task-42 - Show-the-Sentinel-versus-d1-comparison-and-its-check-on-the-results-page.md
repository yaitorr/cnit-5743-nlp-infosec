---
id: TASK-42
title: Show the Sentinel versus d1 comparison and its check on the results page
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-10T11:54:16Z'
updated_date: '2026-12-16T19:22:59Z'
labels:
  - track-tech
  - notebook
dependencies:
  - TASK-39
  - TASK-13
documentation:
  - >-
    backlog/decisions/decision-182 -
    A-report-figure-that-reads-two-results-of-one-type-names-each-from-its-own-contents-and-a-test-draws-it-with-its-sources-in-every-order-and-requires-the-same-chart-sources-stay-positional.md
  - >-
    backlog/decisions/decision-183 -
    The-comparisons-files-are-paired-by-one-contract-and-by-the-digest-of-every-file-a-derived-result-names-the-page-withholds-every-paired-section-on-a-mismatch-and-a-test-over-the-committed-results-is-the-guard.md
  - >-
    backlog/decisions/decision-184 -
    The-results-page-shows-the-full-versus-subset-check-one-step-at-a-time-at-the-reported-points-each-row-the-one-the-check-compared-with-decision-151s-history-stated-as-recorded.md
  - >-
    backlog/decisions/decision-185 -
    TASK-37s-comparison-table-is-the-side-by-side-with-earliness-rows-and-both-detectors-curves-and-review-cost-on-the-subset-are-registered-report-figures-beside-Sentinels-whole-split-ones.md
  - >-
    backlog/decisions/decision-186 -
    The-results-page-cites-no-decision-numbers-in-its-prose-and-one-line-in-its-introduction-links-the-decision-log-on-main.md
  - >-
    backlog/decisions/decision-187 -
    In-every-figure-colour-names-the-detector-and-nothing-else-within-one-detector-a-line-pattern-names-the-target-or-variant-and-a-marker-shape-names-a-group.md
priority: high
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief's headline compares Sentinel and d1 on the shared evaluation subset, and the results page is the project's public output, but nothing puts the comparison there. On purpose, report.py's helpers refuse subset rows: their uncorrected precision and review counts would be wrong for a sample that over-represents grooming (decision-115), and decision-115 leaves the corrected display to a later task. TASK-39 writes Sentinel's COMPARISON rows and the full-versus-subset check, and TASK-13 writes d1's COMPARISON rows in the same format. Raised by TASK-39's alignment review on 2026-12-10; Yai asked for it as its own task.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The results page shows Sentinel and d1 side by side on the subset at the reported operating points, read only from committed files in results/
- [ ] #2 Precision and review counts on subset rows are the population estimates (evaluation.population_estimate, decision-115), labelled as adjusted to the whole test set; no uncorrected subset figure is shown as if it described the test set
- [ ] #3 The page states the sample (realized counts per group, left-out counts, and the below-floor label of decision-106 when it applies) and refuses to pair two files whose samplings differ
- [ ] #4 The full-versus-subset check is shown beside the comparison, so a reader sees how far Sentinel's comparison rows sit from its whole-test-set rows and why
- [ ] #5 Rendered output inspected at desktop width and at 375 px, and the export builds without datasets
- [ ] #6 d1's section shows TASK-13's post-hoc per-question check (results/d1_pan2012_question_share.json), labelled as run after the test read, so a reader sees which questions separate grooming from harmless chats and which do not
- [ ] #7 The results page and the report figures show both detectors' caught-by-message curves and review cost on the shared subset, as registered figures
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Agreed with Yai on 2026-12-16; alignment-reviewed. Claude Code drives, at Yai's direction, in layers with a checkpoint after each.

1. Pairing contract: evaluation.check_paired (COMPARISON evaluation, equal Sampling and Grid), plus file-byte digest checks tying the uncertainty file and the subset check to the sweeps the page reads. Unit tests, and a test over the committed results/ that every pairing the page and the report figures draw holds.
2. Sample statement in its own cell: per-group population, realized, unreadable, failed and scored; decision-106 below-floor label when it applies; a danger callout instead of the comparison when the pair is refused. d1's note stops calling its rows not comparable with Sentinel's.
3. Side by side: TASK-37's table is AC #1's; label its review rows and F1 as adjusted (decision-115), test its point estimates against the sweep rows, add caught-by-message-15 and half-caught rows for both detectors. New registered figures comparison-how-early and comparison-review-cost on the shared subset (dataviz method, project palette); sentinel-review-cost stays byte-identical; a new decision supersedes decision-172 for figures with two results of one type. Report draft and figure README updated; the video slide swap is proposed to Yai.
4. Full-versus-subset check: a visible table at the reported points (whole test set, step 1, step 2, step 3), step 1's Bonferroni intervals (z = 2.73, about 99.4%) labelled apart, decision-151 disclosed as adopted after the first run failed one cell.
5. Render at desktop and 375 px; architectural, quality, code reviewers; a whole-page dataviz density and chart check; a whole-page editorial pass for one cohesive, fact-driven story; decisions recorded; brief edits proposed in notes.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-15 (Claude Code, at Yai's direction, from TASK-39's pull-request review): when the page shows the full-versus-subset check, it should say that step 1's correction (decision-151) was adopted after the first run failed one cell at 95 percent per cell, and label the check's intervals (Bonferroni width, about 99.4 percent each at z = 2.734) apart from the comparison rows' 95 percent Wilson intervals (TASK-37). The committed check document records alpha, family and z for this.

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: TASK-13 added d1's section to the results page (Yai's choice), showing subset precision and false alarms per catch as population estimates labelled '(adjusted)' (decision-115), greyed under 10 catches; overview.py's precision_cell and false_alarms_per_catch implement it. This task refines that display, adds d1's review-cost curve, and once Sentinel's subset rows are on the page, updates d1's note that its rows are not comparable row by row with Sentinel's above.

2026-12-16 Layer 1 (Claude Code, at Yai's direction): evaluation.paired_problems/check_paired/NotPaired define the pairing contract (COMPARISON evaluation, one grid, same reported targets, equal sampling); evaluation.Committed (moved from scripts/comparison_uncertainty.py) holds a sweep and its file-byte SHA-256; pairing.check_sources ties the uncertainty result, the whole subset check and the placement rows to the committed sweeps, and checks each file's detector against its role. scripts/comparison_uncertainty.check_committed now calls check_paired, so the writer and the page share one contract. .gitattributes pins LF on results/*.json (Yai's choice) so byte digests hold on any checkout. Architectural and quality reviews run; their findings applied (a step-1 check document is refused, not crashed on; placement rows keyed by evaluation and detector; tests cover every group, populations, targets, roles and every placement row). Full suite passes in environment B; environment A not yet run. Yai chose that the stale TASK-29 box is fixed on TASK-18's branch, which edits that cell. TASK-17 is closed unrun (decision-179), so no TASK-17 note is needed.

2026-12-16 Layer 2 (Claude Code, at Yai's direction): a data cell reads the three sweeps (evaluation.Committed), the subset check, the uncertainty result and the placement, and runs pairing.check_sources; it exports paired (both comparison sweeps and the check) or refused (the problems). A new cell under the 'Sentinel versus d1 on the same conversations' heading states the sample: per group, PAN-2012's count, decision-77's plan, read, left out, scored; the decision-106 below-floor label appears when Sampling.below_floor holds (not today). On refusal it shows a danger callout listing the problems, and every paired section (TASK-37's comparison, d1's against-random figure, the first-flag placement) shows a 'Withheld' note instead of numbers; verified by exporting a scratch copy with d1's sweep tampered. TASK-37's section now reads the paired sweeps instead of re-reading Sentinel's subset file. d1's note no longer calls its rows not comparable with Sentinel's; it points to the comparison. Rendered at desktop width and 375 px (the sample table scrolls sideways with its group column frozen, like the page's other tables). Suite passes in environment B.

### Layer 3 (2026-12-16): side by side, how early and review cost on the sample

Written by Claude Code at @yaitorr's direction.

- TASK-37's table is AC #1's side by side. Its F1 and review rows are labelled "(adjusted)". Two earliness rows per detector were added: caught by message 15 (Wilson 95%) and half caught by message. They are greyed under MIN_N catches, like the other rows of each column.
- `pairing.by_detector(*sweeps)` orders the comparison sweeps by the detector each one holds, and refuses anything that is not one comparison. `figures.comparison_curves` and `comparison_thresholds` feed both the charts and the page's tables of the same numbers.
- New registered figures: `comparison-how-early` (fills report.md's 🔴 at the how-early insert) and `comparison-review-cost` (fills the 🔴 at the review-cost insert). The committed specs of `sentinel-how-early` and `sentinel-review-cost` are unchanged.
- Two tests guard `FIGURES`:
  - a figure whose sources share a reader must draw the same chart in any order;
  - a `comparison-*` figure may read only files that `pairing.SOURCES` names (and so `check_sources` covers).
- A test checks that every point estimate in the uncertainty file equals its sweep row, for every detector, reported target and slice.
- Reviews: architectural and code findings applied. Quality findings applied: the MIN_N boundary, the plotted y values, the guard for more targets than line patterns, the one-known-detector check, every series' curve, and the colour on every layer.
- Checked: ruff clean; pytest 2564 passed, 66 skipped (environment B); page exported and viewed at desktop width and 375 px.
- Open for @yaitorr at this checkpoint: the rule that supersedes decision-172 (the permutation test is in place as the recommended option); proposing the slides.md review-cost swap; the 🔵 calls in report.md.

### Report and slide drafts (2026-12-16), at @yaitorr's direction

Claude Code's drafts, for @yaitorr to refine; each is marked 🟡 where it lands.
- **report/video/slides.md**, "What a review threshold costs": the figure is now `comparison-review-cost`.
  - New bullets and script use the subset numbers: Sentinel 26.9 per 1,000 with 77% missed; d1 39.8 with 98% missed.
  - The longer-chats line moved to the be-ready notes, to keep the slot at ~110 words.
  - New be-ready notes explain the 77% against Table 1's 71% (the subset stops at message 50) and give d1's other points.
  - The slide is David's: a 🟡 callout asks him to check it.
- **report/report.md**:
  - Figure 3 is now `sentinel-how-early`, which matches its whole-split paragraph.
  - `comparison-how-early` is the new Figure 7, in "d1 on the Subset", which now points to it.
  - The old Figures 7–10 are now 8–11.
  - Figure 11 (`comparison-review-cost`) has a caption, and the d1 paragraph in the review-cost section points to it with the subset numbers.
  - Every number comes from the committed sweeps.

Layer 4 (2026-12-16, Claude Code at Yai's direction): the full-versus-subset check is on the page, under 'How far the sample sits from the whole test split'. One tab per slice; rows are the whole split and steps 1-3 at both targets; 99.4% intervals on step 1 only; the other 28 step-1 cells in an accordion. Yai's choices after the architectural, quality and code reviews: (1) decision-151's history is fixed text with its recorded counts, and a committed-file test pins that today's check still reproduces them; (2) with the whole check committed, check_sources requires both step sweeps (check_sample_sweep, check_cap_sweep) and checks their digests, and without a check it does not read them; (3) subset_check.step_rows takes the check and refuses any row whose counts or threshold differ from what the check recorded. The page's other step prose is computed from the files, and a committed-file test pins what it says today (no grooming conversation left out as unreadable; step 3 one float below step 2 at 1%, +6 caught, +0 harmless). Reuses report.caught/false_alarms, precision_cell, threshold_text(exact=True), Rate.interval(z=...), report.one_step_below and PointCheck's own verdicts.

### Proposed brief edits (decision-55): for a team member to approve in this task's pull request; not published

Drafted by Claude Code at @yaitorr's direction.

**A. Where we stand.**
- Now, under 'Still to do, for the report': 'What the false positives mean for the people flagged; the privacy argument built on what a saved Sentinel index keeps compared with what d1 needs; and the comparison of the two detectors on the results site.'
- What contradicts it: this task puts the comparison on the results site (AC #1 to #4 and #7).
- New wording. Append to 'Done': 'The two detectors are compared on the results site, with the sample they share and how far Sentinel's results on it sit from the whole test set.' 'Still to do, for the report' becomes: 'What the false positives mean for the people flagged, and the privacy argument built on what a saved Sentinel index keeps compared with what d1 needs.'

**B. What we'll measure, Early detection.**
- Now: 'at a threshold fixed on held-out training chats for a target false-positive rate (5% preferred; 2.5%, 10% and 1% alongside)'.
- What contradicts it: the page and the report report 5% with 1% beside it; 2.5% and 10% appear only in the tables, and the paired tests between the detectors are at 5% only (decision-152).
- New wording: 'at a threshold fixed on held-out training chats for a target false-positive rate: 5% is the reported point, with 1% beside it, and 2.5% and 10% in the tables. Differences between the detectors are tested at 5% only.'

**Update line** (dated when published): 'From the comparison on the results site, “Where we stand” now lists it as done, and early detection now says 5% is the reported point, with 1% beside it, and that differences between the detectors are tested at 5% only.'

### Layer 5 (2026-12-16): render, chart and density check, holistic editorial pass

Claude Code, at @yaitorr's direction.
- Chart check of all 12 page charts at desktop and 375 px: TASK-42's three charts are clean (the two '1% target' labels on comparison-review-cost sit close at 375 px but do not overlap). For @yaitorr, not changed: orange means d1 in the comparison charts but Sentinel at 1% in sentinel-how-early and CONDA in sentinel-conda-beside-pan2012 (registered figures of other tasks).
- Density map of headline claims to figures: every registered figure carries a claim and is on the page. Gaps left for @yaitorr: the two-person against group finding in the bias section has no figure; no slide shows comparison-caught-against-random; the CONDA figure in report.md has no number; 'Table 2' is used twice.
- Holistic editorial pass (editorial reviewer). @yaitorr accepted all four groups of page edits, numbers and methods unchanged: TASK-42's own text (the paired-tests heading restored, 'the Bonferroni width' named and its history in its own paragraph, d1's stale pointer fixed); one term ('adjusted to the test split's mix') and the clustering caveat stated once in the introduction; structure (the h2 renamed 'What each detector catches, and how early', 'How far a 5% target carries' folded into review cost, a heading for the calibration note, the cascade note gives its 26); speculation trimmed in TASK-13, 15, 28 and 38's sections and one name for longer chats. The check stays before the comparison, with an opener.
- Decision numbers removed from page prose, with one link to the decision log (decision-186).
- report.md: sentinel-review-cost placed as Figure 11 where point 1 cites it; the subset chart is now Figure 12; the two d1 review numbers are told apart; Claude's inline sentences marked 🟡.
- Decisions recorded: decision-183 (pairing contract), decision-184 (check display), decision-185 (side by side and the two figures), decision-186 (citations). Brief edits A and B are proposed above, checked against the live brief on 2026-12-16.
- Checked: ruff clean; environment B passes; lychee 0 errors; page exported and read at desktop width.
- Definition of Done #5 (can explain the decisions without help) is @yaitorr's to attest to.

Figure fixes after the PR opened (2026-12-16), at Yai's request ('fix the outstanding figure issues and omissions'), carried in PR #70 by Yai's choice:
- Colour names the detector only (decision-187): sentinel-how-early draws its three lines in Sentinel's blue, solid, dashed and dotted; sentinel-recall-by-overlap and sentinel-conda-beside-pan2012 draw their groups as circle and square in Sentinel's blue.
- New registered figure sentinel-false-alarms-by-author-count (TASK-15's two-person finding, by length band), placed on the page under 'False positives on harmless chat' and in the report as Figure 13; game chat's figure is now numbered Figure 14.
- Report tables renumbered in order of first mention: the data profile is Table 1, Sentinel's costs Table 2, the NIST properties Table 3 (there were two Table 2s); both captions now in the figures' style.
- Slide 6 drops its fourth bullet (first flags do not wait for the marked lines), which its figure does not show; the result stays in the script and the be-ready notes name comparison-first-flag-placement to show if asked. Slide 7's be-ready notes add the two-person finding and its figure. The PowerPoint deck needs the same slide 6 change.
- No slide shows comparison-caught-against-random: left as is, since slide 6's figure carries the comparison and the random baseline is d1's own result (report Figure 5).
Code written by Claude Code at Yai's direction.

Correction to the note above: comparison-caught-against-random is not settled. Slide 8's script (David's) says d1 caught less grooming than random flagging would, and nothing on that slide shows it. Whether slide 8 shows the figure is David's call, to be put to him by Yai; nothing was changed.

Brief edits A and B approved by David (dbmn2212) in PR #70's conversation on 2026-12-16, as decision-55 requires. Not yet published to the brief: publishing waits on Yai.
Correction to the figure-fix note: 'the PowerPoint deck' means the deck in the Slides artifact, which will be exported to PowerPoint once complete (David, PR #70). That deck needs the same slide 6 change.

Review fixes to the figure work (code and editorial reviewers, 2026-12-16):
- PAN-2012's 3+ author chats are the circle in both sentinel-false-alarms-by-author-count and sentinel-conda-beside-pan2012; a test pins it.
- The page's callout now states the two-person gap within each length band, worded from the rates.
- One helper reads the PAN-2012 rate both band charts share. A dumbbell draws exactly two groups.
- comparison-how-early's spec changed too: longer legend swatches, as every pattern-keyed figure now has. sentinel-recall-by-overlap stacks its legend. Both are recorded in decision-187.
- Drafts: 🟡 deck markers on slides 5 and 6 (Yai updates the Slides artifact deck after merge, when the site republishes the figure). 🔵 on slide 8 for David's call on comparison-caught-against-random. 🟡 on Claude's new caption sentences in report.md. The Table 2 and 3 captions were only restyled to the figures' form, with no new words, so they carry no marker.
- Open for Yai: whether d1-question-yes-share keeps filled against hollow circles for its groups or moves to shapes; report/README.md's sizing paragraph under 'Building the figures', stale before this change.

Test fixes from the quality reviewer's mutation runs (2026-12-16): the figure tests now assert that each line keeps its own pattern and each group its own shape, that dots are filled, the legend layout and swatch length, and that each band chart's axis ends on the first 5-point tick above its highest interval. Seven formerly surviving mutations now fail. A Flagged-to-Full slice swap still passes, and cannot be caught with this data: within the 10+ bands both slices hold the same chats, as the test's docstring says.

Brief edits A and B published on 2026-12-16 at Yai's go-ahead, after David's approval in PR #70 (decision-55): brief version 1797448416-ffed, with the update line as proposed above. David's decision-179 brief edit, with his addition on the inversion line, is not part of this task and is not published.

d1-question-yes-share moved to shapes at Yai's choice (2026-12-16): grooming is the circle and harmless the square, both filled in d1's orange, so hollow keeps one meaning across figures, a result to read with caution. Its caption in report.md, the page's text and report/README.md say circle and square; decision-187's consequences updated, and its open question is closed.

decision-179's brief edit published at Yai's go-ahead (2026-12-16, brief version 1797448776-b993), with David's addition on the inversion line (a consideration for future deployment and testing); his approval was given in this PR's conversation because PR #68 had merged. decision-179 now records his confirmation of its items 2 and 3. His calibration limitation sentence for the report stays his to write (Yai's choice). Review fixes to the yes-share change: a shared _group_shape helper for the shape legend, the dead resolve_legend dropped, and the test pins the group names to their shapes and rules out every other per-group encoding (two mutations checked).
<!-- SECTION:NOTES:END -->
