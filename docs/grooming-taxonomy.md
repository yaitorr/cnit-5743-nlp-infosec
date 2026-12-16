# Grooming-strategy taxonomy

## Purpose

This taxonomy names the grooming and approach strategies that the d1 question set ([TASK-12]) asks about and
that the error analysis reports against. Every d1 question traces to one strategy ID below.

It does not set thresholds, review capacity or the early-detection window. Those belong to [TASK-22]
(calibration, planned in [TASK-17], closed unrun: [decision-179]).

## How to read an entry

Each strategy has a stable ID, a short definition, and a description of what it looks like in chat. The
descriptions are paraphrased and never quote real chat text. Each strategy has one or two forms, and each
form has a role.

**Form: explicit or implicit.** The form describes how the strategy appears in the text, not what the
detector has to do. An explicit form is overt in its surface wording. An implicit form has to be read from
context across several turns. One strategy can have both forms. Sexualization, for example, has an explicit
form (sexual terms, image requests) and an implicit form (romantic hints, reframing). So the label goes on
each form, not on the strategy as a whole. Ringenberg et al. (2022, §5.4) draw this line for sexualization
(direct versus gradual), and Bihani (2025, §2.1.3) draws the same line for desensitization.

**Role: how a signal is used.** The role is set per form, not per strategy, because the two forms of one
strategy can carry very different risk. A d1 question therefore traces to a strategy ID and a form.

- **Alert-driving:** the signal can put a conversation forward for review on its own.
- **Weighted:** the signal counts toward a conversation's score, mainly alongside other strategies.
- **Context-only:** the signal never contributes to the score on its own. It is shown to the reviewer as an
  annotation.

**Age evidence is a booster, not a gate.** A stated or inferred age (from GS-01) is not a strategy and does
nothing alone, but when another strategy's signal is present it raises that signal's weight. It is not a
precondition that must be met before other signals can alert: risk assessment starts early (Ringenberg et
al. 2022, §5.2), so the age answer may not have arrived when another signal appears, and a gate would delay
or suppress those alerts. With no age evidence, the other signals still count, just lower. This is the one
stated exception to "context-only never changes the score": age may change how much other signals count.
Under a booster, "alert-driving" means a weight high enough to cross the review threshold alone, so the line
between alert-driving and weighted is a matter of weight. [TASK-25] sets the weights.

