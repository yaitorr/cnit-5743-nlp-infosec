---
author: "David Baughman & Yaisiel Torres-Vazquez"
date: |
  Department of Computer and Information Technology, Purdue University

  CNIT 57400: Information Security and Privacy in the Age of AI

  Dr. Julia Rayz

  [due date]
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
  review, in August 2025 (Koneru & Vonck, 2025).
- *Litigation.* About 200 suits against Roblox are centralised in a federal multidistrict litigation,
  and several states have sued separately.
- *Age checks.* Since January 2026, Roblox has required an age check to use chat (TechCrunch, 2026).

So detection is in demand, a real system can be studied, and the rules about who may talk to children
are changing.

**What we compare.** We compare two approaches:

- *Sentinel* matches new messages against stored examples of past conversations.
- *d1-omni-600M* is a small decision model that answers fixed yes/no questions about a conversation,
  without generating text (Liquid AI, 2026).

We ask how early each catches grooming, who each wrongly flags, and whether what each must collect and
keep is proportionate to the protection it gives.

We have a personal stake, as parents of young children. That makes us want detection to work, and also
makes us wary of what it costs other children's privacy. This report tries to keep both in view.

<!-- Sources: Milestone 1 ("Choosing the Application"), condensed; why-now facts from docs/policy-analysis.md
section 1 ([TASK-30]). The outline's "why game chat" source (de Santisteban & Gamez-Guadix, 2018) is left out
until its reference is checked against the brief's list. -->

## The Nature of the Data

**Intent is inferred, not stated.** In grooming, harmful intent is rarely said outright. Hovy and Yang
(2021) distinguish what is said from what is meant. Early in a grooming conversation, the two are far
apart: a single question about age or where someone lives means little alone, and intent has to be
inferred across many messages. As the conversation goes on, requests become explicit, for example to
keep a secret or to meet.

**Strategies, explicit and implicit.** We code grooming with the ten strategies of Ringenberg et al.'s
(2022) scoping review:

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

**Stages, and how early is early.** McGhee et al. (2011) describe three stages:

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

We compare two detectors that share a goal but take very different approaches. Roblox's Sentinel works by similarity. It embeds each new message and compares it with two indexes: one of messages from known grooming conversations and one of ordinary chat. It turns the comparison into a per-message log ratio, which it clips so that weak evidence counts as zero, and then scores the conversation by how skewed those message scores are (Koneru & Vonck, 2025). Skewness needs at least 10 messages, so Sentinel cannot flag anything earlier. We built Sentinel's index from PAN-2012's training split, keeping out a validation set and any training conversation of 6 or more messages that repeats, contains or sits inside a test conversation.

d1-omni-600M is a 600-million-parameter decision model. It answers fixed yes/no questions with calibrated probabilities instead of generating text (Liquid AI, 2026). d1 reads the whole conversation so far at every message.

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
| Explicit sexualization, secrecy and coercion, the forms that should be able to raise an alert alone | 1.0 |
| Trust, enticements, isolation, and the implicit forms of risk assessment, sexualization, secrecy and coercion | 0.3 |
| Media progression and meeting, which are common in harmless chat between players | 0.1 |
| Direct questions about age or location; deception | 0 |

Deception carries no weight because a small model is unlikely to judge it reliably, but its answer is
shown to the reviewer. Without evidence that a participant is a minor, every term counts at 60% of its
weight. A conversation is flagged when the score crosses a threshold set on validation data, at the
same false-alarm targets as Sentinel.

We set the weights by hand from the taxonomy before seeing any result. PAN-2012's victims are adult
decoys, so weights fitted to it would learn how decoys behave, not how children do. Three ablations test
the hand-set choices: giving direct age and location questions some weight, dropping the age discount,
and raising media progression to 0.3 for age-banded platforms. d1 was not run on PAN-2012 by the report
deadline, so the rule's results are not measured.

<!-- Sources: question set [TASK-12] (decisions [decision-60], [decision-61], [decision-62], [decision-63],
[decision-107] version 4); alert rule docs/alert-rule.md ([TASK-25]; [decision-26], [decision-27], [decision-65],
[decision-66], [decision-68], [decision-69], [decision-83]); not run: [TASK-13]. -->

In Milestone 2 we predicted where each approach would do well and where it would fall short. The experiment tests three of those predictions:

