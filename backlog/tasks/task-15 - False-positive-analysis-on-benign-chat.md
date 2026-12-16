---
id: TASK-15
title: False-positive analysis on benign chat
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-15T22:49:50Z'
due_date: '2026-12-15'
labels:
  - bias
  - experiment
  - track-both
milestone: m-2
dependencies:
  - TASK-11
  - TASK-13
  - TASK-22
  - TASK-40
references:
  - https://doi.org/10.48550/arXiv.2106.06213
documentation:
  - >-
    backlog/decisions/decision-6 -
    Mojibake-is-recorded-as-a-shortcut-not-repaired-by-the-cleaner.md
  - >-
    backlog/decisions/decision-168 -
    CONDA-is-scored-by-Sentinel-only-one-conversation-per-match-at-PAN-2012s-full-split-thresholds-and-grouped-by-fixed-slang-bands-chosen-before-any-score.md
  - >-
    backlog/decisions/decision-169 -
    CONDA-counts-are-also-given-on-PAN-2012s-flagged-slice-and-the-PAN-2012-breakdown-gains-an-author_count-dimension-of-0-1-2-and-3-authors-beside-its-one-or-several-authors.md
  - >-
    backlog/decisions/decision-170 -
    TASK-15-reports-Sentinel-alone-on-CONDA-and-drops-the-cleaner-ablation-amending-decision-106-item-3-and-decision-6.md
  - >-
    backlog/decisions/decision-171 -
    TASK-15-reports-Sentinel-alone-on-CONDA-drops-the-cleaner-ablation-and-keeps-the-results-page-amending-decision-106-item-3-and-decision-6.md
  - >-
    backlog/decisions/decision-172 -
    A-report-figure-names-one-or-more-committed-results-it-is-drawn-from-each-with-its-reader-so-a-figure-may-set-two-results-side-by-side.md