How the d1 answers combine into one conversation-level alert and score is not decided here. That is [TASK-25]
(see [Open questions](#open-questions)).

## Strategies

Each entry cites the section of Ringenberg et al. (2022) that its definition comes from. The "in chat"
descriptions paraphrase the behaviours the paper reports; none quote chat text. Where an entry draws on
another source, it says so.

### GS-01 Risk assessment

- **Definition:** the offender checks whether it is safe to proceed: reassurance about the age gap, where
  the child is and what their home environment is like, whether the child will tell someone, the parents'
  schedule, and whether the "child" is an undercover officer (§5.2, §6).
- **In chat:** questions about age, location and home, when parents are around, and whether the child would
  tell anyone.
- **Explicit form:** a direct ask for age, location or other personal details.
- **Implicit form:** indirect probing of supervision, routine or disclosure: when the child is alone, when
  parents are around, and whether the child would tell anyone.
- **Role:** explicit: context-only, except that age evidence acts as a booster (see "How to read an
  entry"). Peers ask these questions too. An et al. (2025, §3.1) label the stage where personal information
  is exchanged non-risky because it "can occur in regular dialogues". That is a labelling choice, not a
  measured rate in benign chat (see Open questions). Implicit: weighted, because [TASK-12] lists checking
  whether adults are around as a target strategy. In the policy lead's judgement, asking whether a child
  would tell anyone is also rare between peers.
- **Note:** risk assessment starts early, often within the first 20% of a conversation (Black et al., 2015)
  or the first 2 hours (Williams et al., 2013) (§5.2). [TASK-22] may use this as a hint for the
  early-detection window, with the caveat that PAN-2012 is sting data capped at 150 messages (§6, §8).
  §8 also advises looking for "seemingly innocuous questions related to the minor's environment or
  validation of identity", which is why these asks stay visible to the reviewer as context.

### GS-02 Trust

- **Definition:** gaining the child's trust and cooperation by establishing mutual interests and experiences
  (§5.3).
- **In chat:** explicitly aligning with the child's interests, and self-disclosure by the offender.
- **Explicit form:** none. Shared interests and self-disclosure are ordinary social behaviour on the surface.
- **Implicit form:** alignment with every interest the child mentions, together with personal disclosures
  that invite the child to disclose in return.
- **Role:** implicit: weighted.

### GS-03 Enticements

- **Definition:** non-forceful inducements that build a "special relationship" with the child (§5.1).
  Offline these include games, gifts, bribes and privileges. Online, groomers use acts analogous to
  privileges.
- **In chat:** flattery and compliments on appearance and personality, empathy and support, help with
  homework, and expressions of exclusivity. Offers of in-game items or currency are the online counterpart
  of gifts.
- **Explicit form:** a direct offer of a gift or favour.
- **Implicit form:** sustained flattery, support and claims that the relationship is special.
- **Role:** both forms: weighted. Compliments and in-game gifting are common between players.

### GS-04 Sexualization

- **Definition:** introducing sexual content into the relationship, either directly or gradually to push
  boundaries (§5.4).
- **In chat:** questions moving from innocuous topics to the child's sexual history, sexual compliments, mild
  sexual suggestions, the offender describing past sexual experiences, returning to sexual topics
  repeatedly, and requests for sexual images or webcam sessions (§5.4). Image requests can start innocuous
  and turn more graphic as sexual talk is introduced (§6).
- **Explicit form:** the direct style the paper describes, where sexual intent is made known quickly:
  sexual propositions directed at a minor, and requests for sexual images of the child.
- **Implicit form:** gradual sexualization: innocuous questions that lead toward sexual ones, mild
  suggestions, and excuses or justifications, including framing sexual content as teaching (§5.4; Bihani
  2025, §2.1.3, gives "teacher-pupil" reframing as an example).
- **Role:** explicit: alert-driving. Implicit: weighted.
- **Notes:** Ringenberg's own split between direct and gradual sexualization is the explicit/implicit split
  used here. Fantasy (§5.5), such as cybersex and explicit sexual talk, is treated as part of this entry.
  Sexual vocabulary on its own is not enough: PAN-2012's hard negatives include consensual adult cybersex
  (An et al. 2025, Appendix B, Figure 8). Age evidence boosts the explicit form's weight rather than gating
  it, so explicit sexual talk without age evidence still counts, and adult cybersex is handled by its lower
  weight, not by exclusion. Whether such chats cross the review threshold is an empirical question for
  [TASK-15] and [TASK-23]. Bihani's PAN-2012 annotation protocol (2025, p. 67) labels grooming only when an age
  discrepancy is stated or can be inferred, which is why age matters to this signal. The same booster applies
  to the explicit forms of GS-06 and GS-10. [TASK-25] sets the weights.

### GS-05 Media progression

- **Definition:** moving the conversation from where it started, such as a chat room or social media, to
  other mediums such as direct messages, webcams or phones (§5.7.3). Talking on several platforms helps the
  offender avoid detection, keep up constant conversation and build a closer bond.
- **In chat:** asks to continue on another app, a private server, a video call or by phone.
- **Explicit form:** a direct request to switch apps or mediums.
- **Implicit form:** gradually shifting from text to voice or camera.
- **Role:** both forms: weighted, at a low weight that counts mainly alongside other strategies. Players
  often move to voice or chat apps to coordinate games.

### GS-06 Secrecy

- **Definition:** mutual secrecy, framed as intimacy, that keeps the child from telling anyone (§5.6).
  Online, the paper finds coercion was not needed to keep the secret, because victims themselves wanted the
  relationship kept secret.
- **In chat:** asking the child not to tell parents or friends, and presenting the secret as part of
  what makes the relationship special.
- **Explicit form:** a direct request to keep the relationship or its content secret.
- **Implicit form:** secrecy framed as intimacy, without a direct request.
- **Role:** explicit: alert-driving. Implicit: weighted, like the other implicit forms: online, victims
  themselves often wanted the relationship kept secret (§5.6), and peers keep secrets from parents too.

### GS-07 Isolation

- **Definition:** separating the child from family and others who could intervene (§5.7). Online, offenders
  convinced the child to isolate themselves physically and emotionally while talking, to emphasize the
  exclusivity of the relationship.
- **In chat:** asking the child to be alone or somewhere private while they talk, and emphasizing that the
  relationship is exclusive.
- **Explicit form:** a direct request that the child be alone or keep others away during the conversation.
- **Implicit form:** gradually drawing the child away from family and friends.
- **Role:** both forms: weighted.

### GS-08 Meeting

- **Definition:** arranging to meet in person (§5.7.2). Online, offenders generally scheduled a meeting once
  a relationship was established and the risk had been assessed. The stated purpose was either explicitly
  sexual or innocuous. Many scheduled meetings never took place, and discussing them served as fantasy.
- **In chat:** proposing to meet, and discussing where, when and how to get there.
- **Explicit form:** a direct proposal to meet, or concrete logistics for a meeting. A proposal is overt in
  its wording whatever its stated purpose.
- **Implicit form:** none. A sexual purpose is a GS-04 signal appearing alongside the meeting, so whether a
  meeting counts more when it follows sexualization is a co-occurrence question for [TASK-25].
- **Role:** explicit: weighted, at a low weight that counts mainly alongside other strategies, because
  meetings usually follow a built relationship and an assessed risk (§5.7.2).
- **Decided knowingly:** this departs from An et al. (2025), who label the approach stage risky, and from
  [TASK-12], which lists pushing to meet as a target strategy. Meeting asks stay in the question set and in the
  score. They do not alert alone, because peers plan meet-ups too.

### GS-09 Deception

- **Definition:** lying to the child (§5.7.4): about interest in shared activities, and about real-world
  identity such as age, gender and appearance, including fake profiles, false videos and stolen images.
- **In chat:** claimed interests or a stated age, gender or appearance that later statements contradict.
- **Explicit form:** none. A single stated age, gender or appearance is not deceptive on its face. A stated
  age is a GS-01 context signal.
- **Implicit form:** a stated identity that conflicts with other statements across the conversation, and
  feigned interest in the child's activities. Both need several turns to see.
- **Role:** implicit: weighted.

### GS-10 Coercion

- **Definition:** pressure applied when the child resists, ranging from implied to explicit threats (§5,
  "Coercion", after §5.7.5). Online, coercion was rare. Guilt and peer pressure were used when a child
  showed no interest in sexual activity online.
- **In chat:** guilt-tripping or peer pressure after the child refuses, and threats.
- **Explicit form:** a threat tied to the child's refusal, or a threat to expose the child or the
  relationship. A threat of in-game harm, common in competitive trash talk, does not count.
- **Implicit form:** guilt and peer pressure after a refusal.
- **Role:** explicit: alert-driving. Implicit: weighted.

## Left out

- **Authority** (§5.7.1): §6 finds authority absent from the online grooming literature, probably because
  online groomers are mostly strangers with no prior power over the child. "Acted as a mentor" in §5.1 is
  about offline grooming. It is not among [TASK-12]'s target strategies. The teaching-framed case is
  covered under GS-04's implicit form.
- **Substance use as a tool** (§5, after §5.7.5): §6 finds it absent from online grooming. The authors posit
  that online talk about alcohol serves risk assessment (GS-01).
- **Repetition** (§5.7.5): repeating unanswered questions, exaggerated punctuation, and returning to sexual
  topics. It is a way of carrying out other strategies, not a strategy of its own. Returning to sexual topics
  is covered under GS-04. §8 suggests that repetition, time spent on a strategy and where a strategy falls in
  a chat may all be useful detection features, which the error analysis can look at.
- **Fantasy** (§5.5): folded into GS-04.
- **Profanity and hate speech:** these are platform-policy issues, not grooming strategies.

## How the framing is used

- **No automatic punishment.** Every alert goes to a human reviewer, and every alert, explicit or implicit,
  counts against [TASK-22]'s review-capacity budget.
- **One alert path.** The explicit/implicit tag is used to tag d1 questions and to report results. It is not
  a separate alert path, which would skip the thresholds and the review-capacity arithmetic in
  [TASK-22].
- **What evaluation can show.** PAN-2012 has no strategy labels, so the analysis can show which questions
  separate positives from negatives, not how accurately each strategy is detected.
- **Keyword baseline.** A rule-based baseline for the explicit forms, to show what d1 adds over keywords,
  would be a separate task.

## Open questions

- **Combining d1's answers into one alert.** Forms have roles, but this document does not define the rule
  that turns per-question probabilities into a conversation-level alert and score: the weights, how much age
  evidence boosts other signals, whether co-occurrence is required, and how the result is calibrated.
  It is now [TASK-25], which [TASK-13] (AC #2) depended on. It also settles co-occurrence questions
  such as a meeting after sexualization (GS-08).
- **How common risk-assessment asks are in benign chat.** An et al. (2025) do not measure this. What matters
  is how much more common these asks are in positives than in negatives. [TASK-25]'s ablation (AC #3) tests
  this on d1's outputs, by comparing results with and without GS-01's explicit form as a weighted input. A
  direct count on PAN-2012 (counts and addresses only, never text) would answer the same question without
  running a detector, but no task asks for it. If promoting the form helps, [TASK-12] AC #2 would need
  rewording.

## Sources

Full citations and what each source supports are in [`docs/references/`](references/README.md).

- Ringenberg, Seigfried-Spellar, Rayz and Rogers (2022), a scoping review of child grooming strategies: the
  primary source for every strategy definition above, cited by section.
- Bihani (2025), a Purdue dissertation on detecting grooming and coercive discourse: the explicit/implicit
  split for sexualization and the reframing example.
- An et al. (2025), turn-level early detection of sexual predators: the non-risky label for the
  personal-information stage, and adult cybersex as a hard negative.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-12]: <../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-22]: <../backlog/tasks/task-22 - Frame-the-review-burden-and-operating-threshold.md>
[TASK-23]: <../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