1. **Resemblance is not intent.** Sentinel measures how much a conversation looks like past cases, not what the speaker is trying to do. So it should catch grooming that reuses familiar language and miss tactics that look like nothing in its index.
2. **Surface cues produce false positives.** Earlier detectors flagged every grooming conversation but reached precision of only 0.035 to 0.176 (An et al., 2025 **🟡 a or b: the NAACL turn-level paper**; Bihani, 2025). Our question is which harmless conversations each detector flags, and whether game chat makes this worse.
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

*Owner: Yai.* **🟡 Add David's outline point: PAN-2012's labels came from a single expert, against CONDA's κ = .785.** *Sources: [decision-47] (PANC), [decision-72] (author split), [decision-73] and [decision-81] (leakage), [TASK-15] (encoding check).*

#### Datasets Used

All detection results use the PAN-2012 Sexual Predator Identification corpus (Inches & Crestani, 2012). Its training split holds 66,927 conversations, 2,016 of them grooming (3.0%). Its test split holds 155,128 conversations, 3,737 of them grooming (2.4%). The bias analysis adds CONDA, about 45,000 utterances of Dota 2 game chat (Weld et al., 2021). CONDA contains no grooming, so it is used only to measure false alarms on gamer language.

PAN-2012's grooming conversations come from Perverted-Justice, whose volunteers posed as children online, so every "victim" is an adult decoy. Sting conversations are a poor stand-in for real victims': Ringenberg et al. (2021) compared the two and found significant differences. **🟡 Only the abstract of Ringenberg et al. (2021) has been read; read the paper before saying more.**

In Milestone 3 we planned to measure early detection on PANC, the benchmark of Vogt et al. (2021). PANC pairs ChatCoder2's full-length grooming chats with PAN-2012's harmless ones. ChatCoder2 is released only on request, and we never received access, so PANC could not be built. We therefore ran every detection experiment on PAN-2012 alone. That changes three things. First, PAN-2012's organizers cut chats wherever a gap passed 25 minutes, so "how early" is measured within these segments, not within whole grooming relationships, and our latency scores are not comparable with Vogt et al.'s. Second, we report a second slice, conversations with at least 6 messages and at least two authors, which is closer to the filtered datasets in the literature. Third, ChatCoder2's grooming-phase labels are unavailable, so the check on whether first flags land on suspicious content uses PAN-2012's own labels of suspicious lines instead.

#### Data Quality

Before running anything, we profiled PAN-2012 using counts only (Table 2). Five findings shape how the results should be read.

**Table 2**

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
- **Labels.** A single expert labeled the suspicious lines, and only 834 of the 3,737 test grooming conversations have one. The decoys were adult volunteers, not police officers (Inches & Crestani, 2012). Two of the 254 test predators also appear in training.

To keep test results honest, we set every threshold on held-out training conversations. 20% of training's author groups (8,995 harmless and 535 grooming conversations) form a validation set, so no author appears on both sides. Index conversations of 6 or more messages that duplicate, contain or sit inside a test conversation are dropped: 64 harmless and 1 grooming. Shorter ones that exactly repeat a test conversation are counted but kept (2,858), since a short exchange such as a greeting recurs by chance. Test is used only for this drop, never to tune ([carve-out and leakage counts](../results/sentinel_pan2012_sweep.json); [subset counts](../results/pan2012_eval_subset_counts.json)). Figure 1 shows where each conversation goes.

**Figure 1**

*Where Each PAN-2012 Conversation Goes: Build, Tune, Measure*

*Insert [`data-flow`](diagrams/data-flow.svg) here, at full page width.* The subset's sizes in Figure 1 are the planned ones. **🔴 Update them to what [TASK-13]'s run realized.**

### Experiment

*Owner: Yai. The d1 question set and alert rule paragraphs are David's.* *Sources: [decision-53] (early), [TASK-38] (validation holds newcomers), [TASK-35] (d1's cost), [decision-77] and [decision-78] (subset), [TASK-39] (subset check).*

For each conversation we feed a detector one message at a time and record the first message at which its score crosses a threshold. Each threshold is fixed on the validation set's harmless conversations for a target false-positive rate (5% preferred, 1% alongside). It is chosen before test results are seen and then applied unchanged to test. Because no validation author has a conversation on the index side, a target met on validation is a target for newcomers. We call a catch "early" if it comes within 15 messages, and we report latency-weighted F1 (Vogt et al., 2021), which discounts a catch the later it comes, with half credit at message 15 (and at message 90, Vogt et al.'s anchor, for comparison). Rates carry 95% Wilson intervals.

