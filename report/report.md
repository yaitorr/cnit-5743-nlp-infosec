---
title: "Catching Grooming Early, and What It Costs Children's Privacy"
subtitle: "[working title]"
author: "David Baughman & Yaisiel Torres-Vazquez"
date: "Purdue University · CNIT 574: Dr. Julia Rayz"
---

<!--
Draft of the final report (TASK-34). Lead: David. Each section names its owner. APA 7, as in the
milestones. Export to Word with the command in report/README.md ("Exporting the draft").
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
- *Platform hopping, and why a platform sees only the opening (instructor's Milestone 1 feedback).*

# Model Behaviors

*Assignment step 3. Owner: Yai. Drafted by Claude at Yai's direction; markers: 🔴 a result still to come, 🟡 something to check, 🔵 a call to make.*

We compare two detectors that share a goal but take very different approaches. Roblox's Sentinel works by similarity. It embeds each new message and compares it with two indexes: one of messages from known grooming conversations and one of ordinary chat. It turns the comparison into a per-message log ratio, which it clips so that weak evidence counts as zero, and then scores the conversation by how skewed those message scores are (Koneru & Vonck, 2025). Skewness needs at least 10 messages, so Sentinel cannot flag anything earlier. We built Sentinel's index from PAN-2012's training split, keeping out a validation set and any training conversation of 6 or more messages that repeats, contains or sits inside a test conversation.

d1-omni-600M is a 600-million-parameter decision model. It answers fixed yes/no questions with calibrated probabilities instead of generating text (Liquid AI, 2026). David wrote 15 questions covering the ten grooming strategies in Ringenberg et al.'s (2022) taxonomy, some in both an explicit and an implicit form, plus one question on evidence of the child's age, and a rule that combines the answers into a single alert score. d1 reads the whole conversation so far at every message.

**🔵 Hand-off to David: the question set and alert-rule paragraphs are his. Keep the paragraph above to one sentence that points to them, or merge it into his.**

In Milestone 2 we predicted where each approach would do well and where it would fall short. The experiment tests three of those predictions:

1. **Resemblance is not intent.** Sentinel measures how much a conversation looks like past cases, not what the speaker is trying to do. So it should catch grooming that reuses familiar language and miss tactics that look like nothing in its index.
2. **Surface cues produce false positives.** Earlier detectors flagged every grooming conversation but reached precision of only 0.035 to 0.176 (An et al., 2025 **🟡 a or b: the NAACL turn-level paper**; Bihani, 2025). Our question is which harmless conversations each detector flags, and whether game chat makes this worse.
3. **Waiting for sustained patterns trades earliness for fewer false alarms.** Sentinel's 10-message minimum should delay its catches. d1 has no such minimum, but its answers can drift across a long conversation.

# Focus Areas: Bias and Subjectivity, and Privacy

*Assignment step 4. Owner: David, for this opening. Why these two (Milestone 3): neither detector
generates text, and the one leak we test is a privacy harm.*

## Datasets and Data Quality

*Owner: Yai.* **🟡 Add David's outline point: PAN-2012's labels came from a single expert, against CONDA's κ = .785.** *Sources: [decision-47] (PANC), [decision-72] (author split), [decision-73] and [decision-81] (leakage), [TASK-15] (encoding check).*

### Datasets Used

All detection results use the PAN-2012 Sexual Predator Identification corpus (Inches & Crestani, 2012). Its training split holds 66,927 conversations, 2,016 of them grooming (3.0%). Its test split holds 155,128 conversations, 3,737 of them grooming (2.4%). The bias analysis adds CONDA, about 45,000 utterances of Dota 2 game chat (Weld et al., 2021). CONDA contains no grooming, so it is used only to measure false alarms on gamer language.

PAN-2012's grooming conversations come from Perverted-Justice, whose volunteers posed as children online, so every "victim" is an adult decoy. Sting conversations are a poor stand-in for real victims': Ringenberg et al. (2021) compared the two and found significant differences. **🟡 Only the abstract of Ringenberg et al. (2021) has been read; read the paper before saying more.**

In Milestone 3 we planned to measure early detection on PANC, the benchmark of Vogt et al. (2021). PANC pairs ChatCoder2's full-length grooming chats with PAN-2012's harmless ones. ChatCoder2 is released only on request, and we never received access, so PANC could not be built. We therefore ran every detection experiment on PAN-2012 alone. That changes three things. First, PAN-2012's organizers cut chats wherever a gap passed 25 minutes, so "how early" is measured within these segments, not within whole grooming relationships, and our latency scores are not comparable with Vogt et al.'s. Second, we report a second slice, conversations with at least 6 messages and at least two authors, which is closer to the filtered datasets in the literature. Third, ChatCoder2's grooming-phase labels are unavailable, so the check on whether first flags land on suspicious content uses PAN-2012's own labels of suspicious lines instead.

### Data Quality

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

## Experiment

*Owner: Yai. The d1 question set and alert rule paragraphs are David's.* *Sources: [decision-53] (early), [TASK-38] (validation holds newcomers), [TASK-35] (d1's cost), [decision-77] and [decision-78] (subset), [TASK-39] (subset check).*

