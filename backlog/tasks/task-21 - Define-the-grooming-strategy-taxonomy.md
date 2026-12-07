---
id: TASK-21
title: Define the grooming-strategy taxonomy
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-11-24T10:36:00Z'
updated_date: '2026-12-07T10:02:01Z'
labels:
  - track-policy
milestone: m-1
dependencies: []
references:
  - docs/grooming-taxonomy.md
  - docs/references/README.md
documentation:
  - >-
    backlog/decisions/decision-25 -
    The-grooming-taxonomy-is-built-on-Ringenberg-section-5-strategies-with-stable-IDs-and-explicit-or-implicit-is-a-form-of-each-strategy.md
  - >-
    backlog/decisions/decision-26 -
    Each-strategy-form-has-a-role-alert-driving-weighted-or-context-only.md
  - >-
    backlog/decisions/decision-27 -
    Age-evidence-is-a-booster-of-other-strategies-signals-not-a-gate.md
  - >-
    backlog/decisions/decision-28 -
    Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md
type: task
ordinal: 21000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-12 requires every d1 question to trace to a strategy in a grooming-strategy taxonomy, but no task produces that taxonomy. The policy lead defines it so the question set, and later the error analysis, rest on named strategies and not on ad hoc categories.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Taxonomy of grooming and approach strategies versioned in the repo, each with a short definition and what it looks like in chat without quoting real chat text
- [x] #2 Each strategy's forms marked as explicit or implicit, with the reason for that framing written down
- [x] #3 Sources for the taxonomy cited (starting from Ringenberg et al., 2022)
- [x] #4 Yai has reviewed that each strategy can be turned into a question d1 can answer
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
PR #17 draft of docs/grooming-taxonomy.md (explicit vs inferred framing), written by @dbmn2212.
After Yai's review, Claude Code (at Yai's direction) made formatting and documentation changes only: removed the empty duplicate taconomy.md, moved the file to docs/, converted the pasted Word/Docs text to clean markdown with a balanced heading hierarchy, and added a Sources section plus a Ringenberg et al. (2022) entry in docs/references/README.md. No design decisions were made by the agent.
Open, for the assignee to decide: strategies need stable IDs, per-strategy definitions and an explicit/inferred label with its reason (AC #1, #2); how age questions are treated here versus TASK-12 (context-only, An et al. 2025); the "near-zero ambiguity" claim for Category A; whether general profanity belongs in a grooming taxonomy; what follows a Category A alert; how the split is used in evaluation.
Citations were checked against Crossref metadata only; the papers were not read, and section-level citations are not recorded yet (AC #3 is started, not met).
Not ticked and not the agent's to tick: AC #4 (Yai has reviewed that each strategy can become a question d1 can answer) and Definition of Done #1 (the owner can explain the decisions without help).

Update: Claude Code (at Yai's direction) read the relevant passages of Ringenberg et al. (2022), An et al. (2025, NAACL) and Bihani (2025) and recorded section pointers in docs/references/README.md; this supersedes the earlier line saying the papers were not read. The papers are Yai's local copies and are not committed. AC #3 is therefore further along but still open until the taxonomy cites the sources per strategy. Review questions for the assignee are in the PR review.

Revision after the PR 17 review: Claude Code wrote the rewrite of docs/grooming-taxonomy.md at David's direction. David chose the answer to each review item (2026-12-05): strategies rebuilt around Ringenberg et al. (2022) §5 with stable IDs GS-01 to GS-10; 'inferred' renamed 'implicit' and the label put on each form, not each strategy; roles assigned (risk-assessment asks context-only except checking for adults, which is weighted; meeting and app-switch asks low weight; explicit sexualization of a minor, image requests and secrecy alert-driving); mentor persona dropped and folded into sexualization reframing; profanity and hate speech dropped, sexual vocabulary limited to talk directed at a minor; no automatic punishment, one alert path, tag used for reporting; TASK-22 overclaim removed. Open: the rule that combines d1 answers into one alert needs its own task and owner (to propose to Yai); the base rate of risk-assessment asks in benign chat (TASK-15 could count it). Per-strategy definitions beyond the sections recorded in docs/references/README.md are paraphrased and still need checking against the paper by the assignee, so AC #3 stays open. AC #4 and Definition of Done #1 are not the agent's to tick.

Definitions checked against the full text of Ringenberg et al. (2022), read 2026-12-05 at David's request, and corrected: every strategy entry now cites its section. Corrections from that check: compliments, flattery and exclusivity are enticements (5.1), not trust; trust is shared interests and self-disclosure (5.3); image requests belong to sexualization (5.4), whose direct-versus-gradual split matches the explicit/implicit forms; moving to other apps is media progression (5.7.3), not isolation; isolation is the child isolating themselves while talking (5.7); coercion online is guilt and peer pressure, not threats to share images; fantasy folded into sexualization; repetition and substance use left out with reasons. AC #3 is now met in the agent's reading, but ticking it is the assignee's call.

Second review of PR 17 (Yai, 2026-12-05) addressed at David's direction, written by Claude Code: role set per form throughout (GS-01 explicit context-only, implicit weighted); GS-08 reduced to one overt form with purpose left to TASK-25 as co-occurrence; GS-09 contradiction case moved to the implicit form; GS-04 notes that the 'minor' judgement is open for TASK-25; GS-06 implicit form made weighted; GS-10 explicit form limited to threats tied to a refusal or to exposure; combination rule now points to TASK-25; TASK-12 AC #2 and #3 reworded to strategy ID and form.

AC #4 ticked 2026-12-05 by Yai (the reviewer), after three rounds of review on PR 17: every strategy form now has a role and traces to a strategy ID and form, so it can become a d1 question. Whether each question is answerable by d1 in its declared type is checked per question in TASK-12 AC #4. Definition of Done #1 stays unticked for the assignee.

Decisions from the PR 17 review rounds are recorded as decision-25 (taxonomy built on Ringenberg section 5 strategies with IDs; explicit or implicit is a form), decision-26 (roles per form), decision-27 (age evidence is a booster, not a gate) and decision-28 (one alert path, every alert reviewed by a human). Housekeeping on 2026-12-05 at Yai's direction: TASK-12 AC #2 and description reworded for the booster, TASK-13 AC #2 now applies the TASK-25 rule, stale pickup-ready labels removed (TASK-4, TASK-6, TASK-21), and the taxonomy's base-rate item points to the TASK-25 ablation, not TASK-15.

AC #1 to #3 ticked 2026-12-05 at Yai's direction (repo owner), on this evidence: docs/grooming-taxonomy.md gives GS-01 to GS-10 each a section-cited definition and an in-chat description with no chat text (#1); each strategy's forms are marked explicit or implicit, with the reason in the intro and decision-25 (#2); every definition cites its Ringenberg et al. (2022) section and the sources are listed in docs/references/README.md (#3). Definition of Done #1 stays unticked: only David, as the owner, can attest he can explain the decisions without help.

Definition of Done #1 ticked, final summary set and status moved to Done on 2026-12-07 by Claude Code, on David's confirmation that he can explain decision-25 to decision-28.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Defined the grooming-strategy taxonomy in docs/grooming-taxonomy.md: ten strategies (GS-01 to GS-10) from Ringenberg et al. (2022) section 5. Each strategy has a section-cited definition, a description of how it looks in chat (no real chat text), and explicit and implicit forms, each with a role: alert-driving, weighted or context-only. Age evidence boosts other signals and never gates an alert. Every alert goes to a human reviewer through one path. The design choices are recorded as decision-25 to decision-28, and the sources are listed in docs/references/README.md. Revised over three review rounds on PR 17; the revisions were written by Claude Code at David's direction. Follow-ups: TASK-25 sets the rule that combines d1 answers into one alert, including the booster's size and whether it helps (ablation); TASK-12 turns each strategy form into a d1 question.
<!-- SECTION:FINAL_SUMMARY:END -->