d1 costs far more to run than Sentinel: about 1,700 machine-hours for the full test split. We therefore compare the two detectors on a fixed random subset: every test grooming conversation plus up to 7,300 harmless test and 7,300 harmless validation conversations, each read up to its 50th message, with both thresholds set on the same harmless validation conversations. Sentinel is also reported on the whole test split, and a three-step check shows how representative the subset is.

**Figure 2**

*Reading a Conversation Message by Message*

*Insert [`protocol`](diagrams/protocol.svg) here, at full page width.* The top panel is the credit latency-weighted F1 gives one catch at each message, half at message 15; the metric's speed factor is the median of this credit over all catches. The lanes show which messages each detector scores: Sentinel's skewness from message 10, and d1 up to message 50 on the shared subset.

### How Early: Results

*Owner: Yai. Sources: [decision-140] (reweighting), [decision-141] (known authors), [decision-135] and [decision-139] (verbatim overlap).*

#### Sentinel on the Full Test Split

At the 5% target, Sentinel catches 29.2% of grooming conversations (1,093 of 3,737; 95% CI 27.8–30.7%) and flags 2.7% of harmless ones (4,101 of 151,391). Only 10.5% of grooming conversations are caught by message 15, and half of the catches come by message 22. Latency-weighted F1 is 0.079 with half credit at message 15 (0.213 at message 90). At the 1% target, recall drops to 11.4% (427 conversations) with 0.8% false alarms, but nearly all of these catches are early: 378 of the 427 come by message 15, and half by message 10. A stricter threshold keeps mostly the conversations whose opening already looks like known grooming. Figure 3 shows how the catches build up message by message.

**Figure 3**

*How Early Each Detector Catches Grooming*

*Insert [`sentinel-how-early`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-how-early.svg) here.* **🔴 After [TASK-13]: add d1's lines (share of grooming, top, and harmless, bottom, flagged by each message, at the 5% and 1% targets, with Sentinel's no-minimum variant; grey lines at messages 10 and 15).**