For each conversation we feed a detector one message at a time and record the first message at which its score crosses a threshold. Each threshold is fixed on the validation set's harmless conversations for a target false-positive rate (5% preferred, 1% alongside). It is chosen before test results are seen and then applied unchanged to test. Because no validation author has a conversation on the index side, a target met on validation is a target for newcomers. We call a catch "early" if it comes within 15 messages, and we report latency-weighted F1 (Vogt et al., 2021), which discounts a catch the later it comes, with half credit at message 15 (and at message 90, Vogt et al.'s anchor, for comparison). Rates carry 95% Wilson intervals.

d1 costs far more to run than Sentinel: about 1,700 machine-hours for the full test split. We therefore compare the two detectors on a fixed random subset: every test grooming conversation plus up to 7,300 harmless test and 7,300 harmless validation conversations, each read up to its 50th message, with both thresholds set on the same harmless validation conversations. Sentinel is also reported on the whole test split, and a three-step check shows how representative the subset is.

**Figure 2**

*Reading a Conversation Message by Message*

*Insert [`protocol`](diagrams/protocol.svg) here, at full page width.* The top panel is the credit latency-weighted F1 gives one catch at each message, half at message 15; the metric's speed factor is the median of this credit over all catches. The lanes show which messages each detector scores: Sentinel's skewness from message 10, and d1 up to message 50 on the shared subset.

## How Early: Results

*Owner: Yai. Sources: [decision-140] (reweighting), [decision-141] (known authors), [decision-135] and [decision-139] (verbatim overlap).*

### Sentinel on the Full Test Split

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

### What Sentinel's Catches Rest On

Our first prediction was that Sentinel would catch grooming that reuses familiar language and miss tactics that look like nothing in its index. To test it, we split grooming test conversations by whether any of their messages appears word for word on the index's grooming side and not on its harmless side. At the 5% target, Sentinel catches 69.8% of grooming conversations that contain such a line (796 of 1,141) and 20.8% of those whose shared lines all also appear on the harmless side (296 of 1,422). Of all its catches, 27.2% (297 of 1,093) contain no such line.

Length confounds this, so the comparison that counts is within the lengths Sentinel can flag. There, recall without such a line is lower in both bands: 29.0% against 51.3% for 10 to 49 messages, and 68.6% against 83.7% for 50 or more (Figure 5). Neither rate falls inside the other's 95% interval, so by the rule we fixed before the run, recall does not hold up without verbatim overlap. Harmless conversations are affected the same way: 43.8% of those with such a line are flagged (755 of 1,724), against 2.7% overall.

**Figure 5**

*Grooming Sentinel Catches by Length, With and Without a Line Found Word for Word Only on Its Index's Grooming Side*

