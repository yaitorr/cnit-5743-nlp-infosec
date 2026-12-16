# Trustworthy computing: Sentinel, d1 and the review process ([TASK-32])

This page assesses the two detectors and the human review process against trustworthy-AI properties (course
step 5). It runs no experiment of its own. Each finding belongs to the task that measured it; this page
summarises it and links it, so there is one version of each. While results were coming in, a cell read
"pending"; a cell that still says "not measured" names what was not run. The scope follows [decision-89].
Claude Code wrote this page at the assignee's direction.

Status: **updated with results, 2026-12-16.** Sentinel ([TASK-11], [TASK-15], [TASK-28], [TASK-38],
[TASK-39]) and d1 ([TASK-13], [TASK-28]) have run on PAN-2012, they have been compared pair by pair
([TASK-37]), and the index check ([TASK-29]) is done. Not measured: d1 on game chat, the consensual-adult
case ([TASK-47]), embedding inversion ([TASK-16]) and calibration ([TASK-17]), all closed unrun
([decision-179], [decision-180]). The interpretation of the false-alarm rates ([TASK-23]) and the privacy
comparison page ([TASK-24]) are not written. Unless a cell says otherwise, rates are at the 5% target, and
their intervals treat conversations as independent, so they are somewhat too narrow where one author's chats
are flagged together ([TASK-37]). The report's Trustworthy Computing section (its Table 2) carries the same
findings.

## Properties

We use the task's five properties, each mapped to a characteristic of trustworthy AI in the NIST AI Risk
Management Framework (AI RMF 1.0, NIST AI 100-1, 2023), so the list has a source. They are listed in our
order of priority: privacy, transparency and fairness first, then accountability and robustness.

| Property | NIST AI RMF characteristic |
|---|---|
| Privacy | Privacy-enhanced |
| Transparency | Accountable and transparent; explainable and interpretable |
| Fairness | Fair, with harmful bias managed |
| Accountability | Accountable and transparent |
| Robustness | Valid and reliable (NIST discusses robustness there). Security, NIST's separate "secure and resilient", is folded in as one line ([decision-89]) |

Privacy is the property this project weighs most. Our testing asked how early each detector catches grooming and whom it wrongly flags so that we could set those results against what each design has to keep about children's chats. That trade is what the recommendation turns on ([decision-156]). Transparency comes second: a person reviews every flag, so the reviewer has to see why a chat was flagged, and for Sentinel that explanation itself trades against privacy. Fairness comes third: who carries the false alarms, since each one puts a person's chat in front of a reviewer.

## The matrix (AC #1)