Two checks rule out easy explanations. First, the 10-message minimum is not what holds recall down. A variant with no minimum (the mean of each conversation's three highest message scores) catches about the same share at 5% (30.9%) and is not much earlier (12.1% by message 15). Second, the low recall is largely a matter of length. On conversations with at least 6 messages and two authors, the same threshold catches 63.0% of grooming (1,088 of 1,727), but it also flags 10.8% of harmless conversations.

Thresholds did not carry over evenly from validation to test. Most harmless validation conversations (about 97%) score exactly zero, so the 5% and 10% targets end up sharing one threshold just above zero, which flags only 3.1% on validation. On the longer slice, the same threshold flags 18.0% of harmless validation conversations but 10.8% of harmless test ones. Length does not explain this gap: reweighting test to validation's mix of lengths closes only 1% of it. Authorship does. No validation author has a conversation on the index side, by construction. Long harmless test conversations whose authors also have none are flagged at 17.2%, close to validation's rate; those by an author who does are flagged at 5.6% (Figure 4). This is an association, not controlled for length, and "known" reflects how PAN-2012 was split, not how long anyone used a platform. We report these gaps rather than re-tuning on test.

**Figure 4**

*Long Harmless Conversations Sentinel Flags: Validation, and Test by Whether an Author Appears on Its Index Side*

*Insert [`sentinel-false-alarms-by-author`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author.svg) here.* Conversations with at least 6 messages and two authors, at the 5% target. Bars are 95% Wilson intervals.

**🔴 d1, and Sentinel against d1 on the subset ([TASK-13], [TASK-39], [TASK-37]): recall, false alarms, share caught by message 15, latency-weighted F1 at both targets; the paired test (McNemar) for the difference; one sentence on the full-versus-subset check.**

#### What Sentinel's Catches Rest On

Our first prediction was that Sentinel would catch grooming that reuses familiar language and miss tactics that look like nothing in its index. To test it, we split grooming test conversations by whether any of their messages appears word for word on the index's grooming side and not on its harmless side. At the 5% target, Sentinel catches 69.8% of grooming conversations that contain such a line (796 of 1,141) and 20.8% of those whose shared lines all also appear on the harmless side (296 of 1,422). Of all its catches, 27.2% (297 of 1,093) contain no such line.

Length confounds this, so the comparison that counts is within the lengths Sentinel can flag. There, recall without such a line is lower in both bands: 29.0% against 51.3% for 10 to 49 messages, and 68.6% against 83.7% for 50 or more (Figure 5). Neither rate falls inside the other's 95% interval, so by the rule we fixed before the run, recall does not hold up without verbatim overlap. Harmless conversations are affected the same way: 43.8% of those with such a line are flagged (755 of 1,724), against 2.7% overall.

**Figure 5**

*Grooming Sentinel Catches by Length, With and Without a Line Found Word for Word Only on Its Index's Grooming Side*

*Insert [`sentinel-recall-by-overlap`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.svg) here.* The lengths Sentinel can flag, at the 5% target.

The finding supports "Sentinel leans on repeated lines", not "Sentinel misses unseen tactics". A verbatim line is not a tactic, it may come after Sentinel's first flag, and exact matching misses near-verbatim lines that the embeddings treat alike, so this understates how much Sentinel recalls rather than recognizes.

#### Do First Flags Land on Suspicious Messages?

**🔴 [TASK-28]: of the grooming conversations each detector catches, the share first flagged at or after the first labeled suspicious line. Only the 834 test conversations with such a line count; the other 2,903 are reported separately. The first labeled line marks where content judged suspicious starts, not where grooming starts.**

### What a Review Threshold Costs

A detector decides nothing on its own. It chooses which conversations a person reads. Its threshold
therefore sets three costs at once: how many conversations reviewers read, how many cases of grooming
go unseen, and how many people's private chats are read for nothing.

**What we fixed before any result.** We set these values before running anything:

- **Review budget.** A platform can plausibly absorb 10 to 50 first reviews per 1,000 conversations. We
  use 25 as the working value. The range rests on published accounts of moderator workload and of
  Roblox's moderation scale (Barrett, 2020; Roblox Corporation, 2025a), and on an assumed 5 to 7 minutes per review.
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

Table 1 gives Sentinel's costs at each operating point we ran.

*Table 1. Sentinel on the PAN-2012 test split (155,128 conversations, 3,737 of them grooming).*

| Target false-alarm rate | Grooming caught | Grooming missed | First reviews per 1,000 conversations, where grooming is rare | Grooming caught by message 15 |
|---|---|---|---|---|
| 1% | 11.4% | 88.6% | about 8 | 10.1% |
| 2.5% | 24.3% | 75.7% | about 21 | 10.5% |
| 5% (preferred) | 29.2% | 70.8% | about 27 | 10.5% |

*Note.* The 10% target chose the same threshold as 5%. At that threshold Sentinel already flags every
conversation it gives a score above zero, so no lower threshold exists. "Where grooming is rare" counts
false alarms only, the limit as grooming becomes rare. Each figure is from the committed results of the
Sentinel run (see "How Early: Results").

Three things follow.

1. **The preferred target slightly overruns the budget.** At the 5% target, Sentinel costs about 27
   first reviews per 1,000 conversations. That is just over the working value of 25, but well inside the
   plausible range (95% CI 26.3 to 27.9). It still misses 70.8% of grooming conversations. The 2.5% target fits the budget at
   about 21 reviews and catches 24.3%. Within the range, then, the choice is this: about 6 more false
   alarms per 1,000 conversations buys about 5 more catches per 100 grooming conversations (figure
   `sentinel-review-cost`).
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

**Not measured.** d1 was not run on PAN-2012 by the report deadline, so its curve is missing from the
same axes. Two other analyses were not run either: calibrating the combined score to a probability, and
a cascade with Sentinel as a first screen (see "Limitations and Future Work").

<!-- Sources: budget [decision-57], k [decision-52], targets [decision-54], early = message 15 [decision-53],
second review [decision-92], review time [TASK-22] (docs/review-burden.md). Table 1 and the "caught by message
15" column: results/sentinel_pan2012_sweep.json, clipped skewness, full split, p_anchor 15; the "rare" column is
1,000 x test false-alarm rate (figure sentinel-review-cost). Median 5 messages: results/pan2012_structure.json.
Point 3 is Claude's arithmetic on the sweep (Delta FPR 0.0058, Delta recall 0.049 between 2.5% and 5%), using
the equation in docs/review-burden.md: kept by David 2026-12-14, values provisional. Pending: [TASK-13], [TASK-17],
[TASK-18]. -->

**Figure 6**

*Grooming Caught Against First Reviews per 1,000 Conversations Where Grooming Is Rare*

*Insert [`sentinel-review-cost`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.svg) here.* **🔴 After [TASK-13]: add d1's curve, and give d1's point on it here.**

### Bias and Subjectivity: Who Is Wrongly Flagged

*Rates ([TASK-15]): Yai. Figure: `sentinel-false-alarms-by-author`.*

Our bias question is who each detector wrongly flags. PAN-2012's harmless set already includes a hard case, consensual sexual chat between adults, and CONDA adds game chat with trash talk and slang.

What we can already say about Sentinel is that its false alarms concentrate on longer conversations. Its threshold is chosen on all harmless validation conversations, most of them short and scoring zero. As a result, a harmless chat with at least 6 messages and two authors is flagged about four times as often as the average harmless chat (10.8% against 2.7% on test). Whoever chats at length is wrongly flagged more often, whatever they talk about. Among long harmless test conversations, those whose authors appear nowhere on the index side are flagged about three times as often as those whose authors do (17.2% against 5.6%; Figure 4). This is a diagnostic of how thresholds carry over rather than a measured bias, since "known" comes from how PAN-2012 was split.

**🔴 [TASK-15]: false-positive rates for each detector on PAN-2012's harmless conversations and on CONDA, at the operating threshold; slang-heavy versus standard chat (CONDA's slang labels, grouping method stated); rates by chat length and by author count (one, two, three or more); for d1, whether its game exclusions (q02, q08, q12, q14) cut false alarms on game chat without missing grooming in a game context.**

