# Catching grooming early, and what it costs kids' privacy

Moved into PowerPoint on 2026-12-16; the Office file is now the working copy ([decision-146]). This copy matches the deck as exported, except that Figure 1's realized subset sizes (3,220 grooming, 6,289 harmless) and the full reference list were added in the deck only.

> [!IMPORTANT]
> **Working copy of the 10-minute video's slides and script ([TASK-34]).** It is reviewed here and moved into PowerPoint when the deck is built. Each `##` heading is one slide: the text under it goes on the slide, and its **Script** is what we say, for the speaker notes. Claude drafted it at Yai's direction from the milestone papers, the project brief, the results page and the committed results. Every result comes from committed aggregates in [`results/`](../../results/). Scripts are sized at about 140 spoken words a minute.
>
> **Timing.** The clock below follows the split recorded in [TASK-34]'s notes: about 9:30, a limitations slot, David leading the review threshold's cost, and the false-positive hand-off (Yai gives the rates, David what they mean, [TASK-23]). **🔵 Confirm the per-slide clock below with David, then record it in [TASK-34]'s notes.**
>
> **Legend.** **🔴 Red: a result or section that does not exist yet (the task that delivers it is named)** · **🟡 Yellow: check before recording (a number, a source, a wording)** · **🔵 Blue: a call for the two of us to make**. Warning callouts list what a slide still needs; note callouts list what we should be ready to answer.
>
> **Moving into PowerPoint:** leave out everything between the title and the first slide, every callout and every marker. Figures and diagrams come as SVG or PNG from the results site ([`report/README.md`](../README.md)). No chat text, quoted or paraphrased, goes on any slide.
>
> **The deck.** A deck in Purdue's black and gold was built from this copy on 2026-12-14, with each slide's script in its speaker notes and a red "Will change" tag on every part still waiting on a result. Slides 8–12 here follow David's decisions of that day. Keep this copy and the deck in step until the deck moves to PowerPoint.

| Part | Presenter | Slides | Time | Clock |
|---|---|---|---|---|
| Intro | Both | 1–2 | 0:50 | 0:00–0:50 |
| Data and models | Yai | 3–4 | 1:55 | 0:50–2:45 |
| How early, and who is wrongly flagged | Yai, then David | 5–7 | 2:35 | 2:45–5:20 |
| Privacy and dataset gap | David | 8–9 | 1:25 | 5:20–6:45 |
| Trustworthy computing, policy, limitations | David, then both | 10–13 | 2:56 | 6:45–9:41 |

> [!NOTE]
> **Audience.** Listeners know NLP and ML but not the domain. The scripts don't explain embeddings, F1, thresholds or false-positive rates. They do introduce grooming, Roblox, Perverted-Justice and PAN-2012, Omegle, CONDA, moderation and review budgets, NCMEC, the moderation record, and 764.

> [!NOTE]
> **Timing.** With the red gaps filled at their planned length, the script is about 1,370 words. That is about 9:47 at 140 words a minute (the clock above) and about 9:08 at 150. Cut from slides 2, 8 and 9 for time: what was cut is kept in their be-ready notes. If a read-through runs long, cut slide 3's alert-rule weights next (~20 words).

> [!WARNING]
> **Missing across the whole deck**
> - **🔵 The d1 half of the instructor's point that ambiguous cases are the hard ones** (slide 6): slide 6's line that d1 catches only 25 chats Sentinel misses is all we have, since [TASK-43] closed unrun ([decision-179]). Enough? Her other points are answered below.
> - **🔴 d1 on the remaining slides ([TASK-13] has run).** Slides 6 and 10 now compare the two; slide 13's d1 row still needs its ablation result.
> - **🔴 What the false-positive rates mean for the people flagged ([TASK-23]).** [TASK-15]'s rates are on slide 7.
> - **🔴 The privacy write-up ([TASK-24]) and trustworthy computing ([TASK-32]: a December 8 draft on its branch, needs updating).** Slides 8 and 11 are drafted from what is merged and from the decisions behind them.

> [!IMPORTANT]
> **The instructor's milestone feedback, paraphrased, and where the video answers it.** Milestone 2 raised no points. The points are recorded in [TASK-34]'s notes.

| Feedback point | Milestone | Where | Status |
|---|---|---|---|
| Intent is very hard to recognise: fine for clear cases, very hard in the middle | 1 | Slides 5, 6 | Sentinel half spoken; d1 half partly: slide 6 says d1 catches only 25 chats Sentinel misses. That stands: [TASK-43] closed unrun ([decision-179]). |
| A false positive costs nearly as much as a false negative; what role should AI have in "innocent until proven guilty"? | 1 | Slide 11, also 7 and 10 | Spoken |
| Offenders stay only a few turns, then move to another medium; a clue, but hard to trace | 1 | Slides 5, 13 | Spoken; **🔴 d1's ablation weighting app moves higher ([decision-83]) needs [TASK-13]** |
| Perverted-Justice decoys don't represent how minors converse (see Ringenberg's work) | 3 | Slides 4, 13 | Spoken, citing Ringenberg, Seigfried-Spellar & Rayz (2021) |
| Data will be the major challenge: real, representative chats are very hard to find | 3 | Slides 4, 9, 13 | Spoken |

## How early, and at what cost?

*Intro (David) · 0:00–0:15 · ~35 words*

- David Baughman and Yaisiel Torres-Vazquez
- Two grooming detectors, the same conversations, three questions

### Script

