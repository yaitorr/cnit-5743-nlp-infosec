---
nocite: |
  @usc2256, @usc2258a, @calciv1798100, @coppa2025rule, @reportact2024, @lawshe2025verizon, @roblox2025mdl, @dsa2022
author: "David Baughman & Yaisiel Torres-Vazquez"
date: |
  Department of Computer and Information Technology, Purdue University

  CNIT 57400: Information Security and Privacy in Large Language Models

  Instructor: Dr. Julia Rayz

  December 18, 2026
---

# Catching Grooming Early, and What It Costs Children's Privacy

<!--
Draft of the final report (TASK-34). Lead: David. Each section names its owner. APA 7, as in the
milestones. Build the PDF or Word export as report/README.md ("The draft") shows.
Rules for this file are in report/README.md, "What may go here". It holds no chat text, quoted or
paraphrased, no single conversation's scores, and no figure from results/private/.
Delete each italic note once its section is written.
-->


## Abstract

*Owner: both (David drafts, Yai edits). About 150 words. Cover the question, the two detectors,
the data, the main findings and the recommendation. Write it last.*

## Application

We study AI-assisted detection of child grooming in online game chat. The system flags conversations
that may be grooming so that a person can review them. It never accuses anyone on its own. Text is
central to the application: grooming happens in conversation, and detecting it means reading how a
conversation develops over time. The work is built around three questions:

- **How early** does each detector catch grooming?
- **Who** does it wrongly flag?
- **What** does it have to keep about children's conversations to work?

**Why now.** Three developments make these questions urgent:

- *Sentinel is public.* Roblox open-sourced Sentinel, its system for flagging conversations for human
  review, in August 2025 [@koneru2025sentinel].
- *Litigation.* About 200 suits against Roblox are centralised in a federal multidistrict litigation,
  and several states have sued separately.
- *Age checks.* Since January 2026, Roblox has required an age check to use chat [@techcrunch2026age].

So detection is in demand, a real system can be studied, and the rules about who may talk to children
are changing.

**What we compare.** We compare two approaches:

- *Sentinel* matches new messages against stored examples of past conversations.
- *d1-omni-600M* is a small decision model that answers fixed yes/no questions about a conversation,
  without generating text [@liquidai2026d1].

We ask how early each catches grooming, who each wrongly flags, and whether what each must collect and
keep is proportionate to the protection it gives.

We have a personal stake, as parents of young children. That makes us want detection to work, and also
makes us wary of what it costs other children's privacy. This report tries to keep both in view.

<!-- Sources: Milestone 1 ("Choosing the Application"), condensed; why-now facts from docs/policy-analysis.md
section 1 ([TASK-30]). The outline's "why game chat" source (de Santisteban & Gamez-Guadix, 2018) is left out
until its reference is checked against the brief's list. -->

## The Nature of the Data

**Intent is inferred, not stated.** In grooming, harmful intent is rarely said outright. Hovy and Yang
[-@hovy2021importance] distinguish what is said from what is meant. Early in a grooming conversation, the two
are far apart: a single question about age or where someone lives means little alone, and intent has to be
inferred across many messages. As the conversation goes on, requests become explicit, for example to
keep a secret or to meet.

**Strategies, explicit and implicit.** We code grooming with the ten strategies of Ringenberg et al.'s
[-@ringenberg2022scoping] scoping review:

- risk assessment (gathering information about the child and their surroundings);
- trust;
- enticements;
- sexualization;
- media progression (moving to another app, voice or camera);
- secrecy;
- isolation;
- meeting;
- deception;
- coercion.

Each strategy can appear in an explicit form, a direct request, or an implicit one that only builds up
over messages. The explicit forms are easier to detect but come late. The implicit forms come early but
are harder to tell from ordinary friendly chat. These are the hard middle cases Dr. Rayz pointed to
after Milestone 1.

**Stages, and how early is early.** @mcghee2011learning describe three stages:

1. exchange of personal information;
2. grooming proper;
3. approach.

A warning during the first two stages is worth more than one at the third. We count a catch as early if
it comes within the first 15 messages.

**Why early matters, and why it is hard.** Offenders move children to other platforms quickly, and a
platform's detector sees nothing after the move. Dr. Rayz noted this after Milestone 1, and it is what
makes tracing an offender hard. A platform therefore often sees only the opening of a grooming
conversation, which is where intent is least stated.

Early detection is more valuable, but it needs the very signals that are hardest to read. It also needs
more context, which means keeping or re-reading more of a conversation. That raises the privacy cost
this report sets out under "Privacy: What Each Design Keeps". Because this processing goes beyond
delivering messages, users, and for children their parents, should be told about it.

<!-- Sources: Milestone 1 ("Analyzing the Nature of the Data"), condensed, without its example messages
(TASK-34 AC #4); taxonomy docs/grooming-taxonomy.md ([TASK-21]); stages docs/threat-model.md ([TASK-31]);
early = message 15 [decision-53]; instructor's Milestone 1 feedback. -->

## Model Behaviors

*Assignment step 3. Owner: Yai. Drafted by Claude at Yai's direction; markers: 🔴 a result still to come, 🟡 something to check, 🔵 a call to make.*

We compare two detectors that share a goal but take very different approaches. Roblox's Sentinel works by similarity. It embeds each new message and compares it with two indexes: one of messages from known grooming conversations and one of ordinary chat. It turns the comparison into a per-message log ratio, which it clips so that weak evidence counts as zero, and then scores the conversation by how skewed those message scores are [@koneru2025sentinel]. Skewness needs at least 10 messages, so Sentinel cannot flag anything earlier. We built Sentinel's index from PAN-2012's training split, keeping out a validation set and any training conversation of 6 or more messages that repeats, contains or sits inside a test conversation.

d1-omni-600M is a 600-million-parameter decision model. It answers fixed yes/no questions with calibrated probabilities instead of generating text [@liquidai2026d1]. d1 reads the whole conversation so far at every message.

**The question set.** d1 answers fifteen yes/no questions, which we wrote from the grooming taxonomy:

- *Coverage.* There is one question per strategy, and two where the explicit and implicit forms of a
  strategy play different roles in the alert: risk assessment, sexualization, secrecy and coercion.
  A further question asks whether there is evidence that a participant is a minor.
- *Wording.* Each question asks about "a speaker", not about the offender or the child, so it works
  whichever side acts.
- *Criteria.* Each question comes with criteria for answering yes and for answering no. The no
  criteria exclude common innocent cases such as game trash talk.
- *Frozen before testing.* The set was fixed before any test result (version 4).

**The alert rule.** The rule combines the answers into one score per point in the conversation. Each
answer is d1's probability of "yes", weighted by the role its strategy form plays:

| Signals | Weight |
|---|---|
| Explicit sexualization and secrecy, the strongest signals (at the 5% target with a minor evident, secrecy alerts alone and sexualization does not; see below) | 1.0 |
| Explicit coercion, raised once so it can alert alone (see below) | 1.19 |
| Trust, enticements, isolation, and the implicit forms of risk assessment, sexualization, secrecy and coercion | 0.3 |
| Media progression and meeting, which are common in harmless chat between players | 0.1 |
| Direct questions about age or location; deception | 0 |

Deception carries no weight because a small model is unlikely to judge it reliably, but its answer is
shown to the reviewer. Without evidence that a participant is a minor, every term counts at 60% of its
weight. A conversation is flagged when the score crosses a threshold set on validation data, at the
same false-alarm targets as Sentinel.

We set the weights by hand from the taxonomy before seeing any result. PAN-2012's victims are adult
decoys, so weights fitted to it would learn how decoys behave, not how children do. Before any test
result, one check on the harmless validation conversations asked whether each explicit form can raise
an alert alone, and it allowed one revision. Coercion's weight went from 1.0 to 1.19, the smallest
weight at which it alerts alone at the 5% target when a minor is evident, by more than d1's answer
noise. Sexualization stays at 1.0: d1 gives it a probability of 0.9 or more on about 8% of harmless validation
conversations, so letting it alert alone would mostly add false alerts. Without evidence of a minor,
no explicit form alerts alone, as the age discount intends. Three ablations test the hand-set
choices: giving direct age and location questions some weight, dropping the age discount, and raising
media progression to 0.3 for age-banded platforms. On PAN-2012's test conversations the rule catches
fewer grooming conversations than flagging at random would, and none of the three ablations changes
that (see "How Early: Results").

<!-- Sources: question set [TASK-12] (decisions [decision-60], [decision-61], [decision-62], [decision-63],
[decision-107] version 4); alert rule docs/alert-rule.md ([TASK-25]; [decision-26], [decision-27], [decision-65],
[decision-66], [decision-68], [decision-69], [decision-83]); the alert-alone check and its one revision
[decision-119], [decision-154]; test results: [TASK-13] (results/d1_pan2012_sweep.json). -->

In Milestone 2 we predicted where each approach would do well and where it would fall short. The experiment tests three of those predictions:

1. **Resemblance is not intent.** Sentinel measures how much a conversation looks like past cases, not what the speaker is trying to do. So it should catch grooming that reuses familiar language and miss tactics that look like nothing in its index.
2. **Surface cues produce false positives.** Earlier detectors flagged every grooming conversation but reached precision of only 0.035 to 0.176 [@an2025revisiting; @bihani2025reasoning]. Our question is which harmless conversations each detector flags, and whether game chat makes this worse.
3. **Waiting for sustained patterns trades earliness for fewer false alarms.** Sentinel's 10-message minimum should delay its catches. d1 has no such minimum, but its answers can drift across a long conversation.

## Focus Areas: Bias and Subjectivity, and Privacy

Milestone 3 chose two focus areas, and the experiment kept them. Neither detector generates text, so the
usual concerns about language models (fabrication, harmful output) do not apply. What both detectors do is
read children's conversations and point a person at some of them. The two harms that follow are the ones we
study: the wrong people being pointed at (bias and subjectivity), and what has to be kept so the pointing
works (privacy). A review threshold joins them, because it decides how many conversations people read, and
so how many are read for nothing. After the results, we set out what a threshold costs, take the two focus
areas in turn, and ask what data would be needed to test the same detectors on a harm where no labelled
data exists.

<!-- Sources: the focus areas follow Milestone 3 and the brief's three questions. -->

### Datasets and Data Quality

*Owner: Yai.* **🟡 Add David's outline point: PAN-2012's labels came from a single expert, against CONDA's κ = .785.** *Sources: [decision-47] (PANC), [decision-72] (author split), [decision-73] and [decision-81] (leakage), [decision-6] (encoding check), [decision-168] (CONDA).*

#### Datasets Used

All detection results use the PAN-2012 Sexual Predator Identification corpus [@inches2012overview]. Its training split holds 66,927 conversations, 2,016 of them grooming (3.0%). Its test split holds 155,128 conversations, 3,737 of them grooming (2.4%). The bias analysis adds CONDA, about 45,000 utterances of Dota 2 game chat [@weld2021conda], which we read as 1,921 matches, one conversation each. CONDA contains no grooming, so it is used only to measure false alarms on gamer language, and only Sentinel was run on it.

PAN-2012's grooming conversations come from Perverted-Justice, whose volunteers posed as children online, so every "victim" is an adult decoy. Sting conversations are a poor stand-in for real victims': @ringenberg2021implications compared the two and found significant differences. **🟡 Only the abstract of @ringenberg2021implications has been read; read the paper before saying more.**

In Milestone 3 we planned to measure early detection on PANC, the benchmark of @vogt2021early. PANC pairs ChatCoder2's full-length grooming chats with PAN-2012's harmless ones. ChatCoder2 is released only on request, and we never received access, so PANC could not be built. We therefore ran every detection experiment on PAN-2012 alone. That changes three things. First, PAN-2012's organizers cut chats wherever a gap passed 25 minutes, so "how early" is measured within these segments, not within whole grooming relationships, and our latency scores are not comparable with Vogt et al.'s. Second, we report a second slice, conversations with at least 6 messages and at least two authors, which is closer to the filtered datasets in the literature. Third, ChatCoder2's grooming-phase labels are unavailable, so the check on whether first flags land on suspicious content uses PAN-2012's own labels of suspicious lines instead.

#### Data Quality

Before running anything, we profiled PAN-2012 using counts only (Table 1). Five findings shape how the results should be read.

**Table 1**

*Grooming and Harmless Conversations in PAN-2012's Test Split*

| | Grooming | Harmless |
|---|---|---|
| Conversations | 3,737 | 151,391 |
| Non-empty messages, mean | 33.5 | 12.7 |
| Non-empty messages, median | 5 | 4 |
| Share with 6 or more messages | 48.4% | 25.5% |
| Share with exactly two authors | 50.5% | 68.7% |
| Messages with encoding damage | 0 of 125,259 (0%) | 7,595 of 1,927,069 (0.39%) |
| Conversations with a labeled suspicious line | 834 (22.3%) | not labeled |

*Note.* Counts from [`results/pan2012_structure.json`](../results/pan2012_structure.json). Encoding damage was detected with ftfy in a check run on every message.

- **Short segments.** Half of the grooming conversations are 5 messages or shorter, so a detector that needs 10 messages can never flag most of them.
- **Length and author count are shortcuts.** Grooming conversations are longer and less often two-person than harmless ones, so a detector could tell the classes apart by shape rather than content.
- **Encoding damage appears only in harmless chats.** We record it as a possible source shortcut rather than repairing it.
- **Repeated stock lines.** Up to 42,880 distinct texts on Sentinel's index side also appear word for word in the test split. That is an upper bound: it is counted before decoy lines, which the index leaves out, are dropped. Lines recur across PAN-2012, so a similarity detector can catch a conversation by recalling a line rather than recognizing a tactic. We measure how much of Sentinel's recall rests on this below (*What Sentinel's Catches Rest On*).
- **Labels.** A single expert labeled the suspicious lines, and only 834 of the 3,737 test grooming conversations have one. The decoys were adult volunteers, not police officers [@inches2012overview]. Two of the 254 test predators also appear in training.

To keep test results honest, we set every threshold on held-out training conversations. 20% of training's author groups (8,995 harmless and 535 grooming conversations) form a validation set, so no author appears on both sides. Index conversations of 6 or more messages that duplicate, contain or sit inside a test conversation are dropped: 64 harmless and 1 grooming. Shorter ones that exactly repeat a test conversation are counted but kept (2,858), since a short exchange such as a greeting recurs by chance. Test is used only for this drop, never to tune ([carve-out and leakage counts](../results/sentinel_pan2012_sweep.json); [subset counts](../results/pan2012_eval_subset_counts.json)). Figure 1 shows where each conversation goes.

**Figure 1**

*Where Each PAN-2012 Conversation Goes: Build, Tune, Measure*

*Insert [`data-flow`](diagrams/data-flow.svg) here, at full page width.* The subset's sizes in Figure 1 are the planned ones. **🔴 Update them to what [TASK-13]'s run realized: 3,220 of 3,737 test grooming conversations, 6,289 harmless test and 6,289 harmless validation conversations, 4 left out as unreadable and none as failed (`results/sentinel_pan2012_check_sample.json`).**

### Experiment

*Owner: Yai. The d1 question set and alert rule paragraphs are David's.* *Sources: [decision-53] (early), [TASK-38] (validation holds newcomers), [TASK-35] (d1's cost), [decision-77] and [decision-78] (subset), [TASK-39] (subset check).*

For each conversation we feed a detector one message at a time and record the first message at which its score crosses a threshold. Each threshold is fixed on the validation set's harmless conversations for a target false-positive rate (5% preferred, 1% alongside). It is chosen before test results are seen and then applied unchanged to test. Because no validation author has a conversation on the index side, a target met on validation is a target for newcomers. We call a catch "early" if it comes within 15 messages, and we report latency-weighted F1 [@vogt2021early], which discounts a catch the later it comes, with half credit at message 15 (and at message 90, Vogt et al.'s anchor, for comparison). Rates carry 95% Wilson intervals. These treat conversations as independent, so they are too narrow where one author's conversations are flagged or cleared together; the comparison with d1 measures how much (see "Sentinel Against d1").

