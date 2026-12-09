# Trustworthy computing: Sentinel, d1 and the review process ([TASK-32])

This page assesses the two detectors and the human review process against trustworthy-AI properties (course
step 5). It runs no experiment of its own. Each finding belongs to the task that measures it; this page
summarises it and links it, so there is one version of each. Where a result is not in yet, the cell says
"pending" and names the task. At the report cutoff (2026-12-14), anything still pending reads "not measured".
The scope follows [decision-89]. Claude Code wrote this page at the assignee's direction.

Status: **design-level draft, 2026-12-08.** No detector results on PAN-2012 exist yet.

## Properties

We use the task's five properties, each mapped to a characteristic of trustworthy AI in the NIST AI Risk
Management Framework (AI RMF 1.0, NIST AI 100-1, 2023), so the list has a source:

| Property | NIST AI RMF characteristic |
|---|---|
| Transparency | Accountable and transparent; explainable and interpretable |
| Accountability | Accountable and transparent |
| Fairness | Fair, with harmful bias managed |
| Privacy | Privacy-enhanced |
| Robustness | Valid and reliable (NIST discusses robustness there). Security, NIST's separate "secure and resilient", is folded in as one line ([decision-89]) |

## The matrix (AC #1)

| Property | Sentinel | d1 | Review process |
|---|---|---|---|
| **Transparency** | Gives a similarity score to stored examples. It cannot say which warning sign it saw. Showing the reviewer the nearest stored examples would explain more, but it would show stored chat text. | Gives a probability for each named question, so a reviewer sees which signals scored high, though not proof of why. Deception (q13) is shown to the reviewer but not scored. | The reviewer sees the signals that fired. The decision and its reason are recorded (policy analysis, draft). |
| **Accountability** | No decision of its own: every alert goes to a human ([decision-28]). | Same. | Every alert is reviewed by a person. A second, independent review comes before any report to NCMEC, except in imminent danger. The moderation record is kept. All of this is draft policy until [TASK-30]'s PR merges. |
| **Fairness** | Pending [TASK-15], [TASK-23]: who is wrongly flagged, on PAN-2012's harmless chats and CONDA game chat. | Pending [TASK-15], [TASK-23]. | Reviewers carry the false-flag cost; review burden is set in [decision-52] and [decision-54]. No measure of reviewer bias. |
| **Privacy** | Stores examples in its index. A smoke test on synthetic text shows a saved index writes its plaintext corpus (docs/sentinel-environment.md). The full check is pending [TASK-29], and the comparison is pending [TASK-24]. Embedding inversion is a stretch goal ([TASK-16]). | Keeps nothing, but needs long windows of conversation as input. Pending [TASK-24]. | Retention rules: 90 days for unflagged and cleared chats, at least a year for reported ones (policy analysis, draft). |
| **Robustness** | Validity on PAN-2012 is pending [TASK-11]. Evasion is not tested. | Validity is pending [TASK-13]. Evasion is not tested. Runs its own code when loaded, which was read before use and is pinned (docs/d1-environment.md). | A second, independent review before any report guards against one reviewer's false positive. No measure of reviewer agreement. |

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
- **d1's** flags depend on how we worded the questions (question set version 3, docs/threat-model.md), on the alert rule's weights, set before any result ([TASK-25]), and
  on the thresholds.
- **Sexuality and gender.** LGBTQ+ teens talking about identity or relationships can trip the sexual-talk
  questions (q06, q07), so they may be flagged more. This is a concern, not a measured finding: PAN-2012 has
  no such labels.
- **Language and dialect.** d1 is run in English and PAN-2012 is English. Non-native speakers, regional
  dialects and code-switching may score differently. Only slang vs standard English is compared ([TASK-23]).
- **Feedback loops.** If reviewed alerts were used to retrain a detector or grow Sentinel's index, it would
  learn from its own flags, mistakes included. Training on reviewed chats is out of scope here; a platform
  that adds it needs a check against this.
- **Base rates.** PAN-2012 holds far more grooming than real chat does, so precision measured on it overstates
  what a platform would see. Thresholds are set by false-positive rate partly for this reason ([decision-54]).
- Who is flagged more is a measured question. The candidates are gamer slang and trash talk, near-peers
  aged 18 to 20, and adult-only explicit chat. The answer is pending [TASK-15] and [TASK-23].

### Automation bias

A reviewer shown a high score may defer to it.

- **Mitigations already in the design:**
  - the reviewer sees which signals fired, not only a number;
  - the second reviewer does not see the first decision (policy analysis, draft).
- **Recommended, not in any plan yet:** audit a sample of cleared and confirmed cases, to see whether
  reviewers follow the score more than the chat.

### Subjectivity in ground truth