| Property | Sentinel | d1 | Review process |
|---|---|---|---|
| **Privacy** | A saved index keeps every example message as plain text beside its embeddings, and by default each score returns up to five stored messages from other people's chats ([TASK-29], docs/index-retention.md; [decision-131]). Saving it without text is a mitigation whose resistance to embedding inversion was not tested ([TASK-16]). | Keeps nothing of its own, but needs the conversation so far (up to 50 messages in our comparison) on every call ([decision-133]). | Every stored chat has a deletion date: 90 days for unflagged and cleared chats, at least a year for reported ones ([decision-90]). The recommendation is Sentinel for now, with its index under these rules ([decision-156]). |
| **Transparency** | Gives a similarity score to stored examples. It cannot say which warning sign it saw. Showing the reviewer the nearest stored examples would explain more, but it would show stored chat text. | Gives a probability for each named question, so a reviewer sees which signals scored high, though not proof of why. Deception (q13) is shown to the reviewer but not scored. | The reviewer sees the signals that fired. The decision and its reason are recorded (policy analysis). |
| **Fairness** | Among harmless test chats of 6 or more messages and 2 or more authors, it flags 17.2% of those whose authors appear nowhere on its index side, against 5.6% of those whose authors do ([TASK-38]). This is a diagnostic of how thresholds carry over, not a measured bias: "known" comes from how PAN-2012 was split, not account age. Long chats between exactly two people are flagged about three times as often as group chats of the same length. Game chat (CONDA) is flagged more than PAN-2012's group chats of the same length (5.2% against 3.6% at 10 to 49 messages), and slang-heavy matches are flagged least at this setting ([TASK-15]). | On the comparison subset it flags more harmless chats than Sentinel overall (4.0% against 2.7%) and fewer long ones (4.4 points fewer) ([TASK-37]). Its alert questions say yes at least as often on harmless test chats as on grooming ones, in a check run after the test read ([TASK-13]); that harmless side includes consensual adult chat, which was not measured on its own ([TASK-47]). Game chat: not measured. | Reviewers carry the false-alarm cost; review burden is set in [decision-52] and [decision-54]. Reviewer bias: not measured. |
| **Accountability** | No decision of its own: every alert goes to a human ([decision-28]). | Same. | Every alert is reviewed by a person. A second, independent review comes before any report to NCMEC, except in imminent danger ([decision-92]). The moderation record is kept ([decision-91]). The report to NCMEC states what a person confirmed (policy analysis, section 2a). A cleared case is undone and never becomes a training positive ([decision-95]). |
| **Robustness** | Catches 29.2% of grooming on the full test split, 10.5% by message 15 ([TASK-11]); 22.9% on the shared subset ([TASK-39]), 21.3 points more than d1 on the same chats ([TASK-37]). It catches 5 of the 1,853 grooming test chats with one author (0.3%), against 57.7% of those with several ([TASK-38]'s breakdown). Its catches lean on lines repeated word for word from its index ([TASK-38]), and its first flags land earlier than chance would put them, not at the lines PAN-2012 marks as suspicious ([TASK-28]). Evasion is not tested. | With our question set and alert rule, it catches 1.6% of grooming on the subset, fewer than flagging at random would, and no ablation does better than random flagging ([TASK-13]). On the 26 grooming chats both detectors catch, it flags 12.2 messages sooner (8.2 when held to message 10) ([TASK-37]). Evasion is not tested. It runs its own code when loaded, which was read before use and is pinned (docs/d1-environment.md). | A second, independent review before any report guards against one reviewer's false positive. Agreement between reviewers: not measured. |

## Privacy tensions

### The central risk: Sentinel's index is a store of abuse conversations

Sentinel's harmful side is made of grooming conversations, kept word for word: the index holds the
messages themselves, not only their embeddings ([TASK-29]). A breach, an insider or a legal demand on the
index exposes children's abuse conversations, and every new confirmed case that grows the index adds to
that store. d1 keeps no such store. Saving the index without text reduces the risk, but whether its
embeddings can be turned back into text was not tested ([TASK-16]). This is why privacy first stays the
goal even though the recommendation is Sentinel for now, under the deletion rules ([decision-156]).

### Data minimization vs model performance

- **Sentinel** gets better as its index grows, but each indexed example is a stored conversation.
  Minimizing the index costs recall.
- **d1** stores nothing, but it reads better with longer windows of conversation. Minimizing the window
  costs the signals that need history (the threat model's implicit forms).
- **Review cost** was lowered from k = 100 to k = 50 partly for privacy ([decision-52]): fewer reviews means
  fewer people reading children's chats.

### Overall retention

| What | Kept for | Source |
|---|---|---|
| Unflagged chats | Deleted 90 days after scoring | Policy analysis, section 3 ([decision-90]) |
| Chats cleared at review | Text deleted 90 days after the decision; the moderation record is kept | Policy analysis, section 3 ([decision-90]) |
| Reported chats | At least 1 year (REPORT Act), then deleted unless law enforcement asks | Policy analysis, section 2 ([decision-90]) |
| Moderation records (flag, score, decision, dates) | Kept, to see patterns over time | Policy analysis, section 3 ([decision-90], [decision-91]) |
| Sentinel's index | The same deletion dates as the chats it holds, and rebuilt without overturned cases; the recommendation keeps it under these rules ([decision-156]) | [decision-90], [decision-95], [TASK-29] |

The moderation record outlives the chats it came from, and so does the index unless a platform applies
those dates to it.

### Aggregation and the mosaic effect

Pieces that are harmless alone can add up to a sensitive profile:

- **A moderation record kept over time:** each flag, score and review date.
- **Per-strategy contributions across many conversations:** which grooming signals a person's chats trip.
- **d1's age-evidence answer (q01),** which is an inference that a user is a minor.
- **A platform's age check,** such as Roblox's age bands.

Linked, these profile a person, including someone a reviewer cleared. A cleared person's record still says
they were flagged.

Our repository already keeps per-conversation output out of anything published, and commits only
aggregates ([decision-40]).

### Other privacy concerns

- **Chilling effect and notice.** Children who know their chat is scanned may self-censor, including about
  things they should be able to talk about. The policy analysis assumes a pending flag is invisible to the
  user (section 2a), which is in tension with telling users that chat is monitored. A platform needs a
  general notice even if individual flags stay hidden.
- **Sensitive inferences.** Besides age (q01), the questions can imply a child's sexuality, and an extremism
  detector would imply religion or politics. These inferences should not be stored beyond the review.
- **Rights requests.** COPPA lets a parent review and delete a child's personal information. The moderation
  record that the policy analysis keeps has to fit that, or say on what legal ground it is kept.
- **Consent and purpose.** Users may accept that chat is scanned for safety; that is not the same as
  agreeing that their chats become examples in a detector's index, kept and compared against other people's
  chats. Moderation data collected for safety should also not be reused for other purposes, such as
  advertising or profiling, without a stated legal ground.
- **Where the model runs.** We ran d1 on our own machines. A platform that calls a hosted model instead
  sends children's chats to a vendor, which adds a processor, its retention and its access to the
  privacy cost.
- **Insider access.** Reviewers read children's chats. Access should be limited to the alert under review,
  logged, and audited.

## Bias and subjectivity

### Data bias

PAN-2012's grooming chats are stings with adult decoys, collected by one vigilante group (Perverted-Justice).
They date from around 2012, are in English, and carry little game slang. Its harmless chats include consensual
adult cybersex, the hard case. Decoys are more compliant than real children, and coercion is under-represented
(Bihani, 2025, as cited in the brief). Anything learned or matched on this data inherits these limits.

Sentinel inherits them directly: what it can flag is whatever its index holds. d1 is not trained on the data,
but its thresholds are set on it.

### Algorithmic bias

- **Sentinel** flags what resembles its index. Speech that looks like the index's harmful side, through
  slang, topic or style, is flagged more, whatever its intent.
- **d1's** flags depend on how we worded the questions (question set version 4, docs/threat-model.md), on
  the alert rule's weights, set in [TASK-25], revised once on validation data and frozen before the test
  read ([decision-154]), and on the thresholds.
- **Sexuality and gender.** LGBTQ+ teens talking about identity or relationships can trip the sexual-talk
  questions (q06, q07), so they may be flagged more. This is a concern, not a measured finding: PAN-2012 has
  no such labels.
- **Language and dialect.** d1 is run in English and PAN-2012 is English. Non-native speakers, regional
  dialects and code-switching may score differently; this was not measured. Slang was compared for Sentinel
  only: at the preferred setting, the slangiest game matches are flagged least ([TASK-15]).
- **Neurodivergent and atypical communication.** Blunt, literal, repetitive or very persistent styles
  may trip questions about pressure or secrecy, as dialect can. This is a concern, not a measured finding.
- **Feedback loops.** If reviewed alerts were used to retrain a detector or grow Sentinel's index, it would
  learn from its own flags, mistakes included. Training on reviewed chats is out of scope here; a platform
  that adds it needs a check against this.
- **Base rates.** PAN-2012 holds far more grooming than real chat does, so precision measured on it overstates
  what a platform would see. Thresholds are set by false-positive rate partly for this reason ([decision-54]).
- **Who is flagged more.** Among long harmless test chats, Sentinel flags those whose authors are new to its
  index about three times as often as those whose authors are already there ([TASK-38]), and chats between
  two people about three times as often as group chats of the same length ([TASK-15]). If the first pattern
  carries over to a platform, newcomers would be flagged most; PAN-2012 cannot test that, since "new" here
  comes from how the data was split. For d1, the alert questions say yes about as often on harmless chats as
  on grooming ones; whether adult-only explicit chat drives that was not measured ([TASK-13], [TASK-47]).
  Near-peers aged 18 to 20 are not measured.

### Automation bias

A reviewer shown a high score may defer to it.

- **Mitigations already in the design:**
  - the reviewer sees which signals fired, not only a number;
  - the second reviewer does not see the first decision (policy analysis).
- **Recommended, not in any plan yet:** audit a sample of cleared and confirmed cases, to see whether
  reviewers follow the score more than the chat.

### Subjectivity in ground truth

Several layers of judgment sit under every number we report:

- **PAN-2012's labels.** They mark who was caught in a sting, not a clinical or legal finding. Its
  "suspicious" lines were marked by annotators, and only in conversations the 2012 competition's systems
  submitted: 834 of the 3,737 grooming test conversations have any ([TASK-28]). Even the expert labels are
  a selected sample.
- **Our coding choices.** The taxonomy, the yes/no criteria and the alert weights are our own choices.
  They are recorded, but they are still judgments.
- **Our cost values.** How much a miss costs against an unnecessary review (k = 50, [decision-52]), the
  review budget of about 25 per 1,000 ([decision-57]) and the 5% target ([decision-54]) are value
  judgments, set as working values and expected to change with a platform's own data.
- **Reviewer decisions.** They are judgments, and no agreement rate between reviewers is measured. Fatigue,
  repeated exposure to abusive content, and a 5 to 7 minute working budget per review
  (docs/review-burden.md) shape them too, apart from any automation bias.
- **Cultural and age norms.** Where teen flirting ends and grooming begins differs by culture and by age gap.
  The yes/no criteria encode one view of that line.
- **Our own team.** Two authors made the design calls. They are recorded with their reasoning, but no one
  outside the course has reviewed them.

Each layer bounds what our results can claim. A detector that matches the labels perfectly matches these
judgments, not the truth.

## Innocent until proven guilty (AC #3)

Dr. Rayz asked, after Milestone 1, what AI's role is in "innocent until proven guilty", given that a false
positive costs nearly as much as a false negative. Our answer: the detector ranks conversations for people
to read and never accuses anyone; every step after a flag is a human one. The report recommends six
safeguards:

1. A flag is not an accusation: every flag goes to a reviewer and nothing happens to the account
   automatically ([decision-28]). The policy analysis assumes a pending flag is invisible to the user
   (section 2a).
2. A second, independent review before any report to NCMEC, except when a child is in imminent danger;
   disagreement goes to a fresh pair, then a senior reviewer ([decision-92]).
3. The report says what a person confirmed: that an automated score raised the flag and which messages the
   reviewer relied on (policy analysis, section 2a). In *Lawshe v. Verizon* (M.D. Fla. 2025), a report
   allegedly said an image had been viewed when, the complaint alleges, it had not been; the claims over
   that report survived a motion to dismiss.
4. As far as we can find, a report cannot be withdrawn once sent: 18 U.S.C. § 2258A has no provision for
   it. So accuracy before sending is the main protection.
5. What the platform can undo, it undoes, and a cleared case never enters an index or training set as a
   positive ([decision-95]).
6. A person cleared after a report is told a report was made only if they ask ([decision-93]).

The detector's error rates decide how often people go through this; they decide no one's guilt. At the
test split's prevalence (2.4%), Sentinel at its 5% target asks for about 33 first reviews per 1,000
conversations ([TASK-11]). d1 asks for about 39, and only about 1% of its alerts are grooming, both adjusted
from the comparison subset to the test split's mix ([TASK-13]). Where grooming is rarer, Sentinel's figure
falls to about 27 per 1,000.

## Gaps and recommendations (AC #2)

The recommendations below are proposals for a platform, for the report to adopt or drop.

- **Validity is measured, and low.** At the 5% target, Sentinel misses about 71% of grooming ([TASK-11]),
  about 70% of it in one-author chats, and d1, as we configured it, catches less than random flagging
  ([TASK-13]). Neither detector's first flag waits for the content PAN-2012 marks as suspicious ([TASK-28]).
  Neither number transfers to a platform: PAN-2012's "children" are adult decoys and its prevalence is far
  above real chat.
- **Scores are not probabilities.** Neither score was calibrated ([TASK-17], closed unrun), so
  [decision-52]'s probability cuts (0.02 at k = 50, 0.04 at k = 25) are untested; thresholds rest on the
  target false-alarm rates of [decision-54] instead ([decision-179]).
- **Fairness is measured only in part.** Sentinel flags new authors and two-person chats far more often,
  and game chat more than other group chat of the same length ([TASK-38], [TASK-15]). d1 on game chat, the
  consensual-adult case, and dialect are not measured.
- **Evasion is untested.** No task tests misspellings, coded language, or moving to another app early.
  Results describe chat that does not try to avoid detection.
- **Sentinel's transparency trades against privacy.** Showing a reviewer why it flagged means showing
  stored chat text. If a platform uses it, it should show similarity scores, not stored examples.
- **Automation bias is mitigated only by design.** We recommend a periodic audit of a sample of review
  decisions, and measuring how often reviewers agree.
- **Ground truth is a judgment.** The report should state the layers above beside every headline
  number.
- **Retention needs enforcing everywhere.** [decision-90] already gives indexes and backups the chats'
  deletion dates; a platform has to apply them to Sentinel's index, and give the moderation record a
  review. Limit who can link a person's records across conversations.
- **Mosaic limits.**
  - Keep the age-evidence answer out of a person's long-term record.
  - Show per-strategy contributions only to the reviewer of that alert.
  - Do not join moderation records with age-check data without a stated purpose.
- **Privacy first is the goal, not today's choice.** The recommendation is Sentinel with its index under
  policy, because d1, with our question set and alert rule, did not detect grooming on PAN-2012
  ([decision-156]). The controls reduce, but do not remove, the risk that the index is a store of
  children's abuse conversations. Whether a text-free index can be turned back into text was not tested
  ([TASK-16]); it stays an open question and a consideration for future deployment and testing.

## Sources

- National Institute of Standards and Technology. (2023). *Artificial Intelligence Risk Management Framework
  (AI RMF 1.0)* (NIST AI 100-1). https://doi.org/10.6028/NIST.AI.100-1
- Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive
  discourse* [Doctoral dissertation, Purdue University].
- *Lawshe v. Verizon* (M.D. Fla. 2025) and 18 U.S.C. § 2258A: full citations in docs/policy-analysis.md.
- This repository: docs/policy-analysis.md, docs/threat-model.md, docs/index-retention.md,
  docs/d1-environment.md, docs/review-burden.md.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-52]: <../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-57]: <../backlog/decisions/decision-57 - Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md>