**David:** Hi, I'm David Baughman, and with me is Yai Torres-Vazquez. Our project runs two grooming detectors on the same conversations and asks how early each one catches grooming, and what it costs children's privacy.

## Why now, and what we ask

*Intro (Yai) · 0:15–0:50 · ~87 words*

- Grooming builds across a conversation: the intent is implied long before it's stated
- Roblox open-sourced Sentinel, its early-warning system, in August 2025, and has required age checks for chat since January 2026
- **How early** does each detector catch it? **Who** does it wrongly flag? **What** must it keep about children's chats?

*Sources: Roblox Corporation (2025); Koneru & Vonck (2025); TechCrunch (2026).*

### Script

**Yai:** Grooming is when an adult builds a child's trust, step by step, in order to exploit them sexually. It rarely shows up in a single message. It builds across a conversation, and the intent is implied long before it's stated. Roblox, a game platform popular with children, open-sourced its own detector, Sentinel, in August 2025, under growing legal pressure. So we ask three things of two detectors: how early each catches grooming, who it wrongly flags, and what it has to keep about children's chats to work.

> [!NOTE]
> **Be ready to answer:** the legal pressure. About 200 federal suits against Roblox, some also naming Discord, are gathered before one judge for pretrial proceedings (MDL 3166). Each suit stays separate. The count is approximate, from mdlupdate.com, so name the source if it goes on the slide. Also: why game chat when the data is PAN-2012's chat logs. The application is game chat. PAN-2012 is where labeled grooming exists, and CONDA brings the game language.

## Two detectors

*Data and models (Yai) · 0:50–1:40 · ~113 words*

| | Roblox Sentinel | Liquid AI d1-omni-600M |
|---|---|---|
| How | Matches messages against examples | Answers yes/no questions |
| Strength | Cheap, runs on every message | Asks about each warning sign |
| Open question | Misses tactics unlike its examples? | Reads game slang untrained? |

- Both run locally, with no fine-tuning, and every alert goes to a person

*Sources: Koneru & Vonck (2025); Liquid AI (2026); Ringenberg et al. (2022).*

### Script

**Yai:** Our first detector is Roblox Sentinel. It embeds each message with a sentence encoder and checks whether it sits closer to stored examples from grooming chats or from harmless ones, and it flags a conversation once, among at least ten messages, a few stand out on the grooming side. Our second is Liquid AI's d1-omni-600M, a small decision model: instead of generating text, it answers yes-or-no questions about a chat with calibrated probabilities. David wrote fifteen questions from ten grooming strategies in Ringenberg and colleagues, and a rule that turns the answers into one alert: secrecy and coercion can alert on their own when a minor is evident, explicit sexual talk weighs as much but cannot, and the rest add weight.

