---
title: "Catching Grooming Early, and What It Costs Children's Privacy"
subtitle: "[working title]"
author: "David Baughman & Yaisiel Torres-Vazquez"
date: "Purdue University · CNIT 57400: Dr. Julia Rayz"
---

<!--
Draft of the final report (TASK-34). Lead: David. Each section names its owner. APA 7, as in the
milestones. Build the PDF or Word export as report/README.md ("The draft") shows.
Rules for this file are in report/README.md, "What may go here". It holds no chat text, quoted or
paraphrased, no single conversation's scores, and no figure from results/private/.
Delete each italic note once its section is written.
-->

# Abstract

*Owner: both (David drafts, Yai edits). About 150 words. Cover the question, the two detectors,
the data, the main findings and the recommendation. Write it last.*

# Application

*Assignment step 1. Owner: both (David drafts, Yai edits). Condense Milestone 1.*

*The brief's three questions are the spine: how early each detector catches grooming, who it
wrongly flags, and what it keeps.*

*Why now:*

- *Sentinel was open-sourced (August 2025).*
- *MDL 3166 and the state suits.*
- *Roblox age checks (January 2026).*

*Why game chat: de Santisteban and Gámez-Guadix (2018).*

# The Nature of the Data

*Assignment step 2. Owner: David. Condense Milestone 1. Cover:*

- *Stated versus inferred (Hovy & Yang, 2021).*
- *The ten strategies and their explicit and implicit forms (Ringenberg et al., 2022).*
- *McGhee et al.'s (2011) three stages as the frame for "how early".*
- *Platform hopping, and why a platform sees only the opening (Dr. Rayz, Milestone 1 feedback).*

# Model Behaviors

*Assignment step 3. Owner: Yai. Condense Milestone 2, updated. Cover:*

- *How Sentinel's index works.*
- *d1's fifteen yes/no questions, combined into one alert score.*
- *Where each detector excels and where it falls short.*

# Focus Areas: Bias and Subjectivity, and Privacy

*Assignment step 4. Owner: David, for this opening. Why these two (Milestone 3): neither detector
generates text, and the one leak we test is a privacy harm.*

## Datasets and Data Quality

*Owner: Yai.*

- *PAN-2012 is the evaluation set. CONDA supplies harmless game chat. Say why PANC was dropped:
  ChatCoder2 never arrived.*
- *Perverted Justice decoys never represented minors' conversational patterns (Dr. Rayz, Milestone
  3 feedback).*
- *Correct Milestone 3: the decoys were adult volunteers, not police officers. Verify this.*
- *Labels came from a single expert, against CONDA's κ = .785.*
- *Headline counts are on the results page.*

## Experiment

*Owner: Yai. The d1 question set and alert rule paragraphs are David's. Cover:*

- *The harness and prefix scoring.*
- *Latency-weighted F1 and detection-by-message curves.*
- *Validation holds new authors only, so a 5% target is a target for newcomers (TASK-38).*
- *Figure: `sentinel-how-early`.*

## How Early: Results

*Owner: Yai. Cover:*

- *Sentinel results, and d1 results when TASK-13 lands.*
- *Whether first flags land on suspicious messages (TASK-28).*
- *Figure: `sentinel-recall-by-overlap`.*

## What a Review Threshold Costs

*Owner: David. Yai supplies the review counts. Cover:*

- *First reviews per 1,000 conversations, against the budget of 25 (range 10 to 50), and the cases
  missed at each operating point we ran.*
- *Second reviews before a report to NCMEC (decision-92).*
- *Figure: `sentinel-review-cost`.*

## Bias and Subjectivity: Who Is Wrongly Flagged

*Rates (TASK-15): Yai. Figure: `sentinel-false-alarms-by-author`.*

*What the rates mean for the people flagged (TASK-23): David. Cover:*

- *New versus known authors.*
- *The consensual-adult hard case.*
- *The hard middle cases (Dr. Rayz, Milestone 1 feedback).*
- *Ground-truth subjectivity (Bihani, 2025; Song et al., 2025).*

## Privacy: What Each Design Keeps

*Owner: David (TASK-24). Yai's TASK-29 finding feeds this section.*

- *Lead with the central risk: in production, Sentinel's index is a store of children's abuse
  conversations, and a saved index keeps their raw text.*
- *Cover consent for scanning versus consent for reuse.*
- *Embedding inversion is an open question if TASK-16 did not run.*
- *Recommendation: version A or B, chosen once results are in.*

## The Dataset Gap and the Dataset We Would Build

*Owner: David (TASK-33). We measure on sexual grooming, where labelled data exists, and argue for
extending to extremist recruitment, where it does not. Cover:*

- *The design: sources, consent, IRB, labels and retention.*
- *Cases with abuse material or enticement are reported and excluded (decision-99).*
- *Adapting detectors to new harms.*
- *Open questions:*
  - *the US–EU reporting route;*
  - *whether an extremism signal should alert only together with a grooming signal;*
  - *the partial comparison set.*

# Trustworthy Computing

*Assignment step 5. Owner: David (TASK-32). Cover:*

- *The five properties, across both detectors and the review process (NIST AI RMF).*
- *Sources of bias, and privacy tensions.*
- *Robustness and fairness from TASK-38:*
  - *a false alarm depends on whether the index holds the author's history;*
  - *"account aging" is a hypothesis, not a finding.*

## Innocent Until Proven Guilty: The Role of AI

*Owner: David. This answers Dr. Rayz's Milestone 1 question. AI ranks conversations for people,
and people decide. Cover:*

- *Human review of every flag.*
- *A second independent review before any report.*
- *A report cannot be withdrawn.*
- *A cleared person is told only if they ask.*
- *Platform actions are undone.*
- *Overturned cases are kept out of training.*

# Policy Recommendations

*Owner: David (TASK-30, TASK-31).*

- *Open with where the two halves meet: what a review threshold costs, and what that means for
  children, for the people wrongly flagged, and under the law.*
- *Cover:*
  - *NCMEC reporting.*
  - *COPPA.*
  - *State law.*
  - *90-day deletion.*
  - *Age assurance.*
  - *The litigation.*
  - *When a flag matters most (threat model).*

# Limitations and Future Work

*Owner: both. Cover:*

- *2012 data and adult decoys. No real children's writing.*
- *Segments, not whole chats. Single-author chats.*
- *Hand-set weights. One platform's view.*
- *Say what happened to TASK-16 (inversion), TASK-17 (calibration) and TASK-18 (cascade).*

# References

*Owner: David. APA 7, generated from docs/references/references.bib: cite with `@key`, never type a reference
here.*

- *Start from the project brief's annotated list, then add the sources only the milestones cite.*
- *The two An et al. (2025) papers become 2025a and 2025b on their own.*

::: {#refs}
:::
