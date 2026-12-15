---
id: TASK-15
title: False-positive analysis on benign chat
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-15T14:26:51Z'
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
- [ ] #1 CONDA obtained and recorded in data/README.md
- [ ] #2 False-positive rates for each detector on CONDA and on PAN-2012 non-grooming chats at the operating threshold
- [ ] #3 Slang-heavy versus standard-English comparison with a stated grouping method
- [ ] #4 Failure patterns described qualitatively without quoting raw chat; results aggregate only
- [ ] #5 A CONDA loader implementing the DatasetLoader protocol (decision-1), with a smoke test that runs only when the data is present, like the PAN-2012 one
- [ ] #6 A stopped d1 run on CONDA resumes where it left off, losing at most the conversation in progress: each finished conversation is saved under results/private/ before the next starts, a restart rebuilds CONDA's own hash order and skips saved ids, and a test on synthetic data stops a run and checks the resumed output matches an uninterrupted one
- [ ] #7 PAN-2012 false positives cite TASK-13's post-hoc per-question check (results/d1_pan2012_question_share.json): d1's alert-driving questions answer yes as often on PAN-2012's harmless chats, which include adult sexual chat, as on grooming
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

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
<!-- SECTION:NOTES:END -->