**🔵 Fallback if CONDA is not scored in time: say so plainly ("not measured"), keep the PAN-2012 length and author-count breakdown, and move the CONDA design to Limitations.**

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
- Conversations by the same author tend to be flagged or cleared together, so the intervals are somewhat
  too narrow.

The reverse reading is a hypothesis we did not test. An offender who first builds a harmless history on
the platform, and so "ages" an account, might then be flagged less often.

**What we could not measure.** The analysis of false alarms on harmless chat, and its
interpretation, did not run before the deadline. Three questions in this section are therefore
not measured:

- the false-alarm rate on game chat (CONDA);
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
encode one view of that line (Bihani, 2025; Song et al., 2025). So a detector that matched our labels
perfectly would match these judgments, not the truth.

<!-- Sources: [TASK-38] (results/sentinel_pan2012_breakdown.json: test flaggable negatives, shares_index_author
no 2,928/17,029 = 17.2%, yes 1,152/20,642 = 5.6%; full 2.8% vs 2.4%), validation = new authors [decision-72],
known-author rule [decision-141], interval caveat [TASK-37]. Not measured: [TASK-15], [TASK-23]. Subjectivity:
docs/trustworthy-computing.md ([TASK-32]). Song et al. (2025) is cited from the brief's list; check the entry. -->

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

**Recommendation: privacy first.** A platform should prefer a design that keeps no store of children's
abuse conversations, which today means d1, and accept any gap in detection as the price of not keeping
one. We make this recommendation without d1's detection results, which did not arrive by the deadline,
so the size of that gap is not measured. Sentinel-style matching still has a place in research, on decoy
or consented data such as PAN-2012, but not as a production index of real victims' conversations. A
platform that uses it anyway should at least save its index without text, rebuild it on the 90-day
schedule with overturned cases removed, and never show reviewers other people's conversations.

