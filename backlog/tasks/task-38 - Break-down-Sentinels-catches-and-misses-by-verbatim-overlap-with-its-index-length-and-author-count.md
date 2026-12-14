---
id: TASK-38
title: >-
  Break down Sentinel's catches and misses by verbatim overlap with its index,
  length and author count
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-09T18:29:36Z'
updated_date: '2026-12-12T16:39:26Z'
labels:
  - sentinel
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-11
documentation:
  - >-
    backlog/decisions/decision-135 -
    TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md
  - >-
    backlog/decisions/decision-136 -
    TASK-38-bands-conversation-length-at-1-5-6-9-10-49-and-50-messages-edges-taken-from-the-code.md
  - >-
    backlog/decisions/decision-137 -
    TASK-38-commits-two-way-cross-tabs-of-Sentinels-flags-whole-with-no-small-cell-suppression.md
  - >-
    backlog/decisions/decision-138 -
    TASK-38-bands-conversation-length-at-0-1-5-6-9-10-49-and-50-messages-with-0-for-conversations-the-loaders-cleaning-leaves-empty.md
  - >-
    backlog/decisions/decision-139 -
    TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md
  - >-
    backlog/decisions/decision-140 -
    TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md
  - >-
    backlog/decisions/decision-141 -
    TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md
  - >-
    backlog/decisions/decision-142 -
    TASK-38-analyses-the-two-reported-points-and-unclipped-skewness-at-the-5-target.md
  - >-
    backlog/decisions/decision-144 -
    Each-report-figure-names-the-committed-result-it-is-drawn-from-with-the-reader-that-loads-it-so-a-figure-from-a-new-result-file-needs-only-a-new-FIGURES-entry.md