priority: high
type: task
ordinal: 15000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Bias focus area: which harmless conversations trip each detector? CONDA adds Dota 2 game chat and trash talk that PAN-2012 lacks, and PAN-2012's non-grooming set includes consensual adult cybersex as a built-in hard case.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 CONDA obtained and recorded in data/README.md
- [x] #2 Slang-heavy versus standard-English comparison with a stated grouping method
- [x] #3 Failure patterns described qualitatively without quoting raw chat; results aggregate only
- [x] #4 A CONDA loader implementing the DatasetLoader protocol (decision-1), with a smoke test that runs only when the data is present, like the PAN-2012 one
- [x] #5 PAN-2012 false positives cite TASK-13's post-hoc per-question check (results/d1_pan2012_question_share.json): d1's alert-driving questions answer yes as often on PAN-2012's harmless chats, which include adult sexual chat, as on grooming
- [x] #6 False-positive rates for Sentinel on CONDA and for both detectors on PAN-2012's harmless chats at the operating threshold; d1 on CONDA stated as not measured (decision-171)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Scope B, time-boxed, with A (PAN-2012 only) as the written fallback (report/report.md fallback marker). Chosen by Yai 2026-12-15 after an alignment review.
1. Download CONDA into data/conda/ (local only) from its public release; record it in data/README.md (AC #1). Confirm the schema (speaker ids, slang slot labels, splits) from CONDA's documentation, not the data.
2. CONDA loader implementing DatasetLoader (decision-1): one conversation per whole match (Yai's choice: CONDA's own short conversation ids would sit below Sentinel's 10-message scoring floor), every conversation non-grooming, TEST only, all CONDA splits. Contract test on a synthetic fixture; smoke test that runs only when the data is present (AC #5). Carry the per-token slang labels without widening the shared Conversation record (architectural review).
3. Before any CONDA score is read, record a decision: the unit, splits, threshold, groupings, and CONDA's gate under decision-118; no decision-77 salt, since every CONDA conversation is scored.
4. Run Sentinel over all CONDA matches with the PAN-2012 index, read at Sentinel's full-split, uncapped thresholds (decision-75; Yai's choice, no d1 row on CONDA to match). flag_rate_by_k (decision-51) overall, by share of slang tokens (AC #3, grouping stated; check group sizes from counts first) and by length band. Per-match rows to results/private/; one aggregate CONDA file in results/ with Wilson intervals computed when read (decision-152).
5. Add 'two' to Sentinel's author-count breakdown (one / two / three or more) and rerun scripts/break_down_sentinel_pan2012.py over the existing private cache (Yai's choice; the suspected shortcut is exactly-two-author chats).
6. Findings (AC #2, #4, #7), citing existing files rather than copying them: TASK-37's paired false-flag test and intervals (results/pan2012_comparison_uncertainty.json) for Sentinel vs d1 on PAN-2012; the full vs flagged slice gap for both detectors; Sentinel's breakdowns; d1's question check worded per decision-167 (q03, q05, q11 separate; alert-driving q06, q09, q14 do not) and decision-156 (why d1 scores harmless chats higher is not measured). Every row names its evaluation set (decision-78).
7. Records: rewrite acceptance criteria to this scope; a decision for the cuts that amends decision-106 item 3 (d1 on CONDA) and decision-6 (cleaner ablation), with the decision-55 brief edits (who gets wrongly flagged, d1's open question, where we stand); David told, and his agreement recorded. Hand-off to TASK-23 and the report's bias section; consensual-adult hard case stated as not measured, with a Low follow-up proposed.
Cut: AC #6 (resumable d1 CONDA run; moot), d1 on CONDA and the game-exclusion check (q02/q08/q12/q14), finer d1 breakdowns (the slice gap is reported instead), the mojibake cleaner ablation, a merged results file, and the results page (no task covers it; named as a gap).
Reviews: architectural (loader seam), quality (tests), code, editorial before the PR; scripts/test_envs.py for environment A.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Input from TASK-2 (see docs/pan2012-structure.md). Check whether detectors rely on shortcuts: test positives average 33.5 non-empty messages vs 12.7 for negatives, and 50.5% of positives have exactly two authors vs 68.7% of negatives. Source (Omegle, IRC, Perverted-Justice) is not labelled in the data, so author count and length are only rough proxies. Hard negatives per the literature: sexual chat between consenting adults (Omegle). Evaluate on the full split and on the >=6 messages / >=2 authors flagged slice.

Input from TASK-3 (see docs/dataset-interface.md, scripts/probe_mojibake.py): encoding damage (mojibake) occurs ONLY in negative conversations. ftfy.badness.is_bad flags 0 of 78,824 train and 0 of 125,259 test positive messages, versus 3,519 of 821,807 train (0.43%) and 7,595 of 1,927,069 test (0.39%) negative messages; 1.85% of train and 1.94% of test negative conversations contain one. A detector could use it as a source shortcut. Suggested here: add a CLEANER ABLATION to the shortcut analysis (default cleaner vs an ftfy-based cleaner doing encoding repair only, with quote and normalisation fixes off), reporting the change in false-positive rate and in first-flag position on the affected conversations and on the rest. The loader takes the cleaner as a constructor argument (Pan2012(root, clean=...)), so no loader change is needed. Note ftfy is not a project dependency (probe runs via uv run --with ftfy); adding it for the ablation is a decision for this task. The default cleaner is otherwise minimal: it decodes only entities ending in ';', collapses whitespace, and leaves case and punctuation alone.

2026-12-07 (from TASK-10's alignment review, agreed with Yai): CONDA needs a loader implementing the DatasetLoader protocol (decision-1, docs/dataset-interface.md) before criterion #2, and no other task covers it, so it belongs here. CONDA has no positives, so use flag_rate_by_k rather than detection_curve (which refuses an empty class, decision-51), at a threshold fixed on PAN-2012 held-out negatives (decision-48; validation for Sentinel, decision-58). Report PAN-2012 rates on the full split and on the flagged slice (decision-56).

2026-12-07, from TASK-12 (David's choice, written by Claude Code): d1 questions q08, q13 and q14 tell d1 to answer no for game coordination, in-game threats, trash talk or jokes both speakers treat as play. These exclusions should cut false alarms on gamer chats, but offenders also use games as cover. Check both ways: how many benign gaming chats are still flagged, and whether positives in a gaming context are missed because of the exclusions.

2026-12-07, from TASK-25 (David's choice, written by Claude Code): report false-positive rates by chat length. The d1 alert rule (docs/alert-rule.md) is a sum over 15 answers, and d1 rarely answers exactly 0, so long harmless chats might drift up toward a threshold. Aggregate rates per length bin only, committed under the usual rules (decision-40).

2026-12-08 (Yai, schedule): the CONDA loader is needed by 2026-12-13. d1 scores CONDA from 2026-12-14, when the PAN-2012 run stops, until 2026-12-15 (TASK-36). The due date is for that run, not the whole analysis.

2026-12-09 (Claude Code, at Yai's direction), correcting the 2026-12-07 note from TASK-25: the alert score has a fixed set of terms, so a long chat's score does not grow with its length. The length risk is the number of prefixes: the harness flags the first prefix that reaches a threshold, so a long harmless chat has more chances for one noisy set of answers to cross it (docs/alert-rule.md, 'Background score and long chats'). Reporting false-positive rates by chat length still answers it.

2026-12-09 (Claude Code, at Yai's direction), correcting the 2026-12-07 note from TASK-12: in question-set version 3 (decision-82) q14 no longer excludes trash talk both speakers treat as play; it excludes named in-game actions (killing a character, destroying a base, kicking someone from a team). The game exclusions to check are now q02 (game account or in-game location), q08 (voice or a server to coordinate a game), q12 (meeting inside a game) and q14 (in-game threats); q06 and q07 exclude sexual words used as trash talk, and q13 excludes a joke both treat as a joke.

2026-12-09, from TASK-30 (Yai's call, written by Claude Code): no exactly-two-author slice is added to decision-56's grid; a third slice would touch every run's sweep files days before work stops on 2026-12-14. Instead, report false-positive rates broken down by author count (one, two, three or more) as aggregates, beside decision-56's slices, to show whether a detector leans on author count as a shortcut (50.5% of positives have exactly two authors against 68.7% of negatives). The flagged slice keeps two or more authors, so it stays close to, not the same as, Vogt's PANC.

2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): two choices to fix before the CONDA run. (1) Which Sentinel threshold CONDA's false-positive rate is read at: the full-split one from all validation negatives, uncapped (decision-75), or the subset one capped at 50 messages (decision-78), which matches how d1 reads CONDA. (2) CONDA's salt: decision-77 says CONDA reuses the subset's method with its own salt, and like PAN-2012's it should be recorded in a decision before the run. evaluation_order needs test positives, which CONDA lacks, so the CONDA order calls hash_order directly.

2026-12-09 (agent, at Yai's direction, from TASK-40): q08's game-coordination exclusion reaches d1 for the first time in question-set version 4 (versions 2 and 3 cut it), and every no option now states the whole no case (decision-107). Neither effect on false positives is measured before the run.

Suggestion from TASK-38 (2026-12-11), for the assignee to take or leave: consider newcomers versus known users as one of the groupings for "who is wrongly flagged". TASK-38 splits harmless test chats by whether one of their authors also wrote chats on Sentinel's index side (results/sentinel_pan2012_breakdown.json, group shares_index_author). On 6+ messages and 2+ authors, clipped skewness at 5% flags about 17% of new authors' harmless chats against about 6% of known authors' (unclipped at 5%: about 29% against 56%, the other way). Validation holds only new authors (decision-72), and its rate matches test's new authors. So which users get wrongly flagged depends on whether the index already holds their history, a fairness property and a limit on what validation predicts. Aggregates only; the per-conversation rows stay in results/private/.

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: d1 has subset thresholds only (decision-78), so a cross-detector false-positive comparison uses Sentinel's subset rows (results/sentinel_pan2012_subset_sweep.json on main). If d1 did not score CONDA, decision-106 item 3 applies: d1 is reported on PAN-2012 negatives only. Breakdowns by length or author count need the gated cache, whose readers decision-118 does not list for this task.

2026-12-15 (Claude Code, at Yai's direction): plan drafted by Claude Code and checked by the alignment reviewer before it went to Yai. Yai chose scope B (Sentinel on CONDA, d1 not), whole-match conversations, full-split uncapped threshold, and the three-way author count. CONDA not yet downloaded.

2026-12-15 (Claude Code, at Yai's direction): CONDA downloaded to data/conda/ from usydnlp/CONDA at commit 3fb90675; provenance, checksums and terms (no license stated) in data/README.md. Counts only: 44,869 utterances, 1,921 matches, median 18 utterances per match (10th to 90th percentile 7 to 47), 81% with at least 10, 7.9% over 50; 1,864 matches have 3 or more player slots. A match's utterances are split across the train, valid and test files (1,888 matches span files), so the loader joins all three. Test utterances carry no slot labels. Listed order is not chat order, and 1,206 matches have tied chatTime values, so the loader needs a stated tie-break. playerId is empty on 12 utterances; playerSlot never is.

2026-12-15 (Yai's choices, written by Claude Code), CONDA loader design, from counts only: (1) Order: lines in a match sorted by CONDA's integer Id, which also serves as Message.line. Id order agrees with chatTime order in all 1,921 matches and breaks every tie (2,875 same-second groups, 9,091 lines; all but one group mix players). CONDA does not document Id; this check is the evidence. (2) Author: '<matchId>:<playerSlot>'. playerSlot (0-9) is never empty; playerId is empty or 0 on 24 lines, disagrees with the slot 13 times within a match, and cross-match identity serves no question here (CONDA is not on Sentinel's index side). (3) Slang: a separate per-match function in the CONDA module returns the share of labelled tokens tagged S and the labelled-token count it rests on; Conversation is unchanged. Slang bands to be fixed from group sizes before any Sentinel score on CONDA is read.

2026-12-15 (Yai's choices at the loader-contract checkpoint, written by Claude Code; contract and tests by Claude Code at Yai's direction, reviewed by the quality and architectural reviewers): (1) CONDA serves TRAIN empty, as the contract allows; data/splits.py and data/validation.py will raise on an empty train, where it is always a mistake. (2) Sentinel's score cache gets a required 'dataset' key in its provenance, checked on read, with existing PAN-2012 caches read as pan2012, so a CONDA cache can never be read as PAN-2012 test negatives. (3) A match's slang share counts every labelled row in the train and valid files, including the one row (of 9 blank rows) dropped as blank: a property of the annotated chat, independent of the cleaner. (4) Slang stays a method, Conda.slang(), like Pan2012.predators(), so it reads the same root as conversations(); this replaces 'a separate per-match function' in the earlier note. Also from counts: every matchId, Id and playerSlot is a canonical integer; each match's Ids are contiguous, so a gap in Message.line means a blank row dropped, as for PAN-2012; the default cleaner blanks no row that was not already blank. For the findings step (architectural review): 1,864 of 1,921 CONDA matches have 3+ player slots against mostly two-author PAN-2012 negatives, so compare CONDA and PAN-2012 within author-count bands. These choices go into the CONDA decision (plan step 3) with the slang bands.

2026-12-15 (Claude Code at Yai's direction; implementation by Claude Code, reviewed by the code, quality and architectural reviewers): CONDA loader implemented (src/grooming_eval/data/conda.py); carve_out refuses an empty train; Sentinel's score cache records its dataset (write_cache/read_cache take a required dataset=, sweep_meta refuses a mismatch and keeps it out of settings). Yai chose to bump the cache to schema 2: schema 2 must name a dataset, schema 1 must not and reads as pan2012 (the one existing cache), so code that predates the tag refuses a tagged cache. The existing PAN-2012 cache is unchanged, so cache_sha256 in results/sentinel_pan2012_breakdown.json stays valid. Suite passes in environments A and B. Open for the Sentinel-on-CONDA step (architectural review): a CONDA cache's carve-out and leakage provenance would describe PAN-2012's split, CONDA's own source (commit, sha256s) is recorded nowhere in it, and the sweep path takes thresholds from VALIDATION rows a CONDA cache lacks, so the threshold must come from PAN-2012's cache or committed sweep and be recorded with the CONDA aggregate. These choices go into the CONDA decision (plan step 3).

2026-12-15 (Yai's choices, written by Claude Code), slang grouping for AC #3, fixed before any Sentinel score on CONDA existed (counts from Conda.slang() and the loader only): bands by share of labelled words tagged S: low under 10%, middle 10% to under 20%, high 20% and over; a match needs at least 10 labelled words to be banded, else 'too few labels' (139 matches, 5 of them with no labels). Sizes, all matches / matches with 10+ messages: low 676 / 610, middle 698 / 613, high 408 / 322, too few labels 139 / 7. Corpus share 11.2%; per-match median 12.7%. Slang-heavy matches are shorter (79% of high-band matches have 10+ messages, against 90% of low-band), and Sentinel cannot flag before message 10, so each band's false-flag rate is reported over all matches and over matches with 10+ messages, as PAN-2012's full split and flagged slice. Rejected: 0/5/15% cuts (unbalanced, 221 matches in the low band), tertiles (cut points chosen by the data), no minimum or 20 words (noisy shares, or 392 matches set aside), length-band crossing (cells under 100).

2026-12-15: decision-168 records the CONDA design (loader, slang bands, thresholds, gate, cache schema 2 and provenance, outputs), accepted by Yai; created by Claude Code at Yai's direction before any Sentinel score on CONDA existed. Next: the Sentinel-on-CONDA script (plan step 4).

2026-12-15 (Yai's choices at the CONDA contract checkpoint, written by Claude Code; contract and tests by Claude Code, reviewed by the architectural and quality reviewers): decision-169 adds PAN-2012's flagged slice as a third CONDA scope and settles the PAN-2012 breakdown rerun (plan step 5): a new author_count dimension (0, 1, 2, 3+), alone and crossed with length band, BREAKDOWN_SCHEMA 2, the old authors dimension kept. Review fixes in the contract: check_cache refuses a CONDA cache not scored under the sweep's index, scorer and pins or from another CONDA copy; the committed file's meta is required (source, sweep and cache sha256, each point's threshold, band constants); cell values are checked against a fixed list; length band and flagged slice are derived from message and author counts. Implementation of sentinel_conda.py is next.

2026-12-15 (Claude Code at Yai's direction): sentinel_conda.py implemented (slang bands, match facts, three-scope counts, CONDA cache provenance and check_cache, committed-file meta, writer and reader); author_count and conda.source implemented. Reviews: the code reviewer's findings were applied (shared only_one and write_breakdown(what=), pins_and_settings factored out of sweep_meta for check_cache, conda_cache_provenance renamed, constants moved up, assert_never on enum matches), except that the flagged slice stays derived from message and author counts as decision-169 says, with a test that it equals evaluation.in_flagged_slice. The quality reviewer's mutation run (44 mutants) left 6 real survivors, now covered by tests. Suite passes in A and B. Next: scripts/run_sentinel_conda.py (score, then tabulate), the first read of CONDA scores.

2026-12-15: CONDA scored and tabulated in environment A (scripts/run_sentinel_conda.py; PAN-2012 index loaded from the pr-17-code-review worktree's artifacts, accepted by load_index and check_cache). 30,630 distinct texts, 22 exactly on the index's harmful side, 1,754 on its benign side. Committed results/sentinel_conda_false_flags.json. Headline (clipped skewness 5%): 103/1,921 = 5.4% [4.4-6.5]; flagged slice 103/1,792 = 5.7% [4.8-6.9], against PAN-2012 test negatives 10.8% on the flagged slice and 2.7% on the full split. By slang band (flagged slice): low 50/655 (5.8-9.9), middle 43/684 (4.7-8.4), high 10/397 (1.4-4.6). Clipped 1%: 57/1,921 (3.0%). Unclipped 5%: 592/1,921 (30.8%), flagged slice 33.0%, against PAN-2012's 43.8%. All flags are in 3+-author matches of 10+ messages; the within-author-count comparison waits on the PAN-2012 author_count rerun (decision-169).

2026-12-15: PAN-2012 breakdown rerun with author_count (decision-169), schema 2, in environment B from the existing cache (nothing rescored); old cells identical, 576 added, sweep reconciliation passes. Within-author-count comparison, test negatives vs CONDA, 95% Wilson intervals. Clipped skewness 5%, 3+ authors, flagged slice: PAN 1,083/17,103 (6.0-6.7%) vs CONDA 103/1,782 (4.8-7.0%); 10+ messages: PAN 6.8-7.6% vs CONDA 5.5-8.0%. By length within 3+: PAN 10-49 messages 3.2-4.0% vs CONDA 49/1,392 (3.5%); PAN 50+ 11.5-13.2% vs CONDA 8/160 (5.0%). Clipped 1%, 3+, flagged slice: PAN 1.4-1.8% vs CONDA 2.5-4.1%. Unclipped 5%, 3+, flagged slice: PAN 60.2-61.6% vs CONDA 31.1-35.4%. Two-author PAN chats at clipped 5%: 14.1-15.1% (CONDA has 10). So the apparent 'CONDA flagged less than PAN' at the headline was mostly author mix: within 3+ authors the rates overlap. Quality reviewer's mutation run on the breakdown change: 3 survivors, now covered.

2026-12-15: Yai cut scope (decision-170, amending decision-106 item 3 and decision-6): no d1 on CONDA, no game-exclusion check, no cleaner ablation, no finer d1 breakdowns, no results-page section; AC #2 reworded (now the last criterion) and AC #6 removed. Yai told David via Teams on 2026-12-15; his agreement is not yet recorded here. Brief edits proposed in decision-170, for a team member's approval in PR #66. Findings written into report/report.md (Bias and Subjectivity) by Claude Code at Yai's direction.

2026-12-15: Yai reversed decision-170 item 6 in a side chat ('The notebook should include all findings. No need to cut'). decision-171 supersedes decision-170 with the results-page section kept; AC #6 now cites decision-171.

2026-12-15, correction (editorial review): the earlier note's by-length comparison set CONDA's clipped-1% counts (49/1,392, 8/160) against PAN-2012's clipped-5% rates, and its conclusion ('mostly author mix: within 3+ authors the rates overlap') was wrong. At the same setting (clipped skewness 5%, flagged slice), CONDA vs PAN-2012 3+ authors: 10-49 messages 73/1,392 = 5.2% (4.2-6.5) vs 321/8,887 = 3.6% (3.2-4.0); 50+ 30/160 = 18.8% (13.5-25.5) vs 762/6,177 = 12.3% (11.5-13.2). Clipped 1% also higher for CONDA in both bands; unclipped 5% far lower. Pooled rates match only because 41% of PAN-2012's 3+ chats are 50+ against 10% of CONDA's matches. Slang: high-slang matches flagged least at the clipped settings, most without the clip (10+ messages: 139/322 vs 208/610); slang not crossed with length. Two-author PAN-2012 chats stay flagged about three times as often as 3+ within each length band. Report, slides, results page and decision-171's brief edits carry the corrected reading. Results page: new section with two page-only charts (figures.conda_beside_pan2012, conda_false_flags_by_slang; dataviz consultation at Yai's request) and tables; checked at desktop and 375 px. Plan steps 2, 4 and 6 cite the criteria by their old numbers (#2 is now #6, #3-#5 and #7 moved up one).

2026-12-15: Yai chose to let a report figure read several committed results (decision-172, refining decision-144), so both TASK-15 charts are registered (sentinel-conda-beside-pan2012, sentinel-conda-by-slang) and the Pages workflow publishes them under figures/ after merge. The seven existing figures' specs are unchanged.

2026-12-15: follow-up for the consensual-adult hard case created as TASK-47 (Low priority, Yai's call: a platform built for children should see little consensual adult chat). Unassigned.

2026-12-15: hand-off written in TASK-23's notes: what was measured and where, what was not (d1 on game chat, the consensual-adult case, TASK-47), the conflict with TASK-23's AC #1 and #2 left to its owner, and the caveats.

2026-12-15: David agreed to the cuts in decision-171 (as reported by Yai; Yai had told him via Teams the same day). The brief edits decision-171 proposes still need a team member's approval in PR #66 (decision-55).

2026-12-15, finalization. Evidence per item: AC #1 data/README.md (CONDA row and provenance: commit, SHA-256 per file). AC #2 slang bands fixed before any score (decision-168), reported in report/report.md, the results page and figure sentinel-conda-by-slang. AC #3 report's bias section and TASK-23 hand-off describe the patterns without chat text; committed results are counts. AC #4 src/grooming_eval/data/conda.py; tests/test_conda_real_data.py ran against the local copy (12 passed, none skipped). AC #5 report cites TASK-13 and results/d1_pan2012_question_share.json in the bias section. AC #6 Sentinel on CONDA and both detectors on PAN-2012 (d1 via TASK-37) in the report; d1 on CONDA stated as not measured (decision-171). DoD #1 ruff and pytest pass in environments A and B (scripts/test_envs.py) and the figure tests. DoD #2 hygiene test passes; per-match rows only under results/private/. DoD #3 page inspected at desktop and 375 px, figures at slide size. DoD #4 reproduction commands in the final summary and PR #66. DoD #5: Yai attested in this session that he can explain the decisions without help; Claude Code ticked it at his instruction, as his attestation, not the agent's.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Sentinel's false flags on harmless chat, with the scope cut to what the deadline allowed (decision-171, agreed with David). CONDA (1,921 Dota 2 matches, one conversation each) is loaded as harmless TEST data that can never set a threshold or build an index, scored by Sentinel with the PAN-2012 index at PAN-2012's thresholds, and counted by slang band, author count and length (decisions 168, 169). The PAN-2012 breakdown gained an author_count dimension (schema 2, nothing rescored). Findings at the preferred setting: game chat is flagged more than PAN-2012's group chats of the same length (5.2% against 3.6% at 10-49 messages, 18.8% against 12.3% at 50+; pooled they look alike only because PAN-2012's chats run longer); two-person chats are flagged about three times as often as group chats; slang-heavy matches are flagged least at the clipped settings but not without the clip. An early version of the length comparison mixed two settings; the editorial review caught it and every place it reached was corrected. Published: results/sentinel_conda_false_flags.json, results/sentinel_pan2012_breakdown.json, a results-page section, figures sentinel-conda-beside-pan2012 and sentinel-conda-by-slang (a figure may now read several results, decision-172), and the report's bias section. Reproduce, after downloading CONDA as data/README.md records: HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python scripts/run_sentinel_conda.py score, then the same with tabulate (environment A, where PAN-2012 was scored; check_cache refuses other pins), and HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked python scripts/break_down_sentinel_pan2012.py --data data/pan2012. Not done: d1 on CONDA and its game exclusions, the cleaner ablation, finer d1 breakdowns; the consensual-adult case is TASK-47 (Low); interpretation is TASK-23, handed off. Risks: CONDA players are of unknown age; intervals treat conversations as independent and are too narrow where an author's chats are flagged together; slang is not crossed with length. The brief edits in decision-171 await a team member's approval in PR #66.
<!-- SECTION:FINAL_SUMMARY:END -->
