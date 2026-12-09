---
id: decision-86
title: >-
  The extremism dataset design takes confirmed cases from platform safety
  records and harmless examples from consented donation, with taxonomy-based
  labels and IRB oversight
date: '2026-12-08T21:55:25Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The brief asks us to design, at the level of collection protocol and oversight, the dataset that would let detectors be tested on extremist recruitment in kids' game chat, since none exists. We generate no conversations. Options for confirmed cases: platform trust-and-safety records, law-enforcement case files, consented data donation, public incident records.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee of TASK-33 (David, 2026-12-08): confirmed cases come from platform trust-and-safety records shared under a data agreement with IRB approval; harmless hard negatives (including religious, political and ironic speech) come from consented data donation by teens with parental permission. Labels reuse the grooming taxonomy's strategy codes and add extremism-only codes, so the two harms compare directly. Oversight: an IRB plus an outside board, two independent annotators with wellbeing support, and access only inside a secure enclave.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The design is comparable with our grooming results. It depends on a platform agreeing to share records, which is the hardest step. Cases that contain minors' sexual content are reportable and cannot be kept as data, so the protocol needs a rule for them. The dataset needs its own retention rule, separate from the policy analysis's rules for platforms.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Law-enforcement case files (few cases, slow access). Consented donation for positives too (very few positives). Public incident records (no chat text). A separate extremism label scheme (no direct comparison).
<!-- SECTION:ALTERNATIVES:END -->