priority: medium
ordinal: 34000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief asks whether Sentinel misses tactics that look like nothing in its index, and Milestone 2 asks where index matching does well and where it falls short. No task answers either. TASK-11's results make the question pressing. 42,880 index texts also appear word for word in PAN-2012's test split (the sweep's leakage counts; PAN-2012 conversations share many stock lines). So part of Sentinel's recall may come from repeated lines rather than recognised tactics. If most catches contain a line the index already holds, the index has seen these conversations rather than learned the tactics, and the report has to say so.

TASK-11 also found that thresholds do not carry over from validation to test evenly. Unclipped skewness reaches about twice its validation false-positive rate on test, and the flagged slice reaches less than validation. This task can explain that from the same aggregates.

Inputs: TASK-11's private message-score cache (results/private/) and the committed sweep's thresholds. The index texts can be rebuilt from the data with grooming_eval.sentinel_run.index_inputs, without encoding, so nothing needs rescoring. Agreed with Yai on 2026-12-09: Medium priority, below TASK-13 and TASK-29, about half a day of work.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 At the reported operating points (clipped skewness at the 5% and 1% targets), test conversations on the full split and the flagged slice are counted as flagged or not by: whether any message also appears verbatim in the index, length band, and one author or several; every cell carries its n
- [x] #2 The share of caught grooming conversations with no message verbatim in the index is reported, with recall recomputed on those conversations alone, and the result says whether Sentinel's recall holds without verbatim overlap
- [x] #3 The gap between validation and test false-positive rates is shown per configuration and slice, and at least one explanation (for example length or shared authors) is checked against aggregate counts
- [x] #4 Committed output is aggregates only (no ids, text or dataset order); anything per conversation stays in results/private/; no rescoring is needed
- [x] #5 notebooks/overview.py shows the breakdown under Sentinel's results, read from the committed file
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
For TASK-32 (trustworthy computing, David), robustness and fairness: an evasion hypothesis this task raises but cannot test. Harmless chats by authors already on the index side score differently from new authors' chats (see the shares_index_author cells and the page). An account that builds a harmless history before grooming (aging) might therefore score lower than a new one. Yai judges aging the larger risk than hopping between fresh accounts, which TASK-38's numbers suggest would be flagged at the newcomer rate. PAN-2012 has no account histories over time, so this is a hypothesis for the threat model and the report, not a finding. Written here rather than in TASK-32's file because David's open pull request edits that file.

Discussion points for the write-up (agreed with Yai 2026-12-12). The results page already carries them: the TASK-38 section and "How far a 5% target carries" under the review-cost section.

1. Newcomers versus veterans (known authors: one of the chat's authors also wrote chats on Sentinel's index side). Clipped skewness at the 5% target, test harmless chats. Over all chats the difference is small: 2.8% of new authors' chats flagged against 2.4% of known authors' (validation 3.1%), because most chats are too short to flag. Among chats Sentinel can flag (6+ messages, 2+ authors) it is large: 17.2% against 5.6% (validation 18.0%). Present it that way, not as newcomers flagged three times as often overall. It is a fairness property (who gets wrongly flagged depends on whether the index holds their history; TASK-15 has the suggestion) and the source of the evasion hypothesis in the note for TASK-32 (aging accounts), which PAN-2012 cannot test. Unclipped scores reverse the order (known authors flagged more); the reading that their chats hold more small positive line scores, which the clip zeroes, is untested.

2. Population, as a limit of the experiment design. Validation holds no author from the index side (decision-72), so a target met on validation is a target for newcomers. Validation's rate matches test's new authors, not test as a whole. A platform's review load therefore depends on its mix of new and returning users. Keep this separate from precision: a perfectly sized interval would still describe only the population validation was drawn from.

3. Precision, as a limit of the experiment design. Wilson intervals treat conversations as independent draws, but an author's conversations are flagged or cleared together, and validation was drawn as whole author groups. So the intervals are too narrow (design effect 1 + (m - 1)rho, not measured), validation's most of all, since it is smallest (1,516 harmless chats on the slice against 17,029 for test's new authors). Test is clustered too. The claim that validation matches new authors survives wider intervals. The 17.2% against 5.6% gap would almost surely survive too, but that is a judgement until a cluster bootstrap measures it; the interval method belongs to TASK-37.

Update 2026-12-12: the note for TASK-32 above is now also in TASK-32's own notes, and the discussion points are in TASK-34's, at Yai's direction. Both files are also edited by David's open pull requests; the later merge resolves the conflict.

Steps to reproduce (DoD #4). No randomness: the breakdown reads saved scores and the committed sweep, and rescores nothing.
- Inputs: PAN-2012 under data/pan2012 (the loader's own checks); TASK-11's per-message score cache, results/private/sentinel_pan2012_message_scores.jsonl.gz, SHA-256 14bcac001b4c4fc577ed29c363d5a8835813af5b7e56443b29e5c84e0801244a, made by scripts/run_sentinel_pan2012.py (TASK-11's steps); the committed sweep results/sentinel_pan2012_sweep.json, SHA-256 dc287c9b2e141be26a94c0142292ad53095dcf5b56743fb3431b764cb05110f9.
- Pins: environment B (envs/spike-b, locked), Python 3.12.13, Sentinel commit 66c69854e806bd9f5c866379b6c75f3fcb4d2e6c, encoder sentence-transformers/all-MiniLM-L6-v2 at revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 (only to check the cache's provenance; nothing is encoded). The script refuses to run unless the rebuilt index texts' SHA-256 match the sweep's settings, and fails unless every count reconciles with every sweep row.
- Run (about 3 minutes): HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked python scripts/break_down_sentinel_pan2012.py --data <path to data/pan2012>. It writes results/sentinel_pan2012_breakdown.json (committed, aggregates only, schema 1) and results/private/sentinel_pan2012_breakdown_rows.jsonl.gz (one row per conversation, git-ignored).
- Page: uv run --group notebooks marimo export html notebooks/overview.py -o site/index.html --no-include-code. The page's two breakdown charts come from grooming_eval.figures (recall_by_overlap, false_alarms_by_author); they are page figures, not in FIGURES.

Authorship: Claude Code (an AI agent) wrote the module, the script, the tests, the page section and these notes, at Yai's direction, in layers with a checkpoint after each. Yai set every design choice (decisions 135, 137 and 138). DoD #5, that the owner can explain the decisions without help, is Yai's to attest; the agent does not tick it.

Proposed brief edit (decision-55), from the alignment reviewer's second run; Yai approved the wording in chat on 2026-12-12, and the approval is to be given in GitHub on this task's pull request before the brief is published.
- Section: What we'll measure > The application > Early detection, first paragraph.
- Now: "How many messages into a predatory conversation does each approach first flag it, at a threshold fixed on held-out training chats for a target false-positive rate (5% preferred; 2.5%, 10% and 1% alongside), reporting the rate it reaches on test?"
- What contradicts it: decision-72 makes the held-out chats share no author with the conversations Sentinel's index is built from, and TASK-38 finds that a target met on them describes new authors: among chats long enough to flag, test chats by new authors are flagged at about validation's rate, and chats by authors the index already holds far less often. The brief reads as if the target carries to test as a whole.
- New wording, a sentence after the one above: "The held-out chats share no author with the conversations Sentinel's index is built from, so a target set on them describes people the index has never seen; we also report how it carries to test chats by people it already knows."
- Update line for the footer: "Updated December 12, 2026: from the breakdown of Sentinel's catches, early detection now says the held-out chats share no author with Sentinel's index, so a target set on them describes new users, and that we report how it carries to people the index already knows."

Corrections 2026-12-12, after the code and alignment reviews:
- Discussion point 3 above says the intervals are too narrow "validation's most of all, since it is smallest". That is wrong: the design effect 1 + (m - 1)rho does not depend on the number of chats. Validation's interval is wider because it has fewer chats, and clustering makes every interval somewhat too narrow, on validation and on test alike. The page says so.
- The authorship note above says "Yai set every design choice (decisions 135, 137 and 138)". Read it as: Yai set decisions 135, 137 and 138 at checkpoints, and confirmed decisions 139 to 142 (the holds rule, the gap method, the known-author definition and the analysed points) as implemented on 2026-12-12; the page's presentation (headline-only charts, the "How far a 5% target carries" subsection) followed Yai's review of the rendered page.
- Code review fixes: a typed reader (read_breakdown, BreakdownFile, HEADLINE) replaces the page's and figures' hand-written JSON lookups; facts no longer reads a variable left over from its loop; the script records the environment it ran in (rerun on 2026-12-12: only meta.environment changed, to envs/spike-b/.venv, and every count still reconciles with the sweep). The page's claims are now worded from the numbers (higher or matching only when the intervals support it).

DoD #5 ticked by the agent on 2026-12-12 at Yai's explicit instruction; Yai, the owner, attests that they can explain the decisions without help. Yai approved the brief edit on the pull request.

2026-12-12, after the merge of PR #55: the two TASK-38 charts are now report figures (sentinel-recall-by-overlap, sentinel-false-alarms-by-author) with sections in report/README.md, so the reproduce steps' remark that they are page-only figures, not in FIGURES, and the final summary's "two page-only charts" are out of date. The figure registry now has each entry name its source (decision-144). Carried in a follow-up pull request, since PR #55 merged before the change.

Brief edit published 2026-12-12 after PR #55 merged with Yai's approval on it (decision-55): the sentence in "What we'll measure > Early detection" and its footer update line, as proposed above.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Broke Sentinel's PAN-2012 results down by verbatim harmful-only overlap with its index, length band and authors, from TASK-11's cached scores and the committed sweep's thresholds (no rescoring). New module grooming_eval.sentinel_breakdown (facts, cross-tabs, recall without overlap, the gap by length mix, a typed reader), script scripts/break_down_sentinel_pan2012.py, committed aggregates results/sentinel_pan2012_breakdown.json (per-conversation rows in results/private/), two page-only charts in grooming_eval.figures, and a section plus a "How far a 5% target carries" subsection on notebooks/overview.py.

Findings at clipped skewness 5%: 27.2% of catches (297/1,093) have no harmful-only line, and within bands skewness can flag, recall is lower without one (10-49 messages 29.0% vs 51.3%; 50+ 68.6% vs 83.7%), so recall does not hold without overlap (decision-139). On 6+ messages, 2+ authors, the validation-to-test false-positive gap (18.0% to 10.8%) is barely explained by the length mix (1%, decision-140); test chats by new authors (17.2%) sit with validation, chats by authors the index already holds (5.6%) do not (decision-141). Association, not cause.

Verification: the run reconciles with every sweep row's confusion counts; ruff and pytest pass in environment A and B (B's only errors are d1 tests that need d1's weights, not fetched in this worktree); rendered page inspected at desktop and 375 px. Decisions 135 to 142. An agent (Claude) wrote the code at Yai's direction; DoD #5 is Yai's to attest. Follow-ups not started: misses by d1 strategy on TASK-35's subset; near-verbatim overlap (needs rescoring). Brief edit proposed in the notes, pending a team member's approval in the PR.
<!-- SECTION:FINAL_SUMMARY:END -->