d1 costs far more to run than Sentinel: about 1,700 machine-hours for the full test split. We therefore compare the two detectors on a fixed random subset: a random share of the test grooming conversations and of the harmless test and validation conversations. d1's run stopped at a clock time fixed before any score was seen, after 3,220 of the 3,737 grooming conversations (86%) and 6,289 of each harmless group, of which 3 test and 1 validation conversation were too long for d1 to read; what it read is still a random sample. Each conversation is read up to its 50th message, with both thresholds set on the same harmless validation conversations. Sentinel is also reported on the whole test split, and a three-step check shows how representative the subset is.

**Figure 2**

*Reading a Conversation Message by Message*

*Insert [`protocol`](diagrams/protocol.svg) here, at full page width.* The top panel is the credit latency-weighted F1 gives one catch at each message, half at message 15; the metric's speed factor is the median of this credit over all catches. The lanes show which messages each detector scores: Sentinel's skewness from message 10, and d1 up to message 50 on the shared subset.

### How Early: Results

*Owner: Yai. Sources: [decision-140] (reweighting), [decision-141] (known authors), [decision-135] and [decision-139] (verbatim overlap), [TASK-28] and [decision-174] (where first flags land).*

#### Sentinel on the Full Test Split

At the 5% target, Sentinel catches 29.2% of grooming conversations (1,093 of 3,737; 95% CI 27.8–30.7%) and flags 2.7% of harmless ones (4,101 of 151,391). Only 10.5% of grooming conversations are caught by message 15, and half of the catches come by message 22. Latency-weighted F1 is 0.079 with half credit at message 15 (0.213 at message 90). At the 1% target, recall drops to 11.4% (427 conversations) with 0.8% false alarms, but nearly all of these catches are early: 378 of the 427 come by message 15, and half by message 10. A stricter threshold keeps mostly the conversations whose opening already looks like known grooming. Figure 3 shows how the catches build up message by message.

**Figure 3**

*How Early Sentinel Catches Grooming on the Whole Test Split*

*Insert [`sentinel-how-early`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-how-early.svg) here.* The share of grooming conversations (top) and of harmless ones (bottom, on its own smaller scale) Sentinel has flagged by each message, at the 5% target (solid) and the 1% target (dashed), with the variant that has no 10-message minimum at 5% (dotted). Grey lines mark message 10, before which Sentinel cannot score, and message 15, by which a catch counts as early. **🟡 Claude's draft (2026-12-16): this figure matches the paragraph above, which is the whole test split; both detectors on the subset are Figure 7, in "d1 on the Subset".**