<!-- Sources: [TASK-29] (docs/index-retention.md: corpus.json, neighbours' text, ~530,000 messages, d1 inputs),
[decision-131] (neighbour text is a privacy finding), [decision-133] (inputs differ in kind), [decision-90]
(90-day deletion incl. indexes), [decision-95] (prefer no example corpus; overturned cases out of training),
COPPA reading from docs/policy-analysis.md section 3, legal status from the TASK-24 outline (checked 2026-12-09).
[TASK-24] itself is To Do: this section is its draft. Pending: [TASK-13], [TASK-16]. Recommendation B (privacy first): [decision-149]. -->

### The Dataset Gap and the Dataset We Would Build

We measure on sexual grooming because labelled data exists for it. The brief also asks about extremist
recruitment of children in game chat, where no labelled data exists. This section compares the two harms,
designs the dataset that would make testing possible, and says what each detector would need. We built
none of it. Our focus remains identifying grooming risk. Extremism is one example of a harm the same workflow
could reach (a detector that flags, a person who reviews, and rules for what is kept); other illegal
activity aimed at children is another.

**Where the two harms meet.** Three signals are shared, and each maps to a strategy in our taxonomy
(Ringenberg et al., 2022):

- *Building trust.* Recruiters build bonds through playing together, and the children in Koehler et
  al.'s (2023) cases described them as friendships.
- *Secrecy.* This differs between the two harms. A groomer asks the child to keep a secret. A recruiter
  may not need to, because the private, invite-only server keeps the group out of view.
- *Moving to another platform.* This is the best-documented step. It typically runs from Roblox or
  Minecraft to Discord, Telegram or Snapchat (GNET, 2025).

**Where they part.** Four signals have no counterpart in the grooming taxonomy:

- grievance and us-versus-them framing;
- ironic memes and edgy humour as the way in (Schlegel, 2021);
- gamified violence, such as recreations of real attacks;
- the 764 and "Com" networks, which combine sextortion, coerced self-harm and abuse material with
  terrorist-style violence (Argentino & Lindsay, 2026).

For the 764 overlap, a grooming detector is already the right tool. Outside it, recruitment usually has
no sexual content and may need no request for secrecy. A grooming detector would then flag it only
through a threat or an accumulation of weaker signals, so it should not be expected to catch recruitment
early.

**Why this also answers the data problem.** Dr. Rayz's Milestone 3 feedback named data as the main
challenge, and our results bear that out: PAN-2012's victims are adult decoys, whose writing never
represented children's (Ringenberg et al., 2021). The same protocol would also yield grooming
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
mapped to a characteristic of trustworthy AI in the NIST AI Risk Management Framework (National Institute
of Standards and Technology [NIST], 2023). Table 2 summarises the findings. A cell that waited on a result
that did not arrive by the deadline reads "not measured". Taxonomies written for language models divide
the same ground more finely. Liu et al. (2024) list seven categories, among them reliability, fairness,
explainability and robustness. Two of their subcategories match our results directly. *Disparate
performance* across groups of users is what the new-author result shows (see "Bias and Subjectivity").
*Distribution shift* is the gap between PAN-2012's chats from around 2012 and today's age-gated platforms.
d1 is itself a small language model, so their reliability concerns, miscalibrated confidence among
them, apply to its answers.

*Table 2. Five properties across the two detectors and the review process.*

| Property (NIST AI RMF) | Sentinel | d1 | Review process |
|---|---|---|---|
| Transparency (accountable and transparent; explainable and interpretable) | Gives a similarity score. It cannot say which warning sign it saw. Explaining a score means showing other people's stored conversations. | Gives a probability for each named question, so a reviewer sees which signals scored high, though not why. | The reviewer sees which signals fired. The decision and its reason are recorded. |
| Accountability (accountable and transparent) | Decides nothing. Every flag goes to a person. | Same. | Every flag is reviewed. A second, independent review comes before any report. The moderation record is kept. |
| Fairness (fair, with harmful bias managed) | Harmless chats by authors new to the index are flagged far more often (see "Bias and Subjectivity"). Game chat: not measured. | Not measured. | Reviewers carry the false-alarm cost. Reviewer bias: not measured. |
| Privacy (privacy-enhanced) | A saved index keeps every stored message in plaintext, and by default exposes it to reviewers (see "Privacy: What Each Design Keeps"). | Keeps nothing, but needs the conversation's text so far on every call. | Deletion dates on every stored chat (see "Policy Recommendations"). |
| Robustness (valid and reliable; secure and resilient) | Catches 29.2% of grooming at the preferred target, about one in ten by message 15 (see "What a Review Threshold Costs"). Evasion not tested. | Not measured. Runs its own code when loaded; we read it before use and pinned it. | A second review guards against one reviewer's mistake. Agreement between reviewers: not measured. |

**Explanations a reviewer can trust.** An explanation is *faithful* when it reflects how the model
actually reached its output, and *plausible* when it merely convinces a person. The two often come
apart, and an explanation that is plausible but unfaithful leads users to trust a model more than they
should (Lyu et al., 2024).

- *Sentinel.* Its nearest stored examples are a similarity-based explanation. Such explanations show
  which examples lie close to the case, but not how the model reasons. They also depend on what the
  stored data happens to contain (Lyu et al., 2024).
- *d1.* d1 is closer to a self-explanatory model: the alert score is computed from its answers by our
  own published rule, so that step is faithful by construction. Whether each answer reflects what is in
  the conversation is a question of accuracy, which the d1 run would have measured.
- *Neither meets the higher bar.* Lenat and Marcus (2023) set that bar for trustworthy AI: it can
  recount its line of reasoning, with the source of each step known. They note that language models are
  trained to be plausible, not necessarily correct. Our design therefore puts that bar on the people.
  The reviewer records the decision and its reason, and a report says which messages the reviewer
  relied on (see "Innocent Until Proven Guilty").

**Sources of bias.** We distinguish four:

- *Data bias.* PAN-2012's grooming chats are stings with adult decoys, from one group, around 2012, in
  English. Decoys are more compliant than real children, and coercion is under-represented (Bihani, 2025).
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
new-author result: [TASK-38]. Not measured: [TASK-13], [TASK-15], [TASK-23]. -->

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
- *The platform's response.* Roblox open-sourced Sentinel in August 2025 (Koneru & Vonck, 2025). Since January
  2026 it has required an age check to use chat (TechCrunch, 2026).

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
6. **Prefer detectors that keep no store of children's conversations** (see "Privacy: What Each Design Keeps").
   - If an index is used, save it without its text.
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

*Owner: both. Cover:*

- *2012 data and adult decoys. No real children's writing.*
- *Segments, not whole chats. Single-author chats.*
- *Hand-set weights. One platform's view.*
- *Say what happened to [TASK-16] (inversion), [TASK-17] (calibration) and [TASK-18] (cascade).*

**🔵 Yai's point for this section, to merge in:** newcomers may bear more false alarms. Long harmless chats by authors absent from Sentinel's index side are flagged about three times as often as those by authors present there. If this carries over to a platform, newcomers, whose messages are not yet in an index, would be wrongly flagged more often than established users. We did not measure this: "known" here reflects how PAN-2012 was split, not how long anyone used a platform, and the result is not controlled for length.

## References

*Owner: David. APA 7. One alphabetical list; the two An et al. (2025) papers are labelled 2025a and 2025b once both are cited.*

An, J., Ryu, S., Do, H., Kim, Y., Ok, J., & Lee, G. (2025). Revisiting early detection of sexual predators via turn-level optimization. In *Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers)* (pp. 4713–4724). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.naacl-long.241

