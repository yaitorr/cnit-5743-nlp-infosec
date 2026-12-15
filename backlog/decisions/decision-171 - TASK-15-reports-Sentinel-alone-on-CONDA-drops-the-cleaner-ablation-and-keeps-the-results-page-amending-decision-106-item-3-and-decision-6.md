---
updated_date: '2026-12-15T21:45:32Z'
id: decision-171
title: >-
  TASK-15 reports Sentinel alone on CONDA, drops the cleaner ablation and keeps
  the results page, amending decision-106 item 3 and decision-6
date: '2026-12-15T21:39:34Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-106 item 3 gave d1 on CONDA the time after its PAN-2012 run, until 2026-12-15 00:00 EST, and said that with fewer than 500 CONDA conversations scored, TASK-15 reports Sentinel on CONDA and d1 on PAN-2012 negatives only. d1's PAN-2012 run used the window, so d1 scored no CONDA conversation. decision-6 handed TASK-15 a cleaner ablation (encoding repair only). Yai cut TASK-15's scope on 2026-12-15, with the report due, and told David the same day. This decision supersedes decision-170, which also cut the results-page section; Yai reversed that item the same day.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. d1 is not run on CONDA. TASK-15 reports Sentinel on CONDA (decision-168) and both detectors on PAN-2012's harmless chats, citing TASK-37's paired test for the comparison: decision-106 item 3's fallback, now taken.
2. d1's game exclusions (q02, q08, q12, q14) are not tested; the report names them as not measured.
3. The cleaner ablation decision-6 handed to TASK-15 is dropped; the mojibake finding stays a recorded shortcut.
4. Finer d1 breakdowns are not run; the full versus flagged slice gap stands in for them.
5. The consensual-adult hard case is stated as not measured, with a Low follow-up task proposed for it.
6. The results page (notebooks/overview.py) gets a TASK-15 section with all of the findings, read from committed results only (decision-104). Yai, 2026-12-15: "The notebook should include all findings. No need to cut."

Proposed brief edits (decision-55; published only after a team member approves them in the pull request that carries this decision):
a) d1 card, Open question. Now: 'How well does it handle slang-heavy game chat without training on it?' Contradicted by: d1 was not run on game chat. New: 'How well does it handle slang-heavy game chat without training on it? We did not get to test this.'
b) What we'll measure, Who gets wrongly flagged. Now: 'We'll test on PAN-2012's non-grooming chats and on Dota 2 game chat (CONDA), and compare slang-heavy and standard English. Does toxic gamer banter get mistaken for grooming? PAN-2012's non-grooming chats also include consensual adult cybersex, a built-in hard case.' Contradicted by: only Sentinel was run on CONDA, and the consensual-adult case was not measured. New: 'We test both detectors on PAN-2012's non-grooming chats, and Sentinel on Dota 2 game chat (CONDA), comparing slang-heavy and standard English. Does toxic gamer banter get mistaken for grooming? PAN-2012's non-grooming chats also include consensual adult cybersex, a built-in hard case we did not get to measure.'
c) Where we stand. Now lists as next: 'false positives on PAN-2012's non-grooming chats and on CONDA, and what they mean for the people flagged'. New: keep 'what they mean for the people flagged' under next, and add to what is done: 'False positives on PAN-2012's non-grooming chats and, for Sentinel, on CONDA: game chat is flagged more than other group chat of the same length, slang-heavy matches are not flagged more at the preferred setting, and long chats between two people are flagged most.' The update line says so.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The brief's d1 open question stays unanswered and its bias section names CONDA for both detectors, so both need the brief edits above. TASK-15's acceptance criterion #2 is reworded and #6 (resuming a d1 CONDA run) is removed. TASK-23 interprets Sentinel's patterns only; d1 on game chat is a limitation in the report. The page's "False positives on harmless chat" placeholder is replaced by the findings.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Run d1 on a small CONDA sample after the window: rejected, decision-106 closed the window and a sample under 500 gives an interval too wide to compare. Keep the cleaner ablation: rejected for time, and nothing downstream needs it.
<!-- SECTION:ALTERNATIVES:END -->