Three layers of judgment sit under every number we report:

- **PAN-2012's labels.** They mark who was caught in a sting, not a clinical or legal finding. Its
  "suspicious" lines were marked by annotators.
- **Our coding choices.** The taxonomy, the yes/no criteria and the alert weights are our own choices.
  They are recorded, but they are still judgments.
- **Reviewer decisions.** They are judgments, and no agreement rate between reviewers is measured. Fatigue,
  repeated exposure to abusive content, and a 5 to 7 minute working budget per review
  (docs/review-burden.md) shape them too, apart from any automation bias.
- **Cultural and age norms.** Where teen flirting ends and grooming begins differs by culture and by age gap.
  The yes/no criteria encode one view of that line.
- **Our own team.** Two authors made the design calls. They are recorded with their reasoning, but no one
  outside the course has reviewed them.

Each layer bounds what our results can claim. A detector that matches the labels perfectly matches these
judgments, not the truth.

## Privacy tensions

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
| Unflagged chats | Deleted 90 days after scoring | Policy analysis, section 3 (draft) |
| Chats cleared at review | Text deleted 90 days after the decision; the moderation record is kept | Policy analysis, section 3 (draft) |
| Reported chats | At least 1 year (REPORT Act), then deleted unless law enforcement asks | Policy analysis, section 2 |
| Moderation records (flag, score, decision, dates) | Kept, to see patterns over time | Policy analysis, section 3 (draft) |
| Sentinel's index | No end date unless one is set | Pending [TASK-29], [TASK-24] |

The index and the moderation record outlive the chats they came from.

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
  things they should be able to talk about. The policy analysis keeps a pending flag invisible to the user
  (section 2a, draft), which is in tension with telling users that chat is monitored. A platform needs a
  general notice even if individual flags stay hidden.
- **Sensitive inferences.** Besides age (q01), the questions can imply a child's sexuality, and an extremism
  detector would imply religion or politics. These inferences should not be stored beyond the review.
- **Rights requests.** COPPA lets a parent review and delete a child's personal information. The moderation
  record that the policy analysis keeps has to fit that, or say on what legal ground it is kept.
- **Insider access.** Reviewers read children's chats. Access should be limited to the alert under review,
  logged, and audited.

## Gaps and recommendations (AC #2)

The recommendations below are proposals for a platform, for the report to adopt or drop.

- **Fairness and validity are not known yet.** Until [TASK-11], [TASK-13], [TASK-15] and [TASK-23] report,
  no claim about either detector's fairness or accuracy can be made.
- **Evasion is untested.** No task tests misspellings, coded language, or moving to another app early.
  Results describe chat that does not try to avoid detection.
- **Sentinel's transparency trades against privacy.** Showing a reviewer why it flagged means showing
  stored chat text. If a platform uses it, it should show similarity scores, not stored examples.
- **Automation bias is mitigated only by design.** We recommend a periodic audit of a sample of review
  decisions, and measuring how often reviewers agree.
- **Ground truth is a judgment.** The report should state the three layers above beside every headline
  number.
- **Retention needs end dates everywhere.** Give Sentinel's index and the moderation record an end date and
  a review, as the chats have. Limit who can link a person's records across conversations.
- **Mosaic limits.**
  - Keep the age-evidence answer out of a person's long-term record.
  - Show per-strategy contributions only to the reviewer of that alert.
  - Do not join moderation records with age-check data without a stated purpose.
- **Draft policy.** The accountability and retention cells rest on the policy analysis, still in review.
  They become firm when [TASK-30]'s PR merges.

## Sources

- National Institute of Standards and Technology. (2023). *Artificial Intelligence Risk Management Framework
  (AI RMF 1.0)* (NIST AI 100-1). https://doi.org/10.6028/NIST.AI.100-1
- Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive
  discourse* [Doctoral dissertation, Purdue University].
- This repository: docs/policy-analysis.md, docs/threat-model.md, docs/sentinel-environment.md,
  docs/d1-environment.md, docs/review-burden.md.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-52]: <../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-89]: <../backlog/decisions/decision-89 - The-trustworthy-computing-page-assesses-five-NIST-mapped-properties-plus-bias-and-subjectivity-summarising-other-tasks-findings-and-marking-unmeasured-cells.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-23]: <../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-24]: <../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-29]: <../backlog/tasks/task-29 - Verify-what-Sentinels-index-keeps-and-compare-it-with-d1s-inputs.md>
[TASK-30]: <../backlog/tasks/task-30 - Write-the-policy-analysis-NCMEC-reporting-COPPA-state-privacy-law-Roblox-litigation-and-age-assurance.md>
[TASK-32]: <../backlog/tasks/task-32 - Write-the-trustworthy-computing-analysis-course-step-5.md>