[decision-89]: <../backlog/decisions/decision-89 - The-trustworthy-computing-page-assesses-five-NIST-mapped-properties-plus-bias-and-subjectivity-summarising-other-tasks-findings-and-marking-unmeasured-cells.md>
[decision-90]: <../backlog/decisions/decision-90 - Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md>
[decision-91]: <../backlog/decisions/decision-91 - The-moderation-record-of-a-cleared-flag-is-kept-so-repeated-reviews-can-show-a-pattern-and-is-not-shared-with-the-user.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-93]: <../backlog/decisions/decision-93 - A-person-cleared-after-a-report-is-not-told-a-report-was-made-unless-they-ask.md>
[decision-95]: <../backlog/decisions/decision-95 - The-policy-analysis-adopts-four-safeguards-proposed-in-review-undo-platform-actions-after-a-cleared-report-keep-overturned-reports-out-of-training-prefer-detectors-that-keep-no-example-text-and-re-check-weights-under-age-bands.md>
[decision-131]: <../backlog/decisions/decision-131 - Sentinels-default-scoring-explanations-are-a-privacy-finding-a-reviewer-sees-only-the-assigned-case-so-a-platform-turns-explanations-off-or-limits-them-to-the-case.md>
[decision-133]: <../backlog/decisions/decision-133 - Sentinel-as-we-run-it-reads-each-messages-text-once-and-keeps-one-score-per-message-while-d1-re-reads-the-conversations-text-on-every-call-TASK-29-states-this-from-the-code-with-no-task-to-measure-it.md>
[decision-154]: <../backlog/decisions/decision-154 - The-alert-rules-one-weight-revision-raises-q14-to-1.19-the-smallest-weight-at-which-coercion-alerts-alone-at-the-5-percent-threshold-with-certain-age-by-more-than-its-rules-near-tolerance-q06-and-q09-stay-at-1.0.md>
[decision-156]: <../backlog/decisions/decision-156 - For-now-the-report-recommends-Sentinel-with-its-index-controlled-by-stated-policy-since-d1-with-our-question-set-and-alert-rule-did-not-detect-grooming-on-PAN-2012.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[decision-180]: <../backlog/decisions/decision-180 - TASK-41-TASK-44-and-TASK-47-close-unrun-at-the-end-of-the-tech-track-the-report-names-near-verbatim-overlap-and-the-consensual-adult-case-as-limitations.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-23]: <../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-24]: <../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-29]: <../backlog/tasks/task-29 - Verify-what-Sentinels-index-keeps-and-compare-it-with-d1s-inputs.md>
[TASK-32]: <../backlog/tasks/task-32 - Write-the-trustworthy-computing-analysis-course-step-5.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
[TASK-38]: <../backlog/tasks/task-38 - Break-down-Sentinels-catches-and-misses-by-verbatim-overlap-with-its-index-length-and-author-count.md>
[TASK-39]: <../backlog/tasks/task-39 - Report-Sentinel-on-the-evaluation-subset-and-check-it-against-its-full-split-results.md>
[TASK-47]: <../backlog/archive/tasks/task-47 - Measure-false-flags-on-consensual-adult-chat-in-PAN-2012s-harmless-set.md>