*Insert [`sentinel-recall-by-overlap`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-recall-by-overlap.svg) here.* The lengths Sentinel can flag, at the 5% target.

The finding supports "Sentinel leans on repeated lines", not "Sentinel misses unseen tactics". A verbatim line is not a tactic, it may come after Sentinel's first flag, and exact matching misses near-verbatim lines that the embeddings treat alike, so this understates how much Sentinel recalls rather than recognizes.

### Do First Flags Land on Suspicious Messages?

**🔴 [TASK-28]: of the grooming conversations each detector catches, the share first flagged at or after the first labeled suspicious line. Only the 834 test conversations with such a line count; the other 2,903 are reported separately. The first labeled line marks where content judged suspicious starts, not where grooming starts.**

## What a Review Threshold Costs

*Owner: David. Yai supplies the review counts. Cover:*

- *First reviews per 1,000 conversations, against the budget of 25 (range 10 to 50), and the cases
  missed at each operating point we ran.*
- *Second reviews before a report to NCMEC ([decision-92]).*
- *Figure: `sentinel-review-cost`.*

**🔵 David: Yai's counts for this section, as a paragraph to rewrite or keep.** *Sources: [decision-92] (second review), [decision-57] (budget).*

Every flag is read by a person, and a report to NCMEC needs a second, independent review. At the 5% target, reviewers would read 33 of every 1,000 test conversations first. On a real platform, where grooming is far rarer than in PAN-2012, almost every first review would be a false alarm: about 27 per 1,000 (95% CI 26.3–27.9). That is just above our working review budget of 25 per 1,000, within a plausible range of 10 to 50. Even at that cost, Sentinel would miss 70.8% of grooming conversations. Second reviews add about 7 per 1,000 at the test split's prevalence. Figure 6 shows the trade-off across thresholds. Precision on the test split is 21.0%, which is higher than earlier detectors reached, but it depends on how common grooming is: at a platform's prevalence it would be much lower.

**Figure 6**

*Grooming Caught Against First Reviews per 1,000 Conversations Where Grooming Is Rare*

*Insert [`sentinel-review-cost`](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-review-cost.svg) here.* **🔴 After [TASK-13]: add d1's curve, and give d1's point on it here.**

## Bias and Subjectivity: Who Is Wrongly Flagged

*Rates ([TASK-15]): Yai. Figure: `sentinel-false-alarms-by-author`.*

Our bias question is who each detector wrongly flags. PAN-2012's harmless set already includes a hard case, consensual sexual chat between adults, and CONDA adds game chat with trash talk and slang.

What we can already say about Sentinel is that its false alarms concentrate on longer conversations. Its threshold is chosen on all harmless validation conversations, most of them short and scoring zero. As a result, a harmless chat with at least 6 messages and two authors is flagged about four times as often as the average harmless chat (10.8% against 2.7% on test). Whoever chats at length is wrongly flagged more often, whatever they talk about. Among long harmless test conversations, those whose authors appear nowhere on the index side are flagged about three times as often as those whose authors do (17.2% against 5.6%; Figure 4). This is a diagnostic of how thresholds carry over rather than a measured bias, since "known" comes from how PAN-2012 was split.

**🔴 [TASK-15]: false-positive rates for each detector on PAN-2012's harmless conversations and on CONDA, at the operating threshold; slang-heavy versus standard chat (CONDA's slang labels, grouping method stated); rates by chat length and by author count (one, two, three or more); for d1, whether its game exclusions (q02, q08, q12, q14) cut false alarms on game chat without missing grooming in a game context.**

**🔵 Fallback if CONDA is not scored in time: say so plainly ("not measured"), keep the PAN-2012 length and author-count breakdown, and move the CONDA design to Limitations.**

*What the rates mean for the people flagged ([TASK-23]): David. Cover:*