Argentino, M.-A., & Lindsay, A. (2026). Remotely coerced violence: 764, the Com network and the
hybridization of threats. *CTC Sentinel, 19*(6).
https://ctc.westpoint.edu/remotely-coerced-violence-764-the-com-network-and-the-hybridization-of-threats/

Barrett, P. M. (2020). *Who moderates the social media giants? A call to end outsourcing*. NYU Stern Center
for Business and Human Rights.

Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive discourse* [Doctoral dissertation, Purdue University]. ProQuest Dissertations and Theses Global. https://www.proquest.com/dissertations-theses/on-reasoning-capabilities-language-models/docview/3259819389/se-2

Cal. Civ. Code § 1798.100 (2024).

Children's Online Privacy Protection Rule, 16 C.F.R. pt. 312 (2025).

Global Network on Extremism and Technology. (2025, September 22). *Virtual worlds, real threats: Violent
extremist exploitation of Roblox and wider gaming ecosystems*.
https://gnet-research.org/2025/09/22/virtual-worlds-real-threats-violent-extremist-exploitation-of-roblox-and-wider-gaming-ecosystems/

Hovy, D., & Yang, D. (2021). The importance of modeling social factors of language: Theory and practice. In
*Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational
Linguistics: Human Language Technologies* (pp. 588–602). Association for Computational Linguistics.
https://doi.org/10.18653/v1/2021.naacl-main.49

Inches, G., & Crestani, F. (2012). Overview of the international sexual predator identification competition at PAN-2012. In P. Forner, J. Karlgren, & C. Womser-Hacker (Eds.), *CLEF 2012 evaluation labs and workshop – working notes papers, 17–20 September 2012, Rome, Italy* (Vol. 30). https://ceur-ws.org/Vol-1178/CLEF2012wn-PAN-InchesEt2012.pdf

Koehler, D., Fiebig, V., & Jugl, I. (2023). From gaming to hating: Extreme-right ideological indoctrination
and mobilization for violence of children on online gaming platforms. *Political Psychology, 44*(2),
419–434. https://doi.org/10.1111/pops.12855

Koneru, N., & Vonck, E. (2025, August 7). *Open sourcing Roblox Sentinel: Our approach to preemptive risk detection*. Roblox. https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection

*Lawshe v. Verizon Communications, Inc.*, No. 3:24-cv-137 (M.D. Fla. Feb. 28, 2025).

Lenat, D., & Marcus, G. (2023). *Getting from generative AI to trustworthy AI: What LLMs might learn
from Cyc* (arXiv:2308.04445). arXiv. https://doi.org/10.48550/arXiv.2308.04445

Liquid AI. (2026). *d1-omni-600M* [Model card]. Hugging Face. https://huggingface.co/LiquidAI/d1-omni-600M