> [!NOTE]
> **Be ready to answer:** why Sentinel can't score before message 10 (its default score is the skewness of the per-message scores, left at 0 until 10 messages); why age questions never alert on their own ([TASK-25]'s alert rule); why no fine-tuning (the brief's ground rules). **🟡 "Meant to alert on their own" is the design. Whether it holds is [TASK-13]'s validation check, and a miss is reported as a finding ([decision-84]).** The alert rule is David's work. Yai says them, so the slide stays wholly Yai's (David's call, 2026-12-14).

## The data, and where each conversation goes

*Data and models (Yai) · 1:40–2:45 · ~148 words*

![Where each PAN-2012 conversation goes](https://www.yaitorr.me/cnit-5743-nlp-infosec/diagrams/data-flow.png)

- PAN-2012 test: 155,128 conversations, 3,737 grooming (2.4%)
- Thresholds are set on held-out authors and applied unchanged to test

*Sources: Inches & Crestani (2012); Ringenberg et al. (2021).*

### Script

**Yai:** Our data is PAN-2012, a research dataset from a 2012 competition on spotting sexual predators in chat. Its grooming chats are logs from Perverted-Justice, volunteers who posed as children online to catch offenders, so the "child" is always an adult decoy, and decoys don't talk like real children: Ringenberg, Seigfried-Spellar and Rayz found clear differences between sting chats and real victims' chats. Real, representative chats are the hardest thing to get in this field. Its harmless chats come mostly from public chat rooms and Omegle, a site that pairs strangers to talk. The test set has a hundred and fifty-five thousand conversations, two point four percent grooming. Chats are cut at every 25-minute gap, so the median grooming chat is five messages long. Every threshold is set on held-out training authors for a target false-positive rate, five percent unless we say otherwise, and applied unchanged to test.

> [!WARNING]
> **This slide needs:** CONDA, the Dota 2 chat for false alarms on game language, is reported on slide 7 for Sentinel only; d1 was not run on it ([decision-171]). Describe it as non-grooming game chat, not harmless: about a fifth of it is toxic. **🟡 The diagram shows the subset's planned sizes. Update it to what [TASK-13]'s run realised.**

> [!NOTE]
> **Be ready to answer:**
> - Why split by author: no author is on both sides, so no threshold is tuned on people the index already knows ([decision-72]).
> - What the subset is: every test grooming chat, plus 7,300 harmless test chats and 7,300 harmless validation chats in a salted-hash order ([decision-77]). **🔴 Realized: 3,220 of 3,737 grooming chats and 6,289 of each harmless group, because d1's run stopped on the clock ([TASK-13]).**
> - Corrections since milestone 3: the 2.4% base rate is far above a real platform's, not "realistic". The decoys were volunteers, not police officers. The PANC switch is [decision-47]: we planned PANC's full-length chats, but its grooming chats never arrived. (Cut from the script: a lay audience doesn't know PANC. Say it if asked about milestone 3.)
> - That 2 of the 254 test predators also appear in training.
> - The decoy point: Ringenberg, T. R., Seigfried-Spellar, K. C., & Rayz, J. M. (2021). Implications of using internet sting corpora to approximate underage victims. *Findings of ACL-IJCNLP 2021*. https://doi.org/10.18653/v1/2021.findings-acl.319. Its abstract says psychology research expects victim chats to differ from stings, and its annotated corpus found significant differences. **🟡 Only the abstract has been read. Read the paper before the report cites more than that, and consider Ringenberg et al. (2024) in *Computers in Human Behavior*. The brief's reference list lacks both, and changing the brief needs a team member's approval.**

## How early Sentinel catches grooming

*How early, and who is wrongly flagged (Yai) · 2:45–3:25 · ~97 words*

![Share of grooming (top) and harmless (bottom) conversations Sentinel has flagged by each message](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-how-early.png)

- **10.5%** of grooming caught by message 15, our line for "early"; **29%** by the end
- A stricter threshold catches almost as many early: **10.1%** by message 15

**🟡 Deck: replace this figure with the redrawn one (one colour, solid, dashed and dotted lines; decision-187) once PR #70 merges and the site republishes it. Yai.**

*Source: Vogt et al. (2021), for latency-weighted F1.*

### Script

**Yai:** This is Sentinel at its most permissive setting. The top panel is the share of grooming conversations it has flagged by each message. By message fifteen, which we count as early, it has caught about one in ten. That may already be late: in our instructor's experience, offenders often ask to move to another app within a few turns, and Sentinel can't score before message ten. By the end it catches twenty-nine percent. The bottom panel is the cost: by the end, 2.7 percent of harmless chats are flagged. Latency-weighted F1, which discounts late catches, is 0.08.

> [!NOTE]
> **Be ready to answer:**
> - Why "most permissive": the 5% and 10% targets choose the same threshold, "flag on any positive skewness", which flags only 3.1% of validation's harmless chats. No setting flags more, so the 71% miss rate is a ceiling, not a trade-off choice. With clipped scores, one message above the clip is enough once a chat has 10 messages.
> - Whether the 10-message minimum causes the delay: mostly not. A variant that can flag from the first message (the top-3 mean, a different aggregator with its own threshold) catches 8.5% by message 9 and 12.1% by message 15. (Cut from the script for time.)
> - The 1% target catches 10.1% by message 15 and 11.4% by the end, almost as many early catches as the 5% target, so the extra false alarms only buy late catches. (Cut from the script for time.)
> - Why message 15 ([decision-53]), and why F1 at two penalty settings (0.08 at ours; 0.21 at Vogt et al.'s, which lines up with prior work).
> - On chats of 6 or more messages with at least two speakers, Sentinel catches 63%.
> - If moving apps is a clue, why does d1's rule weight it low? Requests to move apps or meet weigh 0.1 (q08, q12) because peers plan meet-ups too, and on PAN-2012 that is a cost. Ablation 3 scores q08 at 0.3 instead ([decision-83]), because Roblox's age bands may make an app move a stronger signal. **🔴 Its result needs [TASK-13].** Tracing a chat across platforms is outside what any text detector on one platform sees.
> - "In our instructor's experience" credits the milestone 1 feedback as expert feedback on the topic: Dr. Rayz has published on grooming detection (David's call, 2026-12-14).
> - Sentinel's catches lean on repeated lines: grooming chats that share a message word for word with its grooming examples are caught more often. This is an association, and a repeated line is not a tactic (`sentinel-recall-by-overlap`, [decision-139]).

## Sentinel against d1

*How early, and who is wrongly flagged (Yai) · 3:25–4:15 · ~128 words*

![Which detector comes out ahead on the same chats: grooming caught, harmless chats flagged, and the first flag](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-paired-differences.png)

- Same chats, paired: Sentinel catches **21 points more grooming**; all six differences fixed in advance hold up
- On longer chats, Sentinel raises **more false alarms**
- When both catch a chat, d1 flags it **8 to 12 messages sooner**, on only 26 chats

**🟡 Deck: drop the fourth bullet (first flags don't wait for the marked lines) to match this copy. Yai.**

### Script

**Yai:** d1 is too slow to read every test chat, so we compared the two on a random share of chats, each read up to message fifty. On the same chats, Sentinel catches twenty-one points more grooming, and d1 catches only twenty-five chats Sentinel misses. All six comparisons we fixed in advance hold up. Two go d1's way: on longer chats, Sentinel raises more false alarms, and on the twenty-six chats both catch, d1 flags eight to twelve messages sooner. Do early flags wait for the suspicious lines? In the seven hundred sample chats where PAN-2012 marks them, Sentinel's first flag lands at or after the first one half the time, against two in three by chance; d1's three in ten, against six in ten, on twenty-one chats.

> [!NOTE]
> **Be ready to answer:**
> - Why "a random share": d1's run stopped at a clock time fixed in advance, after 86% of the grooming chats ([TASK-13]).
> - Why resample authors: one author's chats tend to be flagged or cleared together. Ignoring that makes the variance of d1's recall look 4.4 times smaller than it is ([TASK-37]).
> - Why "eight to twelve": twelve is the raw gap; eight is what remains after moving d1's earlier flags up to message ten, the first message Sentinel can score, a check we added after seeing the result, outside the six tests ([decision-166]).
> - Why the 26 don't generalize: they are the chats d1's rule happened to catch, from only 21 author groups, not a random sample.
> - Why six tests at 99.17%: a Bonferroni correction, so the six together carry at most a 5% chance of a false finding. McNemar's test is reported as a check ([decision-152]).
> - The placement result is spoken, not on the slide: the slide shows only what its figure does. If asked, show `comparison-first-flag-placement` (the report's Figure 10).
> - What "chance" means: a flag placed uniformly among the messages each detector can flag, from message 10 for Sentinel and message 1 for d1, so each detector has its own chance level and the two shares are never compared with each other ([decision-174]). The numbers are 48.6% against 65.9% for Sentinel (151 of 311 chats) and 28.6% against 57.8% for d1 (6 of 21), at the 5% target ([TASK-28]).
> - Why only 700 chats: PAN-2012 marks suspicious lines in 834 of the 3,737 test grooming chats, 702 of the sample's 3,220. Caught chats without a mark, and those whose mark lies past message fifty, are counted but left out of the share.
> - Is a flag before the marked line wrong? Not necessarily. An unmarked line is unjudged, not harmless, and grooming may start before the first marked one. The marked lines are only those the 2012 systems submitted and one expert judged. What it shows is that the flag did not wait for the marked content.
> - Could it just be timing? Partly: chance ignores when each detector tends to flag, so one that flags early lands below chance whatever the content. Sentinel's median first flag is message 18 against a median first marked line of 22 ([decision-174]).
> - Sentinel at 1%: 28% against 66%, and half its measured first flags come at message ten, the first it can flag. It fires as soon as it can score, when its score rests on only ten messages.
> - The intervals treat chats as independent, so they are too narrow: the 311 chats come from 101 author groups, d1's 21 from 13. d1 at 1% measures 3 chats, below the page's minimum of 10 ([decision-177]), and is left out of the chart.

## Who is wrongly flagged

*How early, and who is wrongly flagged (Yai 30 s, then David 35 s) · 4:15–5:20 · ~150 words*

![Share of harmless long chats Sentinel flags: validation, and test by new and known authors](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/sentinel-false-alarms-by-author.png)

- Long harmless chats by people **not in the index**: 17.2% flagged; by people already in it: 5.6%
- Game chat: flagged more than other group chat **of the same length** (5.2% against 3.6% at 10–49 messages; 18.8% against 12.3% at 50+); slang-heavy matches flagged least
- Adult cybersex: not measured

*Source: Weld et al. (2021).*

### Script

**Yai:** Among chats of six or more messages, Sentinel flags harmless chats by people whose chats aren't already in its index seventeen percent of the time, against under six percent for people who are. It's an association, not a cause. We also ran Sentinel on CONDA: chat from matches of Dota 2, an online team game, labelled for toxicity, so it has plenty of trash talk and no grooming. Compared with other group chats of the same length, Sentinel flags game chat more often, about five percent against under four for medium-length chats. Slang isn't what trips it: the slangiest matches are flagged least. We didn't get to the consensual adult chats in PAN-2012's harmless set, or to d1 on game chat.

**David:** **🔴 [TASK-23]: what those rates mean for the people flagged.** Where a platform's index holds its own users' harmless chats, the people most exposed to a review are the ones it hasn't seen before. **🔴 Two sentences on gamer trash talk and the consensual-adult hard case.**

> [!NOTE]
> **Be ready to answer:**
> - What "known" means: an author also wrote chats on the index side. It comes from how PAN-2012 was split, not from account age ([decision-141]).
> - Why the gap almost vanishes over all chats (2.8% against 2.4%): most chats are too short to flag.
> - Who else is flagged more: harmless long chats between exactly two people, 14.6% against 6.3% for groups, and about three times as often within each length band (11.1% against 3.6% at 10–49 messages, 33.4% against 12.3% at 50+). A long one-to-one chat is also the form grooming takes. If asked, show `sentinel-false-alarms-by-author-count` (the report's Figure 13).
> - Why the intervals are somewhat too narrow: an author's chats tend to be flagged together. On the comparison subset, resampling authors made the variance of Sentinel's false-alarm rate on long chats 2.5 times as large, and more where one big community is held fixed ([TASK-37]).
> - The threat model's evasion hypothesis, aging accounts, which PAN-2012 can't test ([TASK-38]'s note to [TASK-32]).

## What each design keeps

*Privacy and dataset gap (David) · 5:20–6:05 · ~103 words*

| | Sentinel | d1 |
|---|---|---|
| Keeps | Example messages, as plain text | Nothing of its own |
| Reads, as we run it | Each message once | The whole chat, every call |
| Shows reviewers | Up to 5 stored messages per score | Probabilities only |

![Grooming caught against harmless chats flagged, both detectors on the same chats, with the random-flagging line](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-caught-against-random.png)

- Reading a saved Sentinel index takes no attack
- **For now, Sentinel with its index under policy:** d1, as we configured it, did not detect grooming on PAN-2012; privacy first stays the goal ([decision-156])

### Script

**David:** Our privacy question is what each design has to keep about children's chats. A saved Sentinel index keeps every example message as plain text, right beside its embeddings. On a platform, those are its users' chats, children's included, and anyone who gets the file can read them, no attack needed. Each score can also show a reviewer up to five stored messages from people who have nothing to do with the case. d1 keeps nothing of its own, but it re-reads the whole chat every time. We wanted privacy to come first, and it's still our goal. But with our questions and rule, d1 caught less grooming than random flagging would. So for now we recommend Sentinel, with its index held to deletion dates, rebuilds and review limits. Those reduce the risk of a stored collection of children's abuse conversations; they don't remove it. Whether embeddings alone can be read back as text is still open.

> [!WARNING]
> **This slide needs:** [TASK-24]'s privacy comparison, which builds the argument on these facts. The verdict is Sentinel for now, with its index under policy ([decision-156], which supersedes [decision-149]); [TASK-13] measured the gap: d1 catches 1.6% at the 5% target against Sentinel's 22.9% on the same subset. Paired, the 21.3-point difference is beyond chance ([TASK-37]). [TASK-16] (the inversion test) stays unrun and is named as a limitation (David's call, 2026-12-14).

> [!NOTE]
> **Be ready to answer:**
> - How we know (cut from the script for time): [TASK-29] states it from the pinned Sentinel and d1 commits, with a test that pins the storage facts. Our own index holds PAN-2012's predators' messages and harmless chats; the child side was written by adult decoys.
> - Why the default explanations are a privacy finding ([decision-131]).
> - Why inversion matters only for an embeddings-only index or a leaked embeddings file (Morris et al., 2023).

## The dataset gap: extremist recruitment

*Privacy and dataset gap (David) · 6:05–6:45 · ~95 words*

- Grooming stays our focus; the workflow extends to extremism and other illegal activity
- Same funnel: trust-building, then a move to less-moderated apps
- Different signals: rarely the ones that alert alone, except coercion
- We designed the dataset that would test it, at protocol level only
- A new harm: Sentinel needs new confirmed cases; d1 needs new questions, and labeled cases to check them
- Extremism: we lean toward an alert of its own, left as an open question
- Data is the challenge: the same protocol could build a representative grooming set

### Script

**David:** Grooming is our focus, but the same workflow reaches other harms, such as extremism and other illegal activity. Extremist recruiters use the same game-chat funnel: they build trust and move kids to less-moderated apps. Secrecy often comes from the private server, not a request. Recruitment rarely shows the signals that alert on their own, except coercion, though in networks like 764, known for sextortion of minors, the two harms merge. We lean toward giving extremism an alert of its own, but leave it open. No labeled dataset exists, so we designed how one would be collected. That's also our answer to the data problem: the same protocol could build a representative grooming set. Any case involving abuse material or enticement is reported and excluded. Sentinel would need new confirmed cases; d1 needs new questions, and labeled cases to check them.

> [!NOTE]
> **Be ready to answer:**
> - Why protocol only: the brief's ethics rule says we generate no predatory or extremist conversations.
> - How the dataset would be collected (cut from the script for time): confirmed cases from platforms' safety records, harmless chat from consented teen donation, under an IRB and an outside board.
> - The bias stakes (cut from the script for time): an extremism detector risks flagging religious, political or ironic speech, and in recruitment the speaker may be the recruited child.
> - The design's details: our strategy taxonomy plus four extremism codes, two annotators and a third for ties, a secure enclave, and retention for the life of the IRB approval ([decision-86], [decision-99], [decision-100]).
> - The US and EU reporting routes ([TASK-33]).
> - The threat model of how grooming escalates ([TASK-31]), which this slide draws on.
> - The instructor's point that data is the major challenge: the same collection protocol, platform safety records plus consented donation, is how a representative grooming set could be built too. On the slide (David's call, 2026-12-14).
>
> - [TASK-33] says the comparison set for grooming is partial. Kept as a be-ready note, not on the slide (David's call, 2026-12-14).

## What a review threshold costs

*Trustworthy computing and policy (David) · 6:45–7:30 · ~110 words*

![Grooming caught against first reviews per 1,000 conversations where grooming is rare, for Sentinel and d1 on the same conversations, with the review budget shaded](https://www.yaitorr.me/cnit-5743-nlp-infosec/figures/comparison-review-cost.png)

- Both detectors on the same sample of chats, each read to its 50th message
- Sentinel: about **27 reviews per 1,000** chats, against a budget of 25 (10 to 50), and **77%** of grooming still missed
- d1: about **40 reviews per 1,000** at its 5% target, and **98%** of grooming missed

> [!WARNING]
> **🟡 New figure and numbers (2026-12-16, Claude's draft for David).** The figure was Sentinel on the whole test split, where it misses 71%; it is now both detectors on the subset they share, where both are cut at message 50, so Sentinel misses 77%. The script's closing line on longer chats moved to the notes below to keep the slot at ~110 words. Check the bullets and script against the deck, whose "Will change" tag on this slide can come off once David agrees.

### Script

**David:** This is where our two halves meet. Every alert is read by a person, a moderator, so alerts cost staff time. Across is how many conversations a moderator must read per thousand where grooming is rare; up is how much grooming gets caught. The shaded band is what a moderation team can realistically read. Both detectors are on the same chats here, each read to its fiftieth message. At its most permissive, Sentinel costs about twenty-seven reviews per thousand, near our working budget of twenty-five, and still misses about three quarters of grooming. d1, at its five percent target, costs about forty and catches under two percent: more staff time for almost nothing.

> [!NOTE]
> **Be ready to answer:**
> - Where the budget comes from: [decision-57], David's framing of the review burden, with 5 to 7 minutes a review.
> - Why 77% missed here and 71% in the report's Table 2: the figure is the shared subset, cut at message 50; on the whole test split, read to the end, Sentinel catches 29.2% at the same cost (27 per 1,000). The catches it loses come after message 50.
> - d1's other points: 19 reviews per 1,000 and 1.0% caught at 2.5%; 79 and 3.9% at 10%. Its 1% point rests on 6 catches (the hollow dot, marked †), too few to read.
> - Why "where grooming is rare": at the test split's 2.4% it is 33 per 1,000 for Sentinel on the whole split, and 39 for d1 adjusted from the subset.
> - What the long-chat rate is (cut from the script for time): PAN-2012's chats are mostly short; among those of 6 or more messages, Sentinel flags 10.8% of harmless test chats, about four times as many, and 18.0% on validation.
> - What second reviews add: before a report to NCMEC ([decision-92]), 7 per 1,000 at the test split's prevalence. That assumes the first reviewer confirms every catch and clears every false alarm.
>
> - The 1-in-400 crossover: from the 2.5% to the 5% target costs about 5 unnecessary reviews per extra catch, so with k = 50 the trade pays off down to a prevalence of about 1 conversation in 400. Provisional by design: the report notes the prevalence and reasoning, to adjust as the data is better understood.
>
> Yai supplies these counts; the section is David's ([TASK-34]'s split).

## Innocent until proven guilty

*Trustworthy computing and policy (David) · 7:30–8:30 · ~140 words*

- No alert is a verdict: a person reviews every flag
- Before a report to NCMEC, a second, independent review, except when a child is in imminent danger
- The report says what a person confirmed, and a report can't be withdrawn
- What can be undone is undone; a cleared person is told if they ask

### Script

**David:** Our instructor asked what role AI should have in "innocent until proven guilty", since a false positive can cost a person almost as much as a miss costs a child. Our answer: no alert is a verdict. A false alarm costs a moderator a few minutes; a false accusation is a different harm, so it sits behind two independent reviews. US platforms that learn of apparent child sexual exploitation, including online enticement, must report it to the National Center for Missing and Exploited Children, which passes reports to law enforcement. We recommend a person review every flag, and a second reviewer agree independently before any such report, unless a child is in imminent danger, because a report, once sent, can't be withdrawn. And because a score shown to a reviewer invites automation bias, the report says what a person actually read and confirmed.

> [!WARNING]
> The six safeguards are the report's "Innocent Until Proven Guilty" list; the automation-bias sentence was checked by David on 2026-12-14. The bullets above come from the merged policy analysis and [decision-92], [decision-93] and [decision-95]. The script paraphrases the instructor's milestone 1 question rather than quoting it. David checked the paraphrase on 2026-12-14.

> [!NOTE]
> **Be ready to answer:**
> - **How this squares with k = 50 ([decision-52]),** which counts a missed grooming chat as about 50 unnecessary reviews. k prices a review, a moderator's minutes, not an accusation. The instructor's point that a false positive costs nearly as much as a miss is about what happens to a person wrongly acted on. That harm is what the second review ([decision-92]), not telling a cleared person unless they ask ([decision-93]), and undoing actions after a cleared report ([decision-95]) guard against.
> - What [decision-95] adds (cut from the script): if a report goes nowhere, the platform should undo what it did, and the report should never become a training example as a positive.
> - Why a cleared person isn't told unless they ask ([decision-93]).
> - Who breaks a deadlock between reviewers: a fresh pair, then a senior reviewer.
> - Precisely what [decision-95] says: a cleared or overturned report never enters an index or training set as a positive example.

## What we recommend

*Trustworthy computing and policy (David) · 8:30–9:05 · ~83 words*

- Every stored chat has a deletion date: 90 days for chats not flagged or cleared at review
- Keep only the moderation record, and don't share it
- Follow the stricter of the two users' state privacy laws
- Use the detector that detected grooming, and keep its index under these rules

### Script

**David:** Here's what we recommend. Every stored chat gets a deletion date: if it isn't flagged, or a reviewer clears it, the text is gone in ninety days. What stays is the moderation record, the flag, the score and the decision, without the text, so a pattern can still show. When two users live in different states, the stricter privacy law applies. And because Sentinel is the detector that worked, its example library follows the same dates, drops overturned cases, and, where it can, drops the text, though whether embeddings can be read back is still open.

> [!NOTE]
> **Be ready to answer:**
> - Why 90 days ([decision-90]): it was the preservation period before the REPORT Act, and it leaves time for appeals and for patterns to show. No law sets the number.
> - Why keep the moderation record ([decision-91]).
> - That the REPORT Act's one-year preservation of reported material is the provider's duty, so reported chats are kept at least that long.
> - That COPPA treats chat text as personal information.
> - The fourth safeguard in [decision-95]: re-check the weights of q08, q12 and q13 under age bands.

## What we found, and what we couldn't test

*Both · 9:05–9:41 · ~88 words*

- Sentinel: about 1 in 10 grooming chats by message 15; false alarms fall most on people it hasn't seen; its index keeps messages in plain text. d1, as we configured it, caught less than random flagging
- Not tested: full-length chats, real children's writing, chats after they move to another app, embedding inversion, calibration
- Sentinel-then-d1 cascade, bounded from the paired results: under 1 in 100 grooming chats caught at any point, against Sentinel's 23 alone

### Script

**Yai:** To sum up: Sentinel catches about one grooming chat in ten by message fifteen, its false alarms fall most on people it hasn't seen, and its index keeps messages in plain text. d1, with our questions and rule, caught less grooming than random flagging would.

**David:** What we couldn't test: full-length chats, children's own writing, what happens once a chat moves to another app, reading embeddings back as text, and calibration. And a cascade, with d1 double-checking Sentinel's flags, would catch fewer than one grooming chat in a hundred, so it isn't the fix. Thank you.

> [!WARNING]
> **🟡 Limitations follow [TASK-34]'s notes: [TASK-16] and [TASK-17] are named as open questions, and [TASK-18] as an estimate, not a run ([decision-179]).** Record a read-through and time it against the clock: the plan assumes 140 words a minute, before hand-offs and slide changes.

> [!NOTE]
> **Be ready to answer:** why the cascade wasn't run. A second stage only removes flags: on the subset at the 5% target, the cascade catches at most the 26 grooming chats both detectors catch and flags at most the 16 harmless chats both flag. In these counts d1 agrees with 26 of Sentinel's 738 catches (3.5%) but 16 of its 169 false alarms (9.5%), a difference we did not test. It alerts no earlier than Sentinel, so it gives up d1's earlier flags (12.2 messages sooner on those 26). Sentinel alone at its stricter 1% target already does better: 366 caught for 65 false alarms (results/sentinel_pan2012_subset_sweep.json). d1 kept its own threshold; one set for the second stage alone was not tried ([decision-179]).

## References

*Shown after the closing, not spoken. APA 7th edition, generated from [`references.bib`](../../docs/references/references.bib) as the report's list is: add a source there first, with its notes.*

**🔴 David: add the sources for your slides (8–12, and your parts of 7 and 13), for example Morris et al. (2023) on embedding inversion, the laws behind NCMEC reporting, the REPORT Act and COPPA, and whatever [TASK-32] and [TASK-33] cite. Then merge both halves into one alphabetical list.**

Inches, G., & Crestani, F. (2012). Overview of the International Sexual Predator Identification Competition at PAN-2012. In P. Forner, J. Karlgren, & C. Womser-Hacker (Eds.), *Working notes for CLEF 2012 conference* (Vol. 1178). CEUR-WS.org. https://ceur-ws.org/Vol-1178/CLEF2012wn-PAN-InchesEt2012.pdf

Koneru, N., & Vonck, E. (2025, August 7). *Open sourcing Roblox Sentinel: Our approach to preemptive risk detection*. Roblox. https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection

Liquid AI. (2026). *d1-omni-600M* [Model card]. Hugging Face. https://huggingface.co/LiquidAI/d1-omni-600M

Ringenberg, T. R., Seigfried-Spellar, K. C., & Rayz, J. M. (2021). Implications of using internet sting corpora to approximate underage victims. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the <span class="nocase">Association for Computational Linguistics</span>: ACL-IJCNLP 2021* (pp. 3645--3656). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.319

Ringenberg, T. R., Seigfried-Spellar, K. C., Rayz, J. M., & Rogers, M. K. (2022). A scoping review of child grooming strategies: Pre- and post-internet. *Child Abuse & Neglect*, *123*, Article 105392. https://doi.org/10.1016/j.chiabu.2021.105392

Roblox Corporation. (2025, August 7). *Roblox releases early warning system to help keep children safer online*. https://ir.roblox.com/news/news-details/2025/Roblox-Releases-Early-Warning-System-to-Help-Keep-Children-Safer-Online/default.aspx

TechCrunch. (2026, January 7). *Roblox now requires all users globally to complete age checks to access chat*. https://techcrunch.com/2026/01/07/roblox-now-requires-all-users-globally-to-complete-age-checks-to-access-chat/

Vogt, M., Leser, U., & Akbik, A. (2021). Early detection of sexual predators in chats. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Proceedings of the 59th annual meeting of the <span class="nocase">Association for Computational Linguistics</span> and the 11th <span class="nocase">International Joint Conference on Natural Language Processing</span> (Volume 1: Long Papers)* (pp. 4985--4999). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.acl-long.386

Weld, H., Huang, G., Lee, J., Zhang, T., Wang, K., Guo, X., Long, S., Poon, J., & Han, C. (2021). CONDA: A contextual dual-annotated dataset for in-game toxicity understanding and detection. In C. Zong, F. Xia, W. Li, & R. Navigli (Eds.), *Findings of the <span class="nocase">Association for Computational Linguistics</span>: ACL-IJCNLP 2021* (pp. 2406--2416). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.findings-acl.213

> [!NOTE]
> **Where these come from:** each entry is the report's own, rendered from [`references.bib`](../../docs/references/references.bib), where the notes say how each was checked. TechCrunch's and ir.roblox.com's pages refuse automated requests, so their bylines are not checked. **🟡 Ringenberg et al. (2021): only the abstract has been read.** **🟡 If slide 5 cites the published triage-tool paper instead of the instructor's experience, add Seigfried-Spellar et al. (2019), *Forensic Science International*, 297, e8–e10, https://doi.org/10.1016/j.forsciint.2019.02.028, after checking its author list.** **🟡 If slide 2 names the lawsuits on screen, add the MDL 3166 source.**

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-47]: <../../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-52]: <../../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-53]: <../../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-57]: <../../backlog/decisions/decision-57 - Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md>
[decision-72]: <../../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-77]: <../../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-83]: <../../backlog/decisions/decision-83 - The-alert-rule-reports-a-third-ablation-media-progression-q08-at-weight-0.3-instead-of-0.1-because-age-banded-chat-may-make-app-and-media-switching-a-stronger-signal.md>
[decision-84]: <../../backlog/decisions/decision-84 - If-the-one-weight-revision-still-leaves-an-explicit-signal-unable-to-alert-alone-the-alert-rule-stays-as-it-is-and-the-miss-is-reported-as-a-finding.md>
[decision-86]: <../../backlog/decisions/decision-86 - The-extremism-dataset-design-takes-confirmed-cases-from-platform-safety-records-and-harmless-examples-from-consented-donation-with-taxonomy-based-labels-and-IRB-oversight.md>
[decision-90]: <../../backlog/decisions/decision-90 - Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md>
[decision-91]: <../../backlog/decisions/decision-91 - The-moderation-record-of-a-cleared-flag-is-kept-so-repeated-reviews-can-show-a-pattern-and-is-not-shared-with-the-user.md>
[decision-92]: <../../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-93]: <../../backlog/decisions/decision-93 - A-person-cleared-after-a-report-is-not-told-a-report-was-made-unless-they-ask.md>
[decision-95]: <../../backlog/decisions/decision-95 - The-policy-analysis-adopts-four-safeguards-proposed-in-review-undo-platform-actions-after-a-cleared-report-keep-overturned-reports-out-of-training-prefer-detectors-that-keep-no-example-text-and-re-check-weights-under-age-bands.md>
[decision-99]: <../../backlog/decisions/decision-99 - Any-case-in-which-apparent-abuse-material-or-enticement-of-a-minor-is-found-at-any-stage-is-reported-and-excluded-from-the-extremism-research-dataset-text-included.md>
[decision-100]: <../../backlog/decisions/decision-100 - The-extremism-dataset-is-kept-for-the-life-of-its-IRB-approval-an-outside-board-can-stop-collection-a-third-annotator-settles-ties-and-donors-can-withdraw-before-analysis.md>
[decision-131]: <../../backlog/decisions/decision-131 - Sentinels-default-scoring-explanations-are-a-privacy-finding-a-reviewer-sees-only-the-assigned-case-so-a-platform-turns-explanations-off-or-limits-them-to-the-case.md>
[decision-139]: <../../backlog/decisions/decision-139 - TASK-38-says-recall-holds-without-harmful-only-overlap-only-when-in-every-band-skewness-can-flag-with-positives-of-both-kinds-each-rate-lies-inside-the-others-Wilson-95-interval.md>
[decision-141]: <../../backlog/decisions/decision-141 - TASK-38-counts-a-test-chat-as-by-a-known-author-when-any-of-its-authors-also-wrote-any-conversation-on-Sentinels-index-side-harmful-or-benign.md>
[decision-146]: <../../backlog/decisions/decision-146 - The-editorial-reviewer-keeps-the-reports-working-drafts-in-report-current-until-each-is-moved-into-Office-after-which-the-Office-file-is-the-working-copy.md>
[decision-149]: <../../backlog/decisions/decision-149 - The-report-recommends-privacy-first-a-platform-should-prefer-a-detector-that-keeps-no-store-of-childrens-abuse-conversations-which-today-means-d1-and-accept-any-detection-gap.md>
[decision-152]: <../../backlog/decisions/decision-152 - TASK-37-uses-Wilson-intervals-on-every-row-an-author-group-bootstrap-that-re-chooses-thresholds-at-the-reported-points-and-six-Bonferroni-corrected-paired-tests-at-the-5-percent-target.md>
[decision-156]: <../../backlog/decisions/decision-156 - For-now-the-report-recommends-Sentinel-with-its-index-controlled-by-stated-policy-since-d1-with-our-question-set-and-alert-rule-did-not-detect-grooming-on-PAN-2012.md>
[decision-166]: <../../backlog/decisions/decision-166 - TASK-37-reports-the-first-flag-difference-with-d1s-flags-moved-up-to-Sentinels-skewness-floor-as-a-sensitivity-with-a-95-bootstrap-interval-and-no-verdict.md>
[decision-171]: <../../backlog/decisions/decision-171 - TASK-15-reports-Sentinel-alone-on-CONDA-drops-the-cleaner-ablation-and-keeps-the-results-page-amending-decision-106-item-3-and-decision-6.md>
[decision-174]: <../../backlog/decisions/decision-174 - TASK-28s-chance-baseline-is-uniform-over-the-messages-each-detector-can-flag-from-message-10-for-Sentinel-and-message-1-for-d1-and-the-conversations-whose-first-suspicious-line-comes-before-Sentinel-can-flag-are-counted.md>
[decision-177]: <../../backlog/decisions/decision-177 - TASK-28-builds-author-groups-over-validation-and-test-together-as-decision-153-does-and-greys-and-intervals-each-share-by-its-own-denominator.md>
[decision-179]: <../../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-13]: <../../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../../backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../../backlog/archive/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-23]: <../../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-24]: <../../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
[TASK-25]: <../../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-28]: <../../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-29]: <../../backlog/tasks/task-29 - Verify-what-Sentinels-index-keeps-and-compare-it-with-d1s-inputs.md>
[TASK-31]: <../../backlog/tasks/task-31 - Write-the-threat-model-how-grooming-escalates-framed-as-indicators-and-warnings.md>
[TASK-32]: <../../backlog/tasks/task-32 - Write-the-trustworthy-computing-analysis-course-step-5.md>
[TASK-33]: <../../backlog/tasks/task-33 - Compare-grooming-with-extremist-recruitment-and-design-the-dataset-that-would-fill-the-gap.md>
[TASK-34]: <../../backlog/tasks/task-34 - Write-the-final-report-and-record-the-10-minute-video.md>
[TASK-37]: <../../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
[TASK-38]: <../../backlog/tasks/task-38 - Break-down-Sentinels-catches-and-misses-by-verbatim-overlap-with-its-index-length-and-author-count.md>
[TASK-43]: <../../backlog/archive/tasks/task-43 - Break-down-Sentinels-misses-by-grooming-strategy-using-d1s-answers-on-the-shared-sample.md>