Two checks rule out easy explanations. First, the 10-message minimum is not what holds recall down. A variant with no minimum (the mean of each conversation's three highest message scores) catches about the same share at 5% (30.9%) and is not much earlier (12.1% by message 15). Second, the low recall is largely a matter of length. On conversations with at least 6 messages and two authors, the same threshold catches 63.0% of grooming (1,088 of 1,727), but it also flags 10.8% of harmless conversations.

Most of what Sentinel misses has a single author. Half the grooming test conversations (1,853 of 3,737, counting 13 with no messages) have one, and Sentinel catches 5 of them (0.3%), against 1,088 of the 1,884 with several authors (57.7%), so one-author conversations make up about 70% of its misses (1,848 of 2,644). Length explains nearly all of this: 1,829 of the one-author conversations end before message 10, the first Sentinel can score. Of the 24 that run 10 to 49 messages it catches 5 (21%, against 39% of several-author conversations that long), too few to say whether a single author lowers recall beyond length. For a platform, the lesson is about length: grooming that ends within a few messages gives Sentinel too little to go on.

<!-- Source: results/sentinel_pan2012_breakdown.json (test, clipped-skewness@0.05, full; authors one/several, and author_count by band). -->

Thresholds did not carry over evenly from validation to test. Most harmless validation conversations (about 97%) score exactly zero, so the 5% and 10% targets end up sharing one threshold just above zero, which flags only 3.1% on validation. On the longer slice, the same threshold flags 18.0% of harmless validation conversations but 10.8% of harmless test ones. Length does not explain this gap: reweighting test to validation's mix of lengths closes only 1% of it. Authorship does. No validation author has a conversation on the index side, by construction. Long harmless test conversations whose authors also have none are flagged at 17.2%, close to validation's rate; those by an author who does are flagged at 5.6% (Figure 4). This is an association, not controlled for length, and "known" reflects how PAN-2012 was split, not how long anyone used a platform. We report these gaps rather than re-tuning on test.

**Figure 4**

*Long Harmless Conversations Sentinel Flags: Validation, and Test by Whether an Author Appears on Its Index Side*

*Insert [`sentinel-false-alarms-by-author`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author.svg) here.* Conversations with at least 6 messages and two authors, at the 5% target. Bars are 95% Wilson intervals.

#### d1 on the Subset

With our question set and alert rule, d1 does not separate grooming from harmless conversations on PAN-2012. At the 5% target it catches 1.6% of grooming conversations (51 of 3,220; 95% interval 0.9% to 2.7%, from a bootstrap that resamples authors) while flagging 4.0% of harmless ones (250 of 6,286), fewer than flagging at random at the same false-alarm rate would catch (Figure 5); 1.3% are caught by message 15. At the 1% target it catches 0.2% (6) and flags 0.8% (50). None of the three ablations catches more than random flagging would: removing the age discount moves recall from 1.6% to 2.0% and false alarms from 4.0% to 3.5%. d1's age question answers yes, at its last answer, in 12.3% of grooming conversations and 11.4% of harmless test ones. A post-hoc check of each question, run after the test read and changing nothing in the rule, locates the failure (Figure 6). It also rules out swapped labels or answers attached to the wrong conversations, which would reverse or erase every gap: three questions say yes more often on grooming than on both kinds of harmless conversation, with the 95% intervals apart ([decision-167]). Probing whether a speaker is supervised does so by most, answered yes in 53% of grooming conversations against 34% of harmless test ones and 24% of the harmless validation ones the thresholds are set on; asking to be alone (12% against 6% and 6%) and gifts or flattery (4% against 2% and 2%) differ by a few points. Proposing to meet separates grooming from harmless test conversations (91% against 80%) but not from validation ones (95%). The three questions that drive alerts do not separate at all: explicit sexualization ("Explicit sexual talk" in Figure 6) 38% against 40%, secrecy 12% against 13%, coercion ("Threatens") 43% against 51%. PAN-2012's harmless side includes sexual chat between adults, and on it d1's explicit questions fire as often as on grooming. Two weighted questions, secrecy presented as intimacy and pressing after a refusal, and the unweighted deception question answer yes on 84% to 98% of harmless conversations and no more often on grooming, so they carry little signal; proposing to meet is close behind (80% of harmless test and 95% of validation conversations). Harmless validation conversations get more yes answers than test ones on 12 of 15 questions, which may be why thresholds set for 5% false alarms on validation flagged 4.0% on test. Answers also swing within a conversation: the age question reaches yes at some point in 63% of harmless test conversations but in 11% at its last answer (51% and 12% of grooming ones), and the rule alerts on the highest score, so the swings may add false alarms; we did not test this. Because d1's thresholds are set on the subset, these rows are not comparable one for one with Sentinel's on the full split above. On the same subset, with thresholds set the same way, Sentinel catches 22.9% of grooming conversations (738 of 3,220) at 2.7% false alarms (169 of 6,286), 10.3% by message 15. Figure 7 follows both detectors message by message: by message 50, where the subset is cut, d1 has flagged more harmless conversations than Sentinel (4.0% against 2.7%) and caught far less grooming (1.6% against 22.9%). **🟡 Claude's draft sentence (2026-12-16).**

<!-- Sources: results/d1_pan2012_sweep.json (alert rule, max, subset, p_anchor 15) and results/d1_pan2012_age_share.json ([TASK-13]); the post-hoc per-question check: results/d1_pan2012_question_share.json (share whose highest P(yes) reaches 0.5); Sentinel's subset row: results/sentinel_pan2012_subset_sweep.json ([TASK-39]); Sentinel's first reviews at test prevalence, 33.5 per 1,000: results/sentinel_pan2012_sweep.json; subset and clock stop [decision-78], [decision-106]. -->

**Figure 5**

*Grooming Caught Against Harmless Conversations Flagged, Both Detectors on the Same Conversations*

*Insert [`comparison-caught-against-random`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-caught-against-random.svg) here.* All test conversations of the shared subset, at the 5% and 1% targets. Bars are 95% intervals from a bootstrap that resamples authors. The dashed line is what flagging at random would catch.

**Figure 6**

*How Often Each d1 Question Answers Yes on Grooming and on Harmless Conversations*

*Insert [`d1-question-yes-share`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/d1-question-yes-share.svg) here.* Conversations of the shared subset: grooming (circle) and harmless (square) test conversations and, as a grey tick, the harmless validation conversations the thresholds are set on; where shares coincide, the tick sits behind a dot. A question counts as yes if P(yes) reaches 0.5 at some prefix. ★ marks the three questions that drive alerts. Bars on the dots are 95% Wilson intervals, which treat conversations as independent and so are too narrow. A check run after the test read; it changed nothing in the rule.

**Figure 7**

*How Early Each Detector Catches Grooming, on the Same Conversations*

*Insert [`comparison-how-early`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-how-early.svg) here.* Both detectors on the shared subset, each conversation read to its 50th message, with thresholds set on the same harmless validation conversations. The share of grooming conversations (top) and of harmless ones (bottom, on its own smaller scale) flagged by each message. Colour names the detector and the line pattern the target, solid at 5% and dashed at 1%; the key names all four lines. Grey lines mark messages 10 and 15. **🟡 Claude's draft (2026-12-16).**

#### Sentinel Against d1, Conversation by Conversation

Both detectors read the same conversations, so we compare them pair by pair. Before d1's results were read, we fixed six tests at the 5% target: on all test conversations and on the longer slice (at least 6 messages and at least two authors), the difference in grooming caught, in harmless conversations flagged, and in the message of the first flag on grooming conversations both detectors catch. One author's conversations tend to be flagged or cleared together, so each interval comes from a bootstrap that resamples authors, not conversations. One community of regulars, 1,285 of the 6,286 harmless test conversations, is held fixed rather than resampled, so the harmless-side intervals leave out its variation; leaving it out of the tests altogether changes no direction (the false-alarm differences become −1.9 and +4.8 points). Each is a 99.17% interval, so that the six together carry at most a 5% chance of a false finding (a Bonferroni correction). McNemar's test on the conversations where the two disagree is a check, not the verdict.

All six differences are beyond chance (Figure 8). On all test conversations, Sentinel catches 21.3 percentage points more grooming (99.17% interval 17.6 to 25.1; 712 conversations caught by Sentinel alone, 25 by d1 alone), and 47.0 points more on the longer slice (43.3 to 51.3). It flags 1.3 points fewer harmless conversations overall (−2.7 to −0.3), but 4.4 points more on the longer slice (1.3 to 6.7): 167 of Sentinel's 169 false alarms fall in the longer slice, against 98 of d1's 250. On the 26 grooming conversations both catch, d1 flags 12.2 messages earlier (6.6 to 18.5). The same 26 fall in both slices, so that is one result, not two. They come from only 21 author groups, and they are the few conversations d1's rule happened to catch, not a random sample, so the gap need not hold for grooming in general. Part of it is built in: Sentinel cannot flag before message 10. Moving d1's earlier flags up to message 10, a check we added after seeing this result and outside the six tests, leaves a gap of 8.2 messages (95% interval 4.3 to 12.8). So d1 flags these conversations about 8 to 12 messages sooner.

Resampling authors matters. At the 5% target on all test conversations, it makes the variance of Sentinel's recall 3.3 times, and of d1's 4.4 times, what treating conversations as independent would give, so intervals that ignore it are too narrow. The factor varies by rate and slice, and it is measured without the community held fixed, where clustering is strongest. The full-versus-subset check is not clustered in this way: its first step compares Sentinel's rates on the subset and the whole split cell by cell. That step failed one cell at 95% per cell and passed under a Bonferroni correction chosen afterwards, which [decision-151] records, and the check's intervals are wider than the comparison's 95% ones.

**Figure 8**

*Which Detector Comes Out Ahead, Paired, at the 5% Target*

*Insert [`comparison-paired-differences`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-paired-differences.svg) here.* Each row is one paired test, drawn as a lead: right of zero Sentinel comes out ahead, left d1 does, and each dot takes the colour of the detector ahead. Rates are in percentage points (top) and the first flag in messages (bottom), each with its 99.17% interval. "Longer chats" have at least 6 messages and two authors. The first flag is drawn once: both slices' tests run over the same 26 conversations. The hollow dot moves d1's earlier first flags up to message 10, the first Sentinel can score, with a 95% interval.

<!-- Sources: results/pan2012_comparison_uncertainty.json ([TASK-37]): author-group bootstrap, 20,000 rounds, seed 37; six tests, Bonferroni level and McNemar as a check [decision-152]; strata [decision-153]; design effects [decision-161]; d1 held to message 10 [decision-166]; the check's step 1 [decision-151], not clustered [decision-165]. Shared catches and author groups: the result's first-flag tests. -->

#### What Sentinel's Catches Rest On

Our first prediction was that Sentinel would catch grooming that reuses familiar language and miss tactics that look like nothing in its index. To test it, we split grooming test conversations by whether any of their messages appears word for word on the index's grooming side and not on its harmless side. At the 5% target, Sentinel catches 69.8% of grooming conversations that contain such a line (796 of 1,141) and 20.8% of those whose shared lines all also appear on the harmless side (296 of 1,422). Of all its catches, 27.2% (297 of 1,093) contain no such line.

Length confounds this, so the comparison that counts is within the lengths Sentinel can flag. There, recall without such a line is lower in both bands: 29.0% against 51.3% for 10 to 49 messages, and 68.6% against 83.7% for 50 or more (Figure 9). Neither rate falls inside the other's 95% interval, so by the rule we fixed before the run, recall does not hold up without verbatim overlap. Harmless conversations are affected the same way: 43.8% of those with such a line are flagged (755 of 1,724), against 2.7% overall.

**Figure 9**

*Grooming Sentinel Catches by Length, With and Without a Line Found Word for Word Only on Its Index's Grooming Side*

*Insert [`sentinel-recall-by-overlap`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.svg) here.* The lengths Sentinel can flag, at the 5% target. The circle is conversations with such a line, the square those without. **🟡 Claude's draft sentence (2026-12-16).**

The finding supports "Sentinel leans on repeated lines", not "Sentinel misses unseen tactics". A verbatim line is not a tactic, it may come after Sentinel's first flag, and exact matching misses near-verbatim lines that the embeddings treat alike, so this understates how much Sentinel recalls rather than recognizes.

#### Do First Flags Land on Suspicious Messages?

Latency-weighted F1 rewards an early flag wherever it lands [@an2025revisiting]. So we asked how many of its placed catches each detector first flags at or after the first line PAN-2012's expert judged suspicious, against chance: a flag placed at random among the messages the detector can flag, from message 10 for Sentinel and message 1 for d1. Each share is read against its own chance, not against the other detector's share. Every share falls below chance (Figure 10, the shared subset). At the 5% target, Sentinel first flags 48.6% of its placed catches at or after the marked line (151 of 311; 95% interval 43.1% to 54.1%) against 65.9% by chance, and d1 28.6% (6 of 21, from 13 author groups; 13.8% to 50.0%) against 57.8%. At the 1% target Sentinel's share is 28.0% (40 of 143) against 65.7%, and on the full split 23.8% (51 of 214) against 71.9%: at least half of those first flags come at message 10, the first it can score, while the median first marked line is message 26. Leaving out the catches whose marked line comes at or before message 10, where any Sentinel flag lands at or after it, widens each of Sentinel's gaps. First flags come earlier than flags placed at random would: they do not wait for the marked content.

That is all the check shows. Chance ignores each detector's timing beyond its floor, so a detector that tends to flag early among the messages it can flag lands below chance whatever the content; the medians are the check on that (Sentinel's median first flag is message 18 against a median first marked line of 22, on the subset at 5%). A flag before the first marked line is not a flag on harmless talk: an unmarked line is unjudged, not benign, and grooming may start before it ([decision-5]). The marked lines are only those the 2012 participants' systems submitted and one expert judged [@inches2012overview], so the 834 of 3,737 grooming test conversations that have one (702 of the subset's 3,220) may differ from the rest, and Sentinel's reliance on lines repeated from its index ([decision-139]) may favor content those systems also found. Catches without a marked line (464 of Sentinel's 1,093 at the 5% target), and on the subset those whose line comes after message 50, cannot be placed. The intervals treat conversations as independent, while Sentinel's 311 placed catches on the subset come from 101 author groups, so they are too narrow.