Liu, Y., Yao, Y., Ton, J.-F., Zhang, X., Guo, R., Cheng, H., Klochkov, Y., Taufiq, M. F., & Li, H. (2024).
Trustworthy LLMs: A survey and guideline for evaluating large language models' alignment. In *Proceedings
of the Twelfth International Conference on Learning Representations (ICLR 2024)*.
https://arxiv.org/abs/2308.05374

Lyu, Q., Apidianaki, M., & Callison-Burch, C. (2024). Towards faithful model explanation in NLP: A
survey. *Computational Linguistics, 50*(2), 657–723. https://doi.org/10.1162/coli_a_00511

McGhee, I., Bayzick, J., Kontostathis, A., Edwards, L., McBride, A., & Jakubowski, E. (2011). Learning to
identify Internet sexual predation. *International Journal of Electronic Commerce, 15*(3), 103–122.
https://doi.org/10.2753/JEC1086-4415150305

National Institute of Standards and Technology. (2023). *Artificial intelligence risk management framework
(AI RMF 1.0)* (NIST AI 100-1). https://doi.org/10.6028/NIST.AI.100-1

Regulation (EU) 2022/2065 of the European Parliament and of the Council of 19 October 2022 on a Single
Market for Digital Services (Digital Services Act). (2022). *Official Journal of the European Union,
L 277*, 1–102.

REPORT Act, Pub. L. No. 118-59 (2024).

Ringenberg, T. R., Seigfried-Spellar, K. C., Rayz, J. M., & Rogers, M. K. (2022). A scoping review of child grooming strategies: Pre- and post-internet. *Child Abuse & Neglect*, *123*, Article 105392. https://doi.org/10.1016/j.chiabu.2021.105392

Ringenberg, T., Seigfried-Spellar, K., & Rayz, J. (2021). Implications of using internet sting corpora to approximate underage victims. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the Association for Computational Linguistics: ACL-IJCNLP 2021* (pp. 3645–3656). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.319

Roblox Corporation. (2025a, July 9). *How Roblox uses AI to moderate content on a massive scale*.
https://about.roblox.com/newsroom/2025/07/roblox-ai-moderation-massive-scale

Roblox Corporation. (2025b, August 7). *Roblox releases early warning system to help keep children safer online*. https://ir.roblox.com/news/news-details/2025/Roblox-Releases-Early-Warning-System-to-Help-Keep-Children-Safer-Online/default.aspx

Schlegel, L. (2021). *Extremists' use of gaming (adjacent) platforms: Insights regarding primary and
secondary prevention measures*. Radicalisation Awareness Network, European Commission.

Song, C., Zhang, Y., Gao, H., Yao, B., & Zhang, P. (2025). *Large language models for subjective language
understanding: A survey* (arXiv:2508.07959). arXiv. https://doi.org/10.48550/arXiv.2508.07959

TechCrunch. (2026, January 7). *Roblox now requires all users globally to complete age checks to access
chat*.

Vogt, M., Leser, U., & Akbik, A. (2021). Early detection of sexual predators in chats. In *Proceedings of the 59th Annual Meeting of the Association for Computational Linguistics and the 11th International Joint Conference on Natural Language Processing (Volume 1: Long Papers)* (pp. 4985–4999). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.acl-long.386

Weld, H., Huang, G., Lee, J., Zhang, T., Wang, K., Guo, X., Long, S., Poon, J., & Han, C. (2021). CONDA: A contextual dual-annotated dataset for in-game toxicity understanding and detection. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the Association for Computational Linguistics: ACL-IJCNLP 2021* (pp. 2406–2416). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.213

18 U.S.C. § 2256 (2024).

18 U.S.C. § 2258A (2024).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-73]: <../backlog/decisions/decision-73 - Index-side-chats-that-equal-contain-or-are-contained-in-a-test-chat-are-dropped-verbatim-message-overlap-is-only-counted.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-135]: <../backlog/decisions/decision-135 - TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md>
[decision-139]: <../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-140]: <../backlog/decisions/decision-140 - TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md>
[decision-141]: <../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../backlog/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../backlog/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-35]: <../backlog/tasks/task-35 - Fix-a-shared-seeded-PAN-2012-evaluation-subset-that-d1-can-afford.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
[TASK-38]: <../backlog/tasks/task-38 - Break-down-Sentinels-catches-and-misses-by-verbatim-overlap-with-its-index-length-and-author-count.md>
[TASK-39]: <../backlog/tasks/task-39 - Report-Sentinel-on-the-evaluation-subset-and-check-it-against-its-full-split-results.md>