- *New versus known authors.*
- *The consensual-adult hard case.*
- *The ambiguous cases between clear grooming and clearly harmless chat (instructor's Milestone 1 feedback).*
- *Ground-truth subjectivity (Bihani, 2025; Song et al., 2025).*

## Privacy: What Each Design Keeps

*Owner: David ([TASK-24]). Yai's [TASK-29] finding feeds this section.*

- *Lead with the central risk: in production, Sentinel's index is a store of children's abuse
  conversations, and a saved index keeps their raw text.*
- *Cover consent for scanning versus consent for reuse.*
- *Embedding inversion is an open question if [TASK-16] did not run.*
- *Recommendation: version A or B, chosen once results are in.*

## The Dataset Gap and the Dataset We Would Build

*Owner: David ([TASK-33]). We measure on sexual grooming, where labelled data exists, and argue for
extending to extremist recruitment, where it does not. Cover:*

- *The design: sources, consent, IRB, labels and retention.*
- *Cases with abuse material or enticement are reported and excluded ([decision-99]).*
- *Adapting detectors to new harms.*
- *Open questions:*
  - *the US–EU reporting route;*
  - *whether an extremism signal should alert only together with a grooming signal;*
  - *the partial comparison set.*

# Trustworthy Computing

*Assignment step 5. Owner: David ([TASK-32]). Cover:*

- *The five properties, across both detectors and the review process (NIST AI RMF).*
- *Sources of bias, and privacy tensions.*
- *Robustness and fairness from [TASK-38]:*
  - *a false alarm depends on whether the index holds the author's history;*
  - *"account aging" is a hypothesis, not a finding.*

## Innocent Until Proven Guilty: The Role of AI

*Owner: David. This answers the instructor's Milestone 1 question. AI ranks conversations for people,
and people decide. Cover:*

- *Human review of every flag.*
- *A second independent review before any report.*
- *A report cannot be withdrawn.*
- *A cleared person is told only if they ask.*
- *Platform actions are undone.*
- *Overturned cases are kept out of training.*

# Policy Recommendations

*Owner: David ([TASK-30], [TASK-31]).*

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
- *Say what happened to [TASK-16] (inversion), [TASK-17] (calibration) and [TASK-18] (cascade).*

**🔵 Yai's point for this section, to merge in:** newcomers may bear more false alarms. Long harmless chats by authors absent from Sentinel's index side are flagged about three times as often as those by authors present there. If this carries over to a platform, newcomers, whose messages are not yet in an index, would be wrongly flagged more often than established users. We did not measure this: "known" here reflects how PAN-2012 was split, not how long anyone used a platform, and the result is not controlled for length.

# References

*Owner: David. APA 7.*

- *Start from the project brief's annotated list, then add the sources only the milestones cite.*
- *Label the two An et al. (2025) papers 2025a and 2025b.*

**🔵 Yai's sources for the sections above, to merge into one alphabetical list. All but Ringenberg et al. (2021) are copied from the milestone papers; that one is from the ACL Anthology.**

An, J., Ryu, S., Do, H., Kim, Y., Ok, J., & Lee, G. (2025). Revisiting early detection of sexual predators via turn-level optimization. In *Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers)* (pp. 4713–4724). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.naacl-long.241

Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive discourse* [Doctoral dissertation, Purdue University]. ProQuest Dissertations and Theses Global. https://www.proquest.com/dissertations-theses/on-reasoning-capabilities-language-models/docview/3259819389/se-2

Inches, G., & Crestani, F. (2012). Overview of the international sexual predator identification competition at PAN-2012. In P. Forner, J. Karlgren, & C. Womser-Hacker (Eds.), *CLEF 2012 evaluation labs and workshop – working notes papers, 17–20 September 2012, Rome, Italy* (Vol. 30). https://ceur-ws.org/Vol-1178/CLEF2012wn-PAN-InchesEt2012.pdf

Koneru, N., & Vonck, E. (2025, August 7). *Open sourcing Roblox Sentinel: Our approach to preemptive risk detection*. Roblox. https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection

Liquid AI. (2026). *d1-omni-600M* [Model card]. Hugging Face. https://huggingface.co/LiquidAI/d1-omni-600M