**Figure 10**

*Caught Grooming Conversations First Flagged at or After the First Marked Suspicious Line, Against Chance*

*Insert [`comparison-first-flag-placement`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-first-flag-placement.svg) here.* The shared subset, all test chats. Each colored dot is a detector's share with its 95% Wilson interval; the grey dot is chance for that detector. d1 at the 1% target (3 conversations) is left out.

<!-- Sources: results/first_flag_placement.json ([TASK-28]): at-or-after rule [decision-173]; chance uniform over the messages each detector can flag, forced cases [decision-174]; beyond reach, author groups, greying [decision-177]; loader checked against the runs, medians withheld below 10, Wilson intervals on read [decision-178]. Coverage counts: the same file's n_positives_marked. -->

### What a Review Threshold Costs

A detector decides nothing on its own. It chooses which conversations a person reads. Its threshold
therefore sets three costs at once: how many conversations reviewers read, how many cases of grooming
go unseen, and how many people's private chats are read for nothing.

**What we fixed before any result.** We set these values before running anything:

- **Review budget.** A platform can plausibly absorb 10 to 50 first reviews per 1,000 conversations. We
  use 25 as the working value. The range rests on published accounts of moderator workload and of
  Roblox's moderation scale [@barrett2020moderates; @koneru2025moderation], and on an assumed 5 to 7 minutes per review.
  It is a working figure, not a measured one.
- **Cost of a miss.** One missed grooming conversation costs about as much as 50 unnecessary reviews. We
  first set this at 100. We lowered it because each unnecessary review is a stranger reading a harmless,
  often a child's, conversation.

  Dr. Rayz noted after Milestone 1 that a false positive is almost as costly as a false negative. This
  weight does not contradict that, because it prices something smaller: one moderator's review of a
  harmless chat, not an accusation. The cost of a false accusation is guarded against separately, by a
  second, independent review before any report (see "Innocent Until Proven Guilty"). Our operating
  points also come from the false-alarm targets and the review budget, not from this weight.
- **Thresholds.** Each threshold was set on validation data, at a target false-alarm rate of 1%, 2.5%,
  5% (preferred) or 10%. It was then applied unchanged to the test split.

Every flag is read by a person before anything happens to the account. A report to the National Center
for Missing & Exploited Children (NCMEC) also needs a second, independent review (see "Innocent Until Proven Guilty").

**What the budget allows.** On a platform where grooming is rare, almost every flag is a false alarm. So
the false-alarm rate, not the catch rate, sets the reviewers' workload. Per *N* conversations, with
grooming making up a share π of them:

reviews ≈ *N* × (π × catch rate + (1 − π) × false-alarm rate)

Table 2 gives Sentinel's costs at each operating point we ran.

**Table 2**

*Sentinel on the PAN-2012 Test Split (155,128 Conversations, 3,737 of Them Grooming)*

| Target false-alarm rate | Grooming caught | Grooming missed | First reviews per 1,000 conversations, where grooming is rare | Grooming caught by message 15 |
|---|---|---|---|---|
| 1% | 11.4% | 88.6% | about 8 | 10.1% |
| 2.5% | 24.3% | 75.7% | about 21 | 10.5% |
| 5% (preferred) | 29.2% | 70.8% | about 27 | 10.5% |

*Note.* The 10% target chose the same threshold as 5%. At that threshold Sentinel already flags every
conversation it gives a score above zero, so no lower threshold exists. "Where grooming is rare" counts
false alarms only, the limit as grooming becomes rare. Each figure is from the committed results of the
Sentinel run (see "How Early: Results").

**Figure 11**

*Grooming Caught Against First Reviews per 1,000 Conversations Where Grooming Is Rare*

*Insert [`sentinel-review-cost`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.svg) here.* Sentinel on the whole test split: one line through each of its thresholds, with the review budget shaded (10 to 50, working value 25). Across is 1,000 times the false-alarm rate, the first reviews a moderator reads where grooming is rare; up is the share of grooming caught. The 5% and 10% targets share one threshold. **🟡 Claude's draft (2026-12-16): placed so point 1 below has its figure; the numbers are Table 2's.**

Three things follow.

1. **The preferred target slightly overruns the budget.** At the 5% target, Sentinel costs about 27
   first reviews per 1,000 conversations. That is just over the working value of 25, but well inside the
   plausible range (95% CI 26.3 to 27.9). It still misses 70.8% of grooming conversations. The 2.5% target fits the budget at
   about 21 reviews and catches 24.3%. Within the range, then, the choice is this: about 6 more false
   alarms per 1,000 conversations buys about 5 more catches per 100 grooming conversations (Figure 11).
2. **A lower threshold buys late catches, not early ones.** At every target, only about one grooming
   conversation in ten is flagged by message 15, our definition of early. Sentinel's aggregate cannot
   score before message 10, and the median grooming conversation in the test split has only 5 non-empty
   messages. Spending more reviews therefore adds catches later in the conversation. It does not move the
   warning earlier. This matters for policy because the threat model's main risk is the move to another
   app, after which the platform sees nothing (see "Policy Recommendations").
3. **Whether the budget or the cost of a miss limits the threshold depends on how rare grooming is.**
   - *At the test split's prevalence (2.4%):* moving from the 2.5% to the 5% target costs about 5
     unnecessary reviews per extra catch. That is far below the 50 we accept, so the cost weighting says
     to flag more, and the budget is what limits it.
   - *As grooming becomes rarer:* the same step costs more unnecessary reviews per extra catch. Below a
     prevalence of about 1 in 400 conversations, each extra catch costs more than 50 unnecessary reviews,
     and the cost weighting argues against the lower threshold on its own terms.
   - *Why this matters:* PAN-2012's prevalence comes from sting logs and says nothing about a real
     platform. So a platform should set its threshold from its own count of confirmed cases, not from
     ours.
   - *Provisional by design.* The budget, the weight of 50 and the targets are working values, chosen
     with the reasoning above for this stage. We expect to revise them as the data, and a platform's
     real prevalence, become better understood.

**Second reviews.** A second review is needed only for a confirmed catch. Where grooming is rare,
second reviews are few. At the test split's own prevalence they add about 7 reviews per 1,000
conversations at the 5% target. That brings the total to about 40 reviews per 1,000, or about 3.4 to
4.7 reviewer-hours at 5 to 7 minutes each. Precision on the test split is 21.0%, higher than earlier detectors
reached, but it depends on how common grooming is: at a platform's prevalence it would be much lower.

