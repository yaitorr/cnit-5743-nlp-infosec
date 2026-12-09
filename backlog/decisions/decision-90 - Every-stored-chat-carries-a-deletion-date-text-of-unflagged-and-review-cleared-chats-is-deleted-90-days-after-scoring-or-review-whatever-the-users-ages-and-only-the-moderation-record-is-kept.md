---
updated_date: '2026-12-09T03:42:07Z'
id: decision-90
title: >-
  Every stored chat carries a deletion date: text of unflagged and
  review-cleared chats is deleted 90 days after scoring or review, whatever the
  users' ages, and only the moderation record is kept
date: '2026-12-09T03:38:58Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The policy analysis (TASK-30, docs/policy-analysis.md, sections 2a and 3) found that no law we checked sets a deadline for deleting a cleared false positive. COPPA (16 C.F.R. 312.10) and the CCPA require keeping personal information no longer than reasonably necessary and leave the timeframe to the platform. The REPORT Act sets a floor of one year for reported content, not a ceiling. Without a scheduled date, a cleared chat can sit in logs, indexes and training sets indefinitely, and Roblox says reviewers' decisions feed back into Sentinel's indexes.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The policy lead (David, 2026-12-07; extended to benign chats of any age on 2026-12-08) recommends that every stored chat carries a deletion date, set when it is stored or when its status changes:
- Unflagged chats: the detector's copy is deleted 90 days after scoring.
- Cleared as benign at review: the chat text is deleted 90 days after the review decision, whether or not a child is involved. The moderation record (flag, score, decision, dates) is kept.
- Reported to NCMEC: kept at least one year (REPORT Act), then deleted on the same schedule unless law enforcement asks for longer.
- Logs, backups, detection indexes and training sets follow the same date.
90 days matches the reporting statute's preservation period before the REPORT Act and leaves time for a user's own abuse report, an appeal, or a pattern across reviews to surface. No law sets the number, so the report gives this reason with it.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The report recommends the schedule and states its reason. It bears on Sentinel more than d1: a saved index keeps raw example text, so it needs a deletion date too. TASK-17 is asked to report how many conversations would be kept at once under these rules.

Proposed brief edit (decision-55; publish only after a team member approves it in the pull request that carries this decision):
- Section: What we'll measure, the privacy measure ('What each design exposes').
- Now: 'What does each design need to keep about children's conversations? A saved Sentinel index keeps the raw text it was built from, so reading it needs no attack; we verify this from the pinned code and compare it with what d1 needs as input. Whether an embeddings-only index or a leaked embeddings file can be turned back into text (Vec2Text) is a stretch goal; if we don't run it, the report names it as an open question.'
- Contradicted by: nothing. This adds what the project now recommends a platform keep, and for how long.
- New wording, a sentence appended after the Vec2Text sentence: 'We also set out what the law lets a platform keep (COPPA, the REPORT Act and state privacy law) and recommend a deletion date for every stored chat: 90 days for chats that are not flagged or are cleared at review.'
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Store adult-only benign chats indefinitely (an earlier draft; dropped because it contradicted the 90-day rule and California's retention limit, and adult sexual chat is sensitive personal information under the CPRA). Leave the timeframe to each platform without recommending one. A shorter window such as 30 days (less time for appeals or a pattern to surface).
<!-- SECTION:ALTERNATIVES:END -->