Ringenberg, T. R., Seigfried-Spellar, K. C., Rayz, J. M., & Rogers, M. K. (2022). A scoping review of child grooming strategies: Pre- and post-internet. *Child Abuse & Neglect*, *123*, Article 105392. https://doi.org/10.1016/j.chiabu.2021.105392

Ringenberg, T., Seigfried-Spellar, K., & Rayz, J. (2021). Implications of using internet sting corpora to approximate underage victims. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the Association for Computational Linguistics: ACL-IJCNLP 2021* (pp. 3645–3656). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.319

Roblox Corporation. (2025, August 7). *Roblox releases early warning system to help keep children safer online*. https://ir.roblox.com/news/news-details/2025/Roblox-Releases-Early-Warning-System-to-Help-Keep-Children-Safer-Online/default.aspx

Vogt, M., Leser, U., & Akbik, A. (2021). Early detection of sexual predators in chats. In *Proceedings of the 59th Annual Meeting of the Association for Computational Linguistics and the 11th International Joint Conference on Natural Language Processing (Volume 1: Long Papers)* (pp. 4985–4999). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.acl-long.386

Weld, H., Huang, G., Lee, J., Zhang, T., Wang, K., Guo, X., Long, S., Poon, J., & Han, C. (2021). CONDA: A contextual dual-annotated dataset for in-game toxicity understanding and detection. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the Association for Computational Linguistics: ACL-IJCNLP 2021* (pp. 2406–2416). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.213

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-57]: <../backlog/decisions/decision-57 - Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-73]: <../backlog/decisions/decision-73 - Index-side-chats-that-equal-contain-or-are-contained-in-a-test-chat-are-dropped-verbatim-message-overlap-is-only-counted.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-99]: <../backlog/decisions/decision-99 - Any-case-in-which-apparent-abuse-material-or-enticement-of-a-minor-is-found-at-any-stage-is-reported-and-excluded-from-the-extremism-research-dataset-text-included.md>
[decision-135]: <../backlog/decisions/decision-135 - TASK-38-counts-a-conversation-as-overlapping-Sentinels-index-when-one-of-its-messages-is-verbatim-on-the-harmful-side-and-not-on-the-benign-side-benign-or-both-sides-matches-are-a-separate-context-group.md>
[decision-139]: <../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-140]: <../backlog/decisions/decision-140 - TASK-38-explains-the-validation-to-test-false-positive-gap-by-reweighting-tests-harmless-chats-to-validations-length-band-mix-and-reporting-an-unclamped-share-explained.md>
[decision-141]: <../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../backlog/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../backlog/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-23]: <../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-24]: <../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-29]: <../backlog/tasks/task-29 - Verify-what-Sentinels-index-keeps-and-compare-it-with-d1s-inputs.md>
[TASK-30]: <../backlog/tasks/task-30 - Write-the-policy-analysis-NCMEC-reporting-COPPA-state-privacy-law-Roblox-litigation-and-age-assurance.md>
[TASK-31]: <../backlog/tasks/task-31 - Write-the-threat-model-how-grooming-escalates-framed-as-indicators-and-warnings.md>
[TASK-32]: <../backlog/tasks/task-32 - Write-the-trustworthy-computing-analysis-course-step-5.md>
[TASK-33]: <../backlog/tasks/task-33 - Compare-grooming-with-extremist-recruitment-and-design-the-dataset-that-would-fill-the-gap.md>
[TASK-35]: <../backlog/tasks/task-35 - Fix-a-shared-seeded-PAN-2012-evaluation-subset-that-d1-can-afford.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
[TASK-38]: <../backlog/tasks/task-38 - Break-down-Sentinels-catches-and-misses-by-verbatim-overlap-with-its-index-length-and-author-count.md>
[TASK-39]: <../backlog/tasks/task-39 - Report-Sentinel-on-the-evaluation-subset-and-check-it-against-its-full-split-results.md>