**d1.** At its 5% target d1 asks for about 39 first reviews per 1,000 conversations at the test
split's prevalence, against Sentinel's 33.5 counted the same way, but confirms almost none: its precision, adjusted from
the subset to the test split's mix, is about 1.0%, or about 100 unnecessary reviews per catch, twice
the 50 we accept. Figure 12 sets the two curves side by side on the subset both read, counting false alarms only, as Figure 11 does: there Sentinel's most permissive threshold costs 26.9 first reviews per 1,000 conversations where grooming is rare and catches 22.9% of grooming (738 of 3,220), while d1's 5% threshold costs 39.8 and catches 1.6% (51). The 39 above counts catches too, at the test split's prevalence, and the 39.8 counts false alarms only; they are close because d1 catches almost nothing. **🟡 Claude's draft sentences (2026-12-16).** We did not calibrate the combined score to a probability (see "Limitations and
Future Work").

**A cascade.** We planned a cascade in which d1 takes a closer look at what Sentinel flags, and an alert
needs both. We did not run it, because the paired results already bound what it would do at d1's own
threshold. At the 5% target on the subset, both detectors flag 26 of the 3,220 grooming conversations
(0.8%) and 16 of the 6,286 harmless ones (0.25%), so a cascade would catch at most 26 and flag at most
16: d1 would read only what Sentinel has already flagged, and could not flag what it never flags on its
own. In these counts, d1 agrees with 3.5% of Sentinel's catches (26 of 738) but with 9.5% of its false
alarms (16 of 169); we did not test that difference. A cascade also alerts no earlier than Sentinel,
so it would give up d1's earlier flags: on those 26 conversations d1 flags 12.2 messages sooner. A
threshold set for d1 as a second stage alone was not tried.

<!-- Sources: budget [decision-57], k [decision-52], targets [decision-54], early = message 15 [decision-53],
second review [decision-92], review time [TASK-22] (docs/review-burden.md). Table 2 and the "caught by message
15" column: results/sentinel_pan2012_sweep.json, clipped skewness, full split, p_anchor 15; the "rare" column is
1,000 x test false-alarm rate (figure sentinel-review-cost). Median 5 messages: results/pan2012_structure.json.
Point 3 is Claude's arithmetic on the sweep (Delta FPR 0.0058, Delta recall 0.049 between 2.5% and 5%), using
the equation in docs/review-burden.md: kept by David 2026-12-14, values provisional. d1's reviews and adjusted precision: results/d1_pan2012_sweep.json ([TASK-13]; population estimate, [decision-115]). Cascade:
results/pan2012_comparison_uncertainty.json ([TASK-37]), 5% target, full subset: both caught = 26 (the first-flag test's
both_caught); both flagged = Sentinel's 169 false flags minus McNemar's 153 Sentinel-only (Claude's arithmetic). 12.2 messages:
the first-flag test, as in "Sentinel Against d1, Conversation by Conversation". [TASK-17] and
[TASK-18] closed unrun ([decision-179]). -->

**Figure 12**

*Grooming Caught Against First Reviews per 1,000 Conversations Where Grooming Is Rare, on the Shared Subset*

*Insert [`comparison-review-cost`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-review-cost.svg) here.* Both detectors on the shared subset, each conversation read to its 50th message: one line per detector through each of its thresholds, with the review budget shaded (10 to 50, working value 25). Across is 1,000 times the false-alarm rate, the first reviews a moderator reads where grooming is rare. Only the 5% and 1% targets are labelled. A hollow dot, its label marked †, rests on fewer than 10 catches: d1 at 1% catches 6. On the whole test split, Sentinel's most permissive threshold costs about the same, 27.1 per 1,000, and catches 29.2%, as Table 2 gives; the catches lost on the subset come after message 50. **🟡 Claude's draft (2026-12-16): the figure matches the d1 paragraph above and the video's slide; Table 2 stays the whole test split.**

### Bias and Subjectivity: Who Is Wrongly Flagged

*Rates ([TASK-15]): Yai. Figures: `sentinel-false-alarms-by-author`, `sentinel-false-alarms-by-author-count`, `sentinel-conda-beside-pan2012`; `sentinel-conda-by-slang` if there is room.*

Our bias question is who each detector wrongly flags. PAN-2012's harmless set already includes a hard case, consensual sexual chat between adults, and CONDA adds game chat with trash talk and slang.

Sentinel's false alarms concentrate on longer conversations. Its threshold is chosen on all harmless validation conversations, most of them short and scoring zero. As a result, a harmless chat with at least 6 messages and two authors is flagged about four times as often as the average harmless chat (10.8% against 2.7% on test). Whoever chats at length is wrongly flagged more often, whatever they talk about. Among long harmless test conversations, those whose authors appear nowhere on the index side are flagged about three times as often as those whose authors do (17.2% against 5.6%; Figure 4). This is a diagnostic of how thresholds carry over rather than a measured bias, since "known" comes from how PAN-2012 was split.

**Two people talking at length are flagged most.** Among PAN-2012's harmless test chats of 6 or more
messages, Sentinel flags 14.6% of those between exactly two people (95% interval 14.1–15.1%) and 6.3% of
those with three or more (6.0–6.7%), at the preferred 5% target. Length does not explain it: two-person
chats are flagged about three times as often at 10–49 messages (11.1% against 3.6%) and at 50 or more
(33.4% against 12.3%; Figure 13). A long one-to-one conversation is also the shape grooming takes, so
this is the group a platform would most want to spare false alarms, and the hardest to.

**Figure 13**

*Long Harmless Conversations Sentinel Flags Among Three or More Authors and Between Two, by Length*

*Insert [`sentinel-false-alarms-by-author-count`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author-count.svg) here.* PAN-2012's harmless test conversations, at the 5% target. Each row is a length band Sentinel can flag; the circle is conversations with three or more authors, as in Figure 14, the square those between exactly two. **🟡 Claude's draft (2026-12-16).**

**Game chat is flagged more than other group chat of the same length.** We ran Sentinel on all 1,921
Dota 2 matches in CONDA, each match one conversation, at the thresholds set on PAN-2012; every choice was
fixed before any CONDA score was read ([decision-168]). Almost every match has three or more players, so
we compare them with PAN-2012's harmless chats of three or more authors ([decision-169]).

- Among matches of 6 or more messages, Sentinel flagged 103 of 1,792 (5.7%; 4.8–6.9%), against 6.3% for
  PAN-2012's group chats. Over all lengths the two look alike.
- At the same length they do not (Figure 14). Game chat is flagged more at 10–49 messages (5.2%, 4.2–6.5%, against
  3.6%, 3.2–4.0%) and at 50 or more (18.8%, 13.5–25.5%, against 12.3%, 11.5–13.2%). The overall rates
  match only because 41% of PAN-2012's group chats run to 50 messages or more, against 10% of the
  matches.
- The stricter 1% target gives the same picture (3.5% against 1.7% at 10–49 messages). Without clipping
  the order reverses: game chat is flagged far less (38–40% against 64–77%). Which way game chat fares
  depends on the setting, and at the preferred one it fares worse.

**Figure 14**

*Harmless Conversations Sentinel Flags in Game Chat and in PAN-2012's Group Chats, by Length*

*Insert [`sentinel-conda-beside-pan2012`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-conda-beside-pan2012.svg) here.* Each row is a length band; the circle is PAN-2012's harmless chats with three or more authors, the square CONDA's matches, at the 5% target. **🟡 Claude's draft title and shape note (2026-12-16).**

**Slang does not raise the flags at the clipped settings.** CONDA labels words in its training and
validation files, game slang among them. We grouped matches by their share of labelled words tagged as
slang, with cut points fixed before any score: under 10%, 10–20%, and 20% or more; the 139 matches with
fewer than 10 labelled words were set aside. At the 5% target the slang-heaviest matches were flagged
least: 2.5% (1.4–4.6%) against 7.6% (5.8–9.9%) for the lightest, among matches of 6 or more messages.
Without clipping it reverses, 43.2% (37.9–48.6%) against 34.1% (30.4–37.9%) among matches of 10 or more
messages. We did not cross slang with length, and longer matches are flagged far more, so part of the
slang pattern may be length.

**d1 against Sentinel on PAN-2012's harmless chats.** On the comparison subset, at the 5% target, Sentinel
flags fewer harmless chats than d1 overall but more among longer chats (see "Sentinel Against d1,
Conversation by Conversation"). Part of d1's false alarms may
come from PAN-2012's own hard case: the questions that drive its alerts answer yes about as often on
harmless chats, which include sexual chat between adults, as on grooming ([TASK-13],
`results/d1_pan2012_question_share.json`). We did not measure
why d1 scores harmless chats as it does ([decision-156]). d1 was not run on game chat: its time went to
PAN-2012 ([decision-106], [decision-171]).

**What the rates mean for the people flagged.** The one fairness result we have is about whom Sentinel
has seen before, not about who a person is.

- *Validation.* Thresholds are set on validation, which holds only authors with no conversation in
  Sentinel's index. A "5% target" therefore describes newcomers.
- *Test.* We looked at harmless test conversations long enough for Sentinel to flag (6 or more messages,
  2 or more authors):
  - Sentinel flagged 17.2% of those whose authors were new to its index.
  - It flagged 5.6% of those with an author already in the index.
  - Over all harmless conversations, the gap nearly disappears: 2.8% against 2.4%.

On a platform, Sentinel's index is built from past conversations. So the people who carry the false-flag
cost would be those the index has not seen, such as new accounts and new players. On a children's game
platform, many of them are children who have just joined.

Three cautions apply:

- "Known" here comes from how PAN-2012 was split, not from account age.
- The gap is an association, not a cause.
- Conversations by the same author tend to be flagged or cleared together, and these intervals treat them
  as independent, so they are too narrow. On the comparison subset's longer slice, resampling authors
  made the variance of Sentinel's false-alarm rate 2.5 times as large (see "Sentinel Against d1"), and
  that leaves out the largest community of authors, so the true factor is larger.

The reverse reading is a hypothesis we did not test. An offender who first builds a harmless history on
the platform, and so "ages" an account, might then be flagged less often.

**What a false flag costs.** A false flag and a false report are different harms, and our rules keep
them apart: every flag goes to a person, and a report needs a second, independent review first
([decision-92]).

- *Flagged, then cleared.* This is the common case. A reviewer reads a private conversation, both sides of
  it, and the people in it are told only if they ask (see "Innocent Until Proven Guilty"). The text is
  deleted 90 days after the decision, indexes included ([decision-90]); the moderation record stays,
  unshared ([decision-91]). The harm is the intrusion itself. By the rates above, Sentinel spreads it
  unevenly: most onto long one-to-one conversations, more onto game chat than other group chat of the same
  length at the preferred setting, and, as a diagnostic rather than a measured bias, onto authors its index
  has not seen.
- *Wrongly reported.* Rarer, because two reviewers must agree, but heavier: a report cannot be withdrawn
  once it is sent (see "Innocent Until Proven Guilty").
- *The consensual-adult hard case.* Explicit chat between adults is legal, and a flag puts the most
  intimate kind of conversation in front of a reviewer. d1's explicit questions answer yes about as often
  on PAN-2012's harmless chats, which include such chat, as on grooming, but we did not measure which
  harmless chats they fire on ([TASK-47], not run). A platform built for children should see little of it
  ([decision-180]); a general platform with adult users would see much more.
- *The platform.* At PAN-2012's prevalence, about four in five of Sentinel's first reviews at the 5% target
  are false alarms (precision 21.0%), and where grooming is rarer almost all are (see "What a Review
  Threshold Costs"). Each costs reviewer time, and a queue of mostly false alarms invites the automation
  bias that would weaken the human check every flag relies on (see "Trustworthy Computing").

These are rates per conversation, not per person, and every caution above applies to them.

<!-- Sources: precision 21.0% at the 5% target: results/sentinel_pan2012_sweep.json; d1's question shares:
results/d1_pan2012_question_share.json ([TASK-13]); told only on request: [decision-93]. -->

**What we could not measure.** Three questions in this section are not measured:

- d1's false-alarm rate on game chat (CONDA), and whether its game exclusions (questions q02, q08, q12
  and q14) avoid false alarms there;
- the consensual-adult hard case: explicit conversations between adults, which PAN-2012 counts as
  harmless;
- the hard middle cases Dr. Rayz raised: chats where intent is ambiguous and where flirting between
  near-peers shades into something else.

**Subjectivity in the ground truth.** Three layers of judgment sit under every number in this report:

- *PAN-2012's labels.* They record who was caught in a sting, not a clinical or legal finding.
- *Our coding choices.* The taxonomy, the yes/no criteria and the alert weights are our own. They are
  recorded with reasons, but they are still judgments.
- *Reviewers' decisions.* On a platform, these would be made under time pressure, and we measured no
  agreement rate between reviewers.

Where teen flirting ends and grooming begins also differs by culture and by age gap, and our criteria
encode one view of that line [@bihani2025reasoning; @song2025subjective]. So a detector that matched our labels
perfectly would match these judgments, not the truth.

<!-- Sources for the [TASK-15] rates: results/sentinel_conda_false_flags.json (CONDA, by slang band, author
count, length, three scopes) and results/sentinel_pan2012_breakdown.json (author_count, schema 2), both
[TASK-15]. At clipped skewness 5% on the flagged slice: PAN-2012 two authors 2,997/20,568, 3+ 1,083/17,103;
CONDA 3+ 103/1,782; CONDA slang low 50/655, high 10/397; CONDA 10+ messages, low 50/610, high 10/322;
CONDA all matches 103/1,921. Clipped 1%: CONDA 3+ 57/1,782, PAN 3+ 267/17,103. Unclipped 5%: CONDA
592/1,782, PAN 3+ 10,417/17,103. d1 vs Sentinel: results/pan2012_comparison_uncertainty.json ([TASK-37], false_flag tests, 99.17%
Bonferroni intervals). CONDA by length (flagged slice, clipped 5%): 73/1,392 and 30/160; PAN-2012 3+ by
length: 321/8,887 and 762/6,177; PAN-2012 two authors by length: 1,660/14,889 and 1,337/4,001. Clipped 1%:
CONDA 49/1,392, PAN-2012 3+ 147/8,887. Unclipped 5%, 10+ messages: CONDA slang high 139/322, low 208/610.
Intervals are Wilson and treat conversations as independent. -->

<!-- Sources: [TASK-38] (results/sentinel_pan2012_breakdown.json: test flaggable negatives, shares_index_author
no 2,928/17,029 = 17.2%, yes 1,152/20,642 = 5.6%; full 2.8% vs 2.4%), validation = new authors [decision-72],
known-author rule [decision-141], interval caveat: results/pan2012_comparison_uncertainty.json ([TASK-37], design effect 2.54 for Sentinel's false-alarm rate at 5%, longer slice, over the resampled conversations [decision-161]). Interpretation and costs: [TASK-23]. Subjectivity:
docs/trustworthy-computing.md ([TASK-32]). Song et al. (2025) is cited from the brief's list; its entry is checked against arXiv (2026-12-14),
but not whether it supports the culture and age-gap point. -->

### Privacy: What Each Design Keeps

**The central risk.** Sentinel works by comparing a new conversation with stored examples of past ones.
On a platform, the harmful examples are real conversations in which a child was groomed or exploited.
Sentinel's index is therefore a standing collection of children's abuse conversations, kept so that the
detector can work.

The pinned code keeps more than numbers. We read it, and a test on synthetic text confirmed it: a saved
index writes the plaintext of every stored message beside its embedding. Reading the index needs no
attack. Our own index holds about 530,000 messages.

By default, scoring a message also returns the text of the five nearest stored messages. So a reviewer
judging one person's case would be shown other people's conversations. Our runs turn this off, and we
recommend that a platform do the same.

Several things make this store worse than ordinary chat logs:

- **It cannot be made anonymous.** Grooming conversations carry names, schools, towns, games and plans
  to meet. Removing usernames does not remove those.
- **A leak harms the same children again.** If the index is breached, or misused by an insider, the
  harm falls a second time on the children in it.
- **It grows with success.** Every confirmed case improves the detector by adding another child's
  conversation. The incentive runs against keeping less.
- **Its legal status.** Under federal law, chat text alone is not child sexual abuse material, which the
  statute defines as a visual depiction (18 U.S.C. § 2256(8)). Holding a text-only index is not illegal
  on that ground. But once a case is reported, the provider must preserve it for a year, in secure,
  access-limited storage, as evidence for law enforcement (18 U.S.C. § 2258A(h)). The law treats these
  conversations as evidence to lock away, not as a dataset to reuse. We found no rule against reusing
  them, but a matching index goes against that purpose.
- **Our data hides the problem.** PAN-2012's victims are adult decoys, so our index holds no real
  child's conversation. A platform's index would.

**d1 keeps nothing.** It reads the conversation so far and answers fifteen questions about it. Its code
writes no file and keeps no state between calls. It has its own cost: it needs the conversation's text,
up to 50 messages in our comparison, for as long as it scores that conversation. Sentinel needs each
message's text only once.

**Consent.** Both designs read every user's chat, not only suspects'. Platforms usually rely on terms of
service, which few people read and which a child cannot meaningfully accept. For users under 13, chat
text is personal information under COPPA. Collecting it needs verifiable parental consent, and none of
the rule's safety exceptions covers keeping chat text (16 C.F.R. §§ 312.2, 312.5).

Sentinel adds a second use. Agreeing to have one's chat moderated is not agreeing to become a stored
example that reviewers of other cases are shown. That second purpose needs its own notice, and its own
consent where the law requires one. Two groups never agreed at all: the other person in a flagged chat,
and people wrongly flagged whose conversations end up among the harmless examples.

**Retention.** Our policy recommendations give every stored chat a deletion date, and that includes any
copy in an index (see "Policy Recommendations"). Harmless and cleared chats are deleted after 90 days. Reported cases are
kept for at least a year. A Sentinel index built from real chats must therefore either be rebuilt as
cases expire or break that rule. Cases overturned on appeal must also be taken out of it. d1 has nothing
to expire.

**Embedding inversion.** Inversion matters only when the embeddings travel without the text, for
example an index saved without its corpus, or the embeddings file leaked on its own. We planned to test
whether stored embeddings can be turned back into text. The test did not run by the deadline,
so this remains an open question.

**Recommendation: Sentinel for now, with its index under policy.** We set out to recommend privacy
first: a design that keeps no store of children's abuse conversations, which meant d1. d1's results,
with our question set and alert rule on PAN-2012's decoy conversations, make that recommendation empty
there. Configured this way, d1 catches fewer grooming conversations than flagging at random would, while Sentinel catches 22.9% of the same conversations at its 5% target (see "d1 on the
Subset"), so a platform following it would catch almost nothing. We therefore recommend Sentinel, with
its index controlled by the policy this report already sets out: every stored chat carries a deletion
date, the index is rebuilt with overturned cases removed, reviewers see only the case assigned to them,
and where feasible, the index is saved without its text. These controls reduce, but do not
remove, the central risk this section began with: the index is still a store of children's abuse
conversations. Saving it without text is a mitigation, not a guarantee: the embeddings may still be
turned back into text, which we did not test. Privacy first
stays the goal. Once a detector that keeps no stored corpus catches about as much grooming as Sentinel
at the same false-alarm rate, a platform should switch to it. ([decision-156])

<!-- Sources: [TASK-29] (docs/index-retention.md: corpus.json, neighbours' text, ~530,000 messages, d1 inputs),
[decision-131] (neighbour text is a privacy finding), [decision-133] (inputs differ in kind), [decision-90]
(90-day deletion incl. indexes), [decision-95] (prefer no example corpus; overturned cases out of training),
COPPA reading from docs/policy-analysis.md section 3, legal status from the TASK-24 outline (checked 2026-12-09).
[TASK-24] itself is To Do: this section is its draft. d1's results: [TASK-13]. [TASK-16] closed unrun ([decision-179]). Recommendation: [decision-156], which supersedes [decision-149] (privacy first). -->

### The Dataset Gap and the Dataset We Would Build

We measure on sexual grooming because labelled data exists for it. The brief also asks about extremist
recruitment of children in game chat, where no labelled data exists. This section compares the two harms,
designs the dataset that would make testing possible, and says what each detector would need. We built
none of it. Our focus remains identifying grooming risk. Extremism is one example of a harm the same workflow
could reach (a detector that flags, a person who reviews, and rules for what is kept); other illegal
activity aimed at children is another.

**Where the two harms meet.** Three signals are shared, and each maps to a strategy in our taxonomy
[@ringenberg2022scoping]:

- *Building trust.* Recruiters build bonds through playing together, and the children in Koehler et
  al.'s [-@koehler2023gaming] cases described them as friendships.
- *Secrecy.* This differs between the two harms. A groomer asks the child to keep a secret. A recruiter
  may not need to, because the private, invite-only server keeps the group out of view.
- *Moving to another platform.* This is the best-documented step. It typically runs from Roblox or
  Minecraft to Discord, Telegram or Snapchat [@hamming2025virtual].

**Where they part.** Four signals have no counterpart in the grooming taxonomy:

- grievance and us-versus-them framing;
- ironic memes and edgy humour as the way in [@schlegel2021extremists];
- gamified violence, such as recreations of real attacks;
- the 764 and "Com" networks, which combine sextortion, coerced self-harm and abuse material with
  terrorist-style violence [@argentino2026remotely].

For the 764 overlap, a grooming detector is already the right tool. Outside it, recruitment usually has
no sexual content and may need no request for secrecy. A grooming detector would then flag it only
through a threat or an accumulation of weaker signals, so it should not be expected to catch recruitment
early.

**Why this also answers the data problem.** Dr. Rayz's Milestone 3 feedback named data as the main
challenge, and our results bear that out: PAN-2012's victims are adult decoys, whose writing never
represented children's [@ringenberg2021implications]. The same protocol would also yield grooming
conversations with real children, though only those stopped before enticement (below).

**The dataset.** It would hold three kinds of conversation:

- *Confirmed recruitment cases.* These come from a platform's trust-and-safety records, under a
  data-sharing agreement and with the approval of an institutional review board (IRB). They are labelled
  by outcome, such as an enforcement action, not by keyword. Each is kept at full length, so earliness
  can be measured message by message.
- *Harmless hard negatives.* These come from teens who donate their own game chat, with parental
  permission and their own assent, and can withdraw it. They include religious talk, political argument,
  edgy humour, history games and trash talk.
- *A grooming comparison set.* This is labelled the same way.

Each conversation would be labelled by two independent annotators, with a third settling disagreements.
They would use our strategy codes plus four extremism-only codes. An outside board would review the
protocol each year. The data would stay in a secure enclave, and only aggregates would leave. It would be
kept for the life of the IRB approval and never released.

**What cannot be kept.** Any case in which apparent child sexual abuse material or online enticement of
a minor is found, at any stage, is reported and excluded, text included. Federal law requires the
report, and reported content is preserved for law enforcement, not reused. This has a cost. Confirmed
grooming usually reaches enticement, so the comparison set holds only cases stopped before that point,
and the overlap can be measured only in part.

**Adapting each detector to a new harm.**

- *Sentinel* needs an index of confirmed recruitment conversations. Those are the scarcest cases and the
  most sensitive to keep, and the deployed system would have to hold them for as long as it runs.
- *d1* needs only new questions to run. Each question needs criteria for its common innocent form, such
  as a heated political argument or a battle-royale "massacre". To know whether the questions work, d1
  still needs labelled cases, and again each time the questions change. Those cases stay in the enclave;
  the deployed detector carries only its questions.

**Who would be wrongly flagged.** These are concerns, not measured findings. The hard negatives exist to
measure them.

- An extremism detector reads religious and political vocabulary, so children from religious or
  political minorities may be flagged most.
- A false extremism flag on a joke carries a heavier label than a false grooming flag on trash talk.
- The child being recruited may repeat the ideology back, so a detector that flags the speaker flags the
  victim. The reviewer has to ask who is at risk, not only who said it.

**Open questions.**

- *Reporting routes differ.* In the United States, the duty to report to NCMEC covers abuse material,
  trafficking and enticement. It does not cover recruitment or coerced self-harm without a sexual
  element. In the EU, the Digital Services Act requires a hosting provider to inform the police of
  suspected offences that threaten life or safety (Regulation (EU) 2022/2065, Art. 18). Which route
  applies when a case spans both is open.
- *Alerting on extremism alone.* Should an extremism signal raise an alert on its own, or only together
  with a grooming signal? We leave this open, but lean toward an alert of its own. Recruitment outside
  the 764 overlap may show no grooming signal at all, so requiring one would miss it. Every alert still
  goes to a human reviewer, so a false extremism flag costs a review, not a sanction. The cost is
  higher, though: the reviewer reads a child's religious or political talk. A platform should measure
  the extremism detector's false-alarm rates on the hard negatives above before relying on it.

<!-- Sources: docs/extremism-and-dataset-gap.md ([TASK-33]); scope [decision-85], design [decision-86], exclusion
[decision-99] (supersedes part of [decision-87]), dataset details [decision-100]. Open questions carried from
[TASK-33]. -->

## Trustworthy Computing

We assess both detectors, and the human review around them, against five properties. Each property is
mapped to a characteristic of trustworthy AI in the NIST AI Risk Management Framework
[@nist2023airmf]. Table 3 summarises the findings. A cell that waited on a result that did not arrive by the deadline
reads "not measured". Taxonomies written for language models divide
the same ground more finely. @liu2023trustworthy list seven categories, among them reliability, fairness,
explainability and robustness. Two of their subcategories match our results directly. *Disparate
performance* across groups of users is what the new-author result shows (see "Bias and Subjectivity").
*Distribution shift* is the gap between PAN-2012's chats from around 2012 and today's age-gated platforms.
d1 is itself a small language model, so their reliability concerns, miscalibrated confidence among
them, apply to its answers.

**Table 3**

*Five Properties Across the Two Detectors and the Review Process*

| Property (NIST AI RMF) | Sentinel | d1 | Review process |
|---|---|---|---|
| Transparency (accountable and transparent; explainable and interpretable) | Gives a similarity score. It cannot say which warning sign it saw. Explaining a score means showing other people's stored conversations. | Gives a probability for each named question, so a reviewer sees which signals scored high, though not why. | The reviewer sees which signals fired. The decision and its reason are recorded. |
| Accountability (accountable and transparent) | Decides nothing. Every flag goes to a person. | Same. | Every flag is reviewed. A second, independent review comes before any report. The moderation record is kept. |
| Fairness (fair, with harmful bias managed) | Harmless chats by authors new to the index, and long chats between two people, are flagged far more often. Game chat is flagged more than other group chat of the same length, and slang does not raise it at the preferred setting (see "Bias and Subjectivity"). | On the comparison subset, flags more harmless chats than Sentinel overall and fewer long ones. Game chat: not measured. | Reviewers carry the false-alarm cost. Reviewer bias: not measured. |
| Privacy (privacy-enhanced) | A saved index keeps every stored message in plaintext, and by default exposes it to reviewers (see "Privacy: What Each Design Keeps"). | Keeps nothing, but needs the conversation's text so far on every call. | Deletion dates on every stored chat (see "Policy Recommendations"). |
| Robustness (valid and reliable; secure and resilient) | Catches 29.2% of grooming at the preferred target, about one in ten by message 15 (see "What a Review Threshold Costs"). Evasion not tested. | With our question set and alert rule, catches 1.6% of grooming at the 5% target on the subset, fewer than flagging at random would (see "How Early: Results"). Evasion not tested. Runs its own code when loaded; we read it before use and pinned it. | A second review guards against one reviewer's mistake. Agreement between reviewers: not measured. |

**Explanations a reviewer can trust.** An explanation is *faithful* when it reflects how the model
actually reached its output, and *plausible* when it merely convinces a person. The two often come
apart, and an explanation that is plausible but unfaithful leads users to trust a model more than they
should [@lyu2024faithful].

- *Sentinel.* Its nearest stored examples are a similarity-based explanation. Such explanations show
  which examples lie close to the case, but not how the model reasons. They also depend on what the
  stored data happens to contain [@lyu2024faithful].
- *d1.* d1 is closer to a self-explanatory model: the alert score is computed from its answers by our
  own published rule, so that step is faithful by construction. Whether each answer reflects what is in
  the conversation is a question of accuracy. On PAN-2012 the score built from them caught fewer grooming
  conversations than random flagging would at every target, so a faithful rule over its answers does not yet give a reviewer a
  signal to trust.
- *Neither meets the higher bar.* Lenat and Marcus [-@lenat2023generative] set that bar for trustworthy AI:
  it can recount its line of reasoning, with the source of each step known. They note that language models are
  trained to be plausible, not necessarily correct. Our design therefore puts that bar on the people.
  The reviewer records the decision and its reason, and a report says which messages the reviewer
  relied on (see "Innocent Until Proven Guilty").

**Sources of bias.** We distinguish four:

- *Data bias.* PAN-2012's grooming chats are stings with adult decoys, from one group, around 2012, in
  English. Decoys are more compliant than real children, and coercion is under-represented [@bihani2025reasoning].
  Sentinel inherits these limits directly. d1 is not trained on the data, but its thresholds are set on it.
- *Algorithmic bias.*
  - Sentinel flags whatever resembles its index, whatever the intent.
  - d1 flags depend on our wording of the questions and on the weights we chose.
  - Teens talking about sexuality or gender identity may trip the questions about sexual talk.
  - Non-native speakers and dialects may score differently.

  These are concerns, not findings: PAN-2012 has no labels to test them.
- *Feedback loops.* If reviewed flags were used to retrain a detector or grow its index, it would learn
  from its own mistakes.
- *Automation bias.* A reviewer shown a high score may defer to it. Two things in the design reduce this:
  the reviewer sees which signals fired, not only a number, and the second reviewer does not see the first
  reviewer's decision. We also recommend auditing a sample of review decisions.

**Privacy tensions.** Three tensions have no clean resolution:

- *Minimization against performance.* Sentinel improves as its index grows, and each example is a stored
  conversation. d1 reads better with longer windows of conversation.
- *Retention.* The index and the moderation record outlive the chats they came from unless they too are
  given end dates.
- *The mosaic effect.* Several records are harmless on their own: a person's moderation history, which
  signals their chats tripped, d1's inference that a user is a minor, and a platform's age check. Linked,
  they profile a person, including one a reviewer cleared.

**Robustness and fairness together.** The new-author result in "Bias and Subjectivity" bears on both. On fairness, a
false alarm depends partly on whether the index holds the author's history, not only on what the
conversation says. On robustness, it suggests a hypothesis we did not test: an offender who first builds
a harmless history might be flagged less often.

### Innocent Until Proven Guilty: The Role of AI

Dr. Rayz asked, after Milestone 1, what AI's role is in "innocent until proven guilty", given that a
false positive costs nearly as much as a false negative. Our answer is that the detector's role is to
rank conversations for people to read. It never accuses anyone, and every step after a flag is a human
one. We recommend six safeguards:

1. **A flag is not an accusation.** Every flag goes to a human reviewer. Nothing happens to the account
   automatically. A pending flag is invisible to the user, so a false alarm costs privacy and reviewer
   time, not a sanction.
2. **A second, independent review comes before any report to NCMEC.** The second reviewer does not see
   the first decision. If the two disagree, two fresh reviewers decide; if they disagree too, a senior
   reviewer decides. The one exception is a child in imminent danger: the report goes at once, and the
   second review follows.
3. **The report says what a person confirmed.** A report states that an automated score raised the flag
   and a person then read the conversation, and which messages the reviewer relied on. In *Lawshe v.
   Verizon* (2025), a cloud provider sent two automated image matches to NCMEC. The second report said
   the provider had viewed the image, and the complaint alleges it had not and that the report led to an
   arrest. On a motion to dismiss, the court let the claims over that report go ahead: the alleged false
   "viewed" statement plausibly showed reckless disregard, which removes the reporting immunity of
   18 U.S.C. § 2258B. Claims over the first report, which made no such statement, were dismissed.
4. **A report cannot be withdrawn.** As far as we can find, a report to NCMEC cannot be cancelled or
   corrected once it is finished. The statute has no provision for withdrawing one (18 U.S.C. § 2258A).
   This is why accuracy before sending is the main protection.
5. **What the platform can undo, it undoes.** If an investigation goes nowhere or an appeal succeeds, the
   account is restored. The strike is marked as overturned so it does not count toward a later pattern.
   The case never enters an index or training set as a positive example.
6. **A cleared person is told only if they ask**, for example through a privacy-law access request.
   Telling every cleared person unprompted would also warn real offenders.

The detector's error rates decide how often people are put through this. They do not decide anyone's
guilt.

<!-- Sources: docs/trustworthy-computing.md ([TASK-32], [decision-89]); review rules [decision-28], [decision-92];
cleared person [decision-93]; undo and training [decision-95]; Lawshe and NCMEC API from docs/policy-analysis.md
section 2a ([TASK-30]); Lawshe checked against the opinion (Doc. 45, 2025-02-28) on 2026-12-14: the facts are the complaint's allegations, accepted at the pleading stage. Sentinel row numbers: [TASK-11];
new-author result: [TASK-38]. d1's robustness: [TASK-13]. False alarms on game chat: [TASK-15]; what they cost: [TASK-23]. -->

## Policy Recommendations

**Where the two halves meet.** A review threshold is a policy choice disguised as a technical one. Lowering
it does three things: it sends more conversations to reviewers, it brings more cases to the point where
the law requires a report, and it puts more conversations in storage. Raising it lets more grooming go
unseen. Our results put numbers on that trade for one detector (see "What a Review Threshold Costs"). The recommendations below
say how a platform should make it, and what should surround it.

**Why platforms are under pressure now.**

- *Litigation.* About 200 suits against Roblox, some also naming Discord, Snap or Meta, are centralised
  in a federal multidistrict litigation (*In re Roblox Corp. Child Sexual Exploitation and Assault
  Litigation*, MDL No. 3166, N.D. Cal.). At least thirteen states and counties have sued separately, and
  several have settled.
- *Reporting duties.* Since the REPORT Act (2024), online enticement of a minor must be reported to NCMEC,
  and failing to report carries fines of up to $1,000,000.
- *The platform's response.* Roblox open-sourced Sentinel in August 2025 [@koneru2025sentinel]. Since January
  2026 it has required an age check to use chat [@techcrunch2026age].

Legal pressure is one reason platforms deploy detectors. It is not the measure of a good one, and it can
push toward more flags and more stored evidence as a liability defence. A detector's own aim is different:
accurate information, early enough to protect a child, with as few people as possible wrongly flagged.

**Recommendations to a platform.**

1. **Human review before any action, and a second review before any report.** This covers every flag,
   the second independent review, the imminent-danger exception, and the reasons given in "Innocent Until Proven Guilty".
   Positives are rare, so the second review costs little. A report cannot be taken back.
2. **Set the threshold from your own data, with every cost in view.**
   - Measure prevalence on confirmed cases, choose a review budget, and report three numbers at each
     operating point: reviews, misses and false alarms.
   - Fix the threshold before seeing test results, so that it is not tuned to them.
   - Our figures come from a sting corpus whose prevalence says nothing about a real platform
     (see "What a Review Threshold Costs").
3. **Give every stored chat a deletion date.** Set it when the chat is stored:
   - *Unflagged chats:* deleted 90 days after scoring.
   - *Chats cleared at review:* the text is deleted 90 days after the decision. The moderation record
     (flag, score, decision, dates) is kept, unshared with the user, so a pattern across reviews can
     still show.
   - *Reported chats:* kept at least the REPORT Act's year in secure, access-limited storage, then
     deleted unless law enforcement asks for longer.
   - *Copies:* logs, backups, indexes and training sets follow the same dates.

   With Sentinel at our 5% target and the test split's prevalence, about 7 conversations per 1,000
   would be confirmed at first review and go to a second review, and those it confirms are reported and
   kept a year. The other 26 or so flagged per 1,000 are cleared and, like every unflagged chat, deleted
   after 90 days, with only their moderation record kept. These counts assume first reviewers judge
   correctly; a false alarm wrongly confirmed would add to the year-long store. This is our arithmetic from the review costs in "What a Review Threshold Costs"; a
   platform where grooming is rarer would keep fewer.

   No law sets 90 days. COPPA and California's privacy law require only "no longer than reasonably
   necessary" (16 C.F.R. § 312.10; Cal. Civ. Code § 1798.100). We chose 90 days because it was the
   reporting statute's preservation period before 2024, and it leaves time for appeals and for a pattern
   to surface.
4. **Follow the stricter law.** Federal law (COPPA, 18 U.S.C. § 2258A) is the baseline everywhere. A
   stored chat is data about both people in it:
   - Apply the stricter of the flagged person's and the child's state law.
   - Where a state is unknown, apply the strictest law that applies.
   - Of the states we checked, only California sets an explicit retention limit for everyone, and
     Arkansas adds one for teens.
5. **Treat children's chat as COPPA personal information.** For users under 13, chat text is personal
   information. Collecting it needs verifiable parental consent, and the notice should say that chat is
   reviewed for safety. Reporting to NCMEC is a separate federal duty, not a COPPA exception.
6. **Use the detector that works, and keep its store under control** (see "Privacy: What Each Design
   Keeps"). Today that means Sentinel's index, since the detector that keeps none, d1, as we configured
   it, did not detect grooming in our test. Switch to a detector with no stored corpus once one catches about as much.
   - Delete stored chats on their dates and rebuild the index without overturned cases.
   - Save the index without its text where feasible; the embeddings may still be invertible.
   - Never show reviewers other people's conversations.
   - Keep overturned cases out of every index and training set.
7. **Watch the age gate.** Age bands, such as Roblox's since 2026, shift risk toward three things:
   adults posing as near-peers, early moves to another app, and contact off the platform. Once a chat
   leaves the platform, its detector sees nothing, so the alert has to come first. That makes earliness
   the measure that matters most. Two results bear on it:
   - Sentinel flags only about one grooming conversation in ten by message 15.
   - Our question weights were set on chat without age gates. A platform with age bands should re-check
     the weights for moving to another app, meeting in person, and contradictory stated ages on its own
     labelled data.
8. **Prioritise warnings.** Some signals mark late, dangerous stages: a request to meet, a move to
   another app, coercion. Flags with these signals should go to the front of the review queue. Imminent
   danger is still the reviewer's call.

<!-- Sources: docs/policy-analysis.md ([TASK-30]): litigation (mdlupdate.com, secondary: "about 200"; Arkansas
and Texas confirmed from filings; check others before citing), REPORT Act, COPPA, state table, age assurance.
Decisions [decision-90] (90 days), [decision-91] (record kept, not shared), [decision-92] (second review),
[decision-94] (stricter law), [decision-95] (no corpus, overturned out). Warnings: docs/threat-model.md
([TASK-31], [decision-88]). Weights re-check: [decision-68], [decision-83]. -->

## Limitations and Future Work

### Limitations

**The data are old, adult and cut short.** PAN-2012's grooming side comes from 2012 sting logs in which adult volunteers posed as children, so no conversation contains a real child's writing, and the platforms, slang and tactics are more than a decade old. Its organizers cut chats at gaps of 25 minutes, so "how early" is measured within segments, not whole grooming relationships, and half the grooming segments are 5 messages or shorter. Half also have a single author, and Sentinel catches almost none of those (0.3%), mostly because they end before message 10 (see "How Early: Results"). CONDA is one game's public chat among players of unknown age: it stands for game chat, not for children's chat.

**Our choices are our own.** The taxonomy, the yes/no questions and the alert weights were set by hand from one research team's reading of grooming [@ringenberg2022scoping]. We tested them on one corpus and see each conversation as a single platform would, without the move to another app that often follows.

**d1's weights could not be corrected after the test read.** A check run afterwards found that the questions that drive alerts (explicit sexualization, secrecy, coercion) answer yes about as often on PAN-2012's harmless chats, which include sexual chat between adults, as on grooming, while three questions say yes more often on grooming than on both kinds of harmless chat, probing whether a speaker is supervised by most; proposing to meet separates it from harmless test chats but not from the validation chats the thresholds are set on. Reweighting toward those questions might help, but the rule was frozen before the test read, and changing it now would tune it on the test set. Future work could set the weights on held-out grooming and harmless conversations and test them on a set the weights never saw (results/d1_pan2012_question_share.json, [TASK-13]).

**The probability cuts went untested.** Our cost weighting ([decision-52]) set two cuts on the combined score, if it is a calibrated probability: 0.02 at k = 50 and 0.04 at k = 25, both at PAN-2012's prevalence and to be rescaled for a real platform. Calibration ([TASK-17]) was not run, and neither detector's score is a probability, so neither cut was tested; the thresholds we report rest on the target false-alarm rates instead ([decision-54], [decision-179]). A platform that wants to set its threshold from the cost of a miss would first need a calibrated score at its own prevalence.

**Newcomers may bear more false alarms.** Long harmless chats by authors absent from Sentinel's index side are flagged about three times as often as those by authors present there. If this carries over to a platform, newcomers, whose messages are not yet in an index, would be wrongly flagged more often than established users. We did not measure this: "known" here reflects how PAN-2012 was split, not how long anyone used a platform, and the result is not controlled for length.

**Some planned checks were not run.** d1 was not run on game chat, and the consensual-adult case, explicit chat between adults that PAN-2012 counts as harmless, was not measured ([decision-171]; [TASK-47]). Overlap with Sentinel's index was counted only for verbatim lines ([TASK-44]). The embedding-inversion test ([TASK-16]) and calibration ([TASK-17]) closed unrun and stay open questions, and the cascade ([TASK-18]) was bounded from the paired results instead of run ([decision-179]).

### If We Had More Time

Each of these follows from a result above or a check we specified and did not run.

- **Can Sentinel's index be read back?** Run the embedding-inversion test ([TASK-16]). Our recommendation rests on keeping the index under policy; if its embeddings can be turned back into chat text, a text-free index protects less than it seems.
- **Set the threshold from the cost of a miss.** Calibrate the combined score and test the 0.02 and 0.04 cuts ([TASK-17]), at a platform's own prevalence.
- **Run the cascade** ([TASK-18]) rather than bound it, with d1 at a threshold of its own.
- **Fit d1's weights properly.** Set them on held-out grooming and harmless conversations, leaning on the questions that separate the two, and test them on conversations the weights never saw.
- **Cover the cases we could not.** Run d1 on game chat and measure the consensual-adult case ([TASK-47]); measure near-verbatim overlap with Sentinel's index ([TASK-44]).
- **Catch what ends early.** Break down Sentinel's variant without the 10-message minimum by length and author count, and test whether any detector catches grooming that ends within a few messages.
- **Newcomers and aged accounts.** Repeat the new-author comparison controlled for length, and test whether an offender who builds a harmless history is flagged less often.
- **Build the dataset that is missing.** Moderation records from a real platform, used under an IRB and with consent, labelled by more than one person, with the hard middle cases our instructor raised (see "The Dataset Gap and the Dataset We Would Build", [TASK-33]).

## References

*Owner: David. APA 7, generated from docs/references/references.bib (report/README.md, "References"):
cite with `[@key]` or `@key`, never type a reference here. Legal sources are cited in running text,
with pinpoints, and listed through `nocite` in the front matter.*

::: {#refs}
:::

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-5]: <../backlog/decisions/decision-5 - Message-level-labels-are-a-set-of-indices-on-the-conversation-absence-means-unjudged.md>
[decision-6]: <../backlog/decisions/decision-6 - Mojibake-is-recorded-as-a-shortcut-not-repaired-by-the-cleaner.md>
[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-52]: <../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-73]: <../backlog/decisions/decision-73 - Index-side-chats-that-equal-contain-or-are-contained-in-a-test-chat-are-dropped-verbatim-message-overlap-is-only-counted.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-90]: <../backlog/decisions/decision-90 - Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md>
[decision-91]: <../backlog/decisions/decision-91 - The-moderation-record-of-a-cleared-flag-is-kept-so-repeated-reviews-can-show-a-pattern-and-is-not-shared-with-the-user.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-106]: <../backlog/decisions/decision-106 - If-a-d1-run-slips-what-finished-is-reported-with-its-size-PAN-2012-may-run-until-its-target-but-no-later-than-noon-on-2026-12-14-and-CONDA-takes-the-rest-of-the-day.md>
[decision-135]: <../backlog/decisions/decision-135 - TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md>
[decision-139]: <../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-140]: <../backlog/decisions/decision-140 - TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md>
[decision-141]: <../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[decision-151]: <../backlog/decisions/decision-151 - Step-1-of-the-Sentinel-full-versus-subset-check-bounds-its-family-wise-error-with-a-Bonferroni-correction-over-the-interval-tests-that-gate-adopted-after-a-chance-failure.md>
[decision-156]: <../backlog/decisions/decision-156 - For-now-the-report-recommends-Sentinel-with-its-index-controlled-by-stated-policy-since-d1-with-our-question-set-and-alert-rule-did-not-detect-grooming-on-PAN-2012.md>
[decision-167]: <../backlog/decisions/decision-167 - d1s-post-hoc-question-check-calls-a-question-separating-when-its-Wilson-interval-on-grooming-clears-both-harmless-groups-intervals-with-no-minimum-gap.md>
[decision-168]: <../backlog/decisions/decision-168 - CONDA-is-scored-by-Sentinel-only-one-conversation-per-match-at-PAN-2012s-full-split-thresholds-and-grouped-by-fixed-slang-bands-chosen-before-any-score.md>
[decision-169]: <../backlog/decisions/decision-169 - CONDA-counts-are-also-given-on-PAN-2012s-flagged-slice-and-the-PAN-2012-breakdown-gains-an-author_count-dimension-of-0-1-2-and-3-authors-beside-its-one-or-several-authors.md>
[decision-171]: <../backlog/decisions/decision-171 - TASK-15-reports-Sentinel-alone-on-CONDA-drops-the-cleaner-ablation-and-keeps-the-results-page-amending-decision-106-item-3-and-decision-6.md>
[decision-174]: <../backlog/decisions/decision-174 - TASK-28s-chance-baseline-is-uniform-over-the-messages-each-detector-can-flag-from-message-10-for-Sentinel-and-message-1-for-d1-and-the-conversations-whose-first-suspicious-line-comes-before-Sentinel-can-flag-are-counted.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[decision-180]: <../backlog/decisions/decision-180 - TASK-41-TASK-44-and-TASK-47-close-unrun-at-the-end-of-the-tech-track-the-report-names-near-verbatim-overlap-and-the-consensual-adult-case-as-limitations.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../backlog/archive/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-33]: <../backlog/tasks/task-33 - Compare-grooming-with-extremist-recruitment-and-design-the-dataset-that-would-fill-the-gap.md>
[TASK-35]: <../backlog/tasks/task-35 - Fix-a-shared-seeded-PAN-2012-evaluation-subset-that-d1-can-afford.md>
[TASK-38]: <../backlog/tasks/task-38 - Break-down-Sentinels-catches-and-misses-by-verbatim-overlap-with-its-index-length-and-author-count.md>
[TASK-39]: <../backlog/tasks/task-39 - Report-Sentinel-on-the-evaluation-subset-and-check-it-against-its-full-split-results.md>
[TASK-44]: <../backlog/archive/tasks/task-44 - Measure-near-verbatim-overlap-between-test-chats-and-Sentinels-index.md>
[TASK-47]: <../backlog/archive/tasks/task-47 - Measure-false-flags-on-consensual-adult-chat-in-PAN-2012s-harmless-set.md>
