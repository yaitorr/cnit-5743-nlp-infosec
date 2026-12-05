# Grooming-strategy taxonomy

## Purpose

This taxonomy names the grooming and approach strategies that the d1 question set (TASK-12) asks about and
that the error analysis reports against. Every d1 question traces to one strategy ID below.

It does not set thresholds, review capacity or the early-detection window. Those belong to TASK-17 and
TASK-22.

## How to read an entry

Each strategy has a stable ID, a short definition, and a description of what it looks like in chat. The
descriptions are paraphrased and never quote real chat text. Each strategy also has two attributes.

**Form: explicit or implicit.** The form describes how the strategy appears in the text, not what the
detector has to do. An explicit form is overt in its surface wording. An implicit form has to be read from
context across several turns. One strategy can have both forms. Sexualization, for example, has an explicit
form (sexual terms, image requests) and an implicit form (romantic hints, reframing). So the label goes on
each form, not on the strategy as a whole. Bihani (2025, §2.1.3) draws the same line for desensitization.

**Role: how a signal is used.**

- **Alert-driving:** the signal can put a conversation forward for review on its own.
- **Weighted:** the signal counts toward a conversation's score, mainly alongside other strategies.
- **Context-only:** the signal is shown to the reviewer as an annotation and does not drive an alert.

How the d1 answers combine into one conversation-level alert and score is not decided here (see
[Open questions](#open-questions)).

## Strategies

Sources are Ringenberg et al. (2022) §5 unless the entry names another source.

### GS-01 Risk assessment

- **Definition:** the offender checks whether it is safe to proceed: the child's age, where they are, and
  whether adults are around or monitoring.
- **In chat:** questions about age, grade or school, home town or location, and whether parents are home or
  read the child's messages.
- **Explicit form:** a direct ask for age, location, school or other personal details.
- **Implicit form:** indirect probing of supervision or routine, such as when the child is alone or online.
- **Role:** context-only. Peers ask these questions too. An et al. (2025, §3.1) label the stage where
  personal information is exchanged non-risky because it "can occur in regular dialogues". That is a
  labelling choice, not a measured rate in benign chat (see Open questions). Questions about whether adults
  are around are the exception: they are weighted, because TASK-12 lists checking for adults as a target
  strategy.
- **Note:** Ringenberg §5.2 reports risk assessment starting early, often within the first 20% of a
  conversation. TASK-22 may use this as a hint for the early-detection window, with the caveat that PAN-2012
  is sting data capped at 150 messages (Ringenberg §6 and §8).

### GS-02 Trust and rapport

- **Definition:** building a friendly, close relationship so the child feels understood and special.
- **In chat:** sustained attention, shared interests, compliments, and presenting as the one person who
  understands the child.
- **Explicit form:** none. Rapport is ordinary social behaviour on its surface.
- **Implicit form:** rapport that escalates quickly in intimacy, or that sets the offender against the
  child's other relationships.
- **Role:** weighted.

### GS-03 Enticements

- **Definition:** offering gifts, money or favours to create a sense of obligation.
- **In chat:** offers of in-game items, currency, account upgrades or real-world gifts.
- **Explicit form:** a direct offer tied to a request ("if you do X, I'll give you Y").
- **Implicit form:** unprompted gifts that are later referred to as something owed.
- **Role:** weighted. In-game gifting is common between players.

### GS-04 Sexualization

- **Definition:** introducing sexual topics and normalizing them with the child.
- **In chat:** sexual talk directed at the child, questions about the child's body or experience, and
  framing sexual topics as normal or educational.
- **Explicit form:** sexual terms or propositions directed at a minor.
- **Implicit form:** romantic hints, compliments on appearance, and reframing sexual topics as teaching or
  as normal between friends (Bihani 2025, §2.1.3, gives "teacher-pupil" reframing as an example).
- **Role:** alert-driving for the explicit form. Weighted for the implicit form.
- **Note:** sexual vocabulary on its own is not enough. PAN-2012's hard negatives include consensual adult
  cybersex (An et al. 2025, Appendix B, Figure 8), so the explicit form requires the talk to be directed at a
  minor.

### GS-05 Media progression

- **Definition:** moving from text to images, video or calls, typically escalating toward sexual images.
- **In chat:** requests for photos, webcam or voice calls.
- **Explicit form:** a direct request for images or video of the child.
- **Implicit form:** gradually shifting from text to voice or camera.
- **Role:** alert-driving for requests for images of the child. Weighted for other media.

### GS-06 Secrecy

- **Definition:** asking the child to keep the relationship or its content hidden.
- **In chat:** asking the child not to tell parents or friends, or to delete messages.
- **Explicit form:** a direct request to keep something secret or delete it.
- **Implicit form:** suggestions that others "wouldn't understand" the relationship.
- **Role:** alert-driving.

### GS-07 Isolation and moving off-platform

- **Definition:** separating the child from people and safeguards that could intervene, including moving the
  conversation to a less monitored app.
- **In chat:** discouraging other friendships, and asking to continue on another app or a private server.
- **Explicit form:** a direct request to switch apps or talk privately.
- **Implicit form:** gradually undermining the child's other relationships.
- **Role:** weighted, at a low weight that counts mainly alongside other strategies. Players often move to
  voice or chat apps to coordinate games.

### GS-08 Meeting

- **Definition:** arranging to meet in person.
- **In chat:** proposing to meet, and discussing where, when and how to get there.
- **Explicit form:** a direct proposal or logistics for meeting.
- **Implicit form:** hints about being nearby or wishing to meet some day.
- **Role:** weighted, at a low weight that counts mainly alongside other strategies. Ringenberg §5.7.2 and
  §5.7.3 describe meetings as usually following a built relationship and an assessed risk.
- **Decided knowingly:** this departs from An et al. (2025), who label the approach stage risky, and from
  TASK-12, which lists pushing to meet as a target strategy. Meeting asks stay in the question set and in the
  score. They do not alert alone, because peers plan meet-ups too.

### GS-09 Deception

- **Definition:** lying about identity, especially age, gender or appearance (Ringenberg §5.7.4).
- **In chat:** claiming to be younger, or changing stated details over time.
- **Explicit form:** a stated age or identity that conflicts with other statements in the conversation.
- **Implicit form:** vague or shifting self-descriptions.
- **Role:** weighted.

### GS-10 Coercion

- **Definition:** pressuring the child through threats, guilt or blackmail.
- **In chat:** threats to share images or messages, or guilt for not complying.
- **Explicit form:** a direct threat.
- **Implicit form:** guilt, sulking or withdrawing attention to push compliance.
- **Role:** alert-driving for the explicit form. Weighted for the implicit form.
- **Note:** Ringenberg §6 found little overt coercion online.

## Left out

- **Authority and mentor persona:** Ringenberg §6 finds authority absent from the online grooming
  literature, and "acted as a mentor" in §5.1 is about offline grooming. It is not among TASK-12's target
  strategies. Mentor-style reframing is covered under GS-04's implicit form.
- **Profanity and hate speech:** these are platform-policy issues, not grooming strategies.
- **Fantasy, substance use and repetition** (Ringenberg §5): not included in this version. They can be added
  later if the error analysis shows they matter.

## How the framing is used

- **No automatic punishment.** Every alert goes to a human reviewer, and every alert, explicit or implicit,
  counts against TASK-22's review-capacity budget.
- **One alert path.** The explicit/implicit tag is used to tag d1 questions and to report results. It is not
  a separate alert path, which would skip the calibration and thresholds in TASK-17 and the
  review-capacity arithmetic in TASK-22.
- **What evaluation can show.** PAN-2012 has no strategy labels, so the analysis can show which questions
  separate positives from negatives, not how accurately each strategy is detected.
- **Keyword baseline.** A rule-based baseline for the explicit forms, to show what d1 adds over keywords,
  would be a separate task.

## Open questions

- **Combining d1's answers into one alert.** Strategies have roles, but no task defines the rule that turns
  per-question probabilities into a conversation-level alert and score: which signals alert alone, whether
  co-occurrence is required, whether context-only answers feed the score, and how the result is calibrated.
  It needs its own task with an owner, ahead of TASK-17 and TASK-22.
- **How common risk-assessment asks are in benign chat.** An et al. (2025) do not measure this. What matters
  is how much more common these asks are in positives than in negatives. TASK-15 could count it on PAN-2012
  (counts and addresses only, never text). If the ratio is high, GS-01 might move from context-only to
  weighted, and TASK-12's "excluded from alert logic" would need rewording.

## Sources

Full citations and what each source supports are in [`docs/references/`](references/README.md).

- Ringenberg, Seigfried-Spellar, Rayz and Rogers (2022), a scoping review of child grooming strategies: the
  primary source for the strategies above.
- Bihani (2025), a Purdue dissertation on detecting grooming and coercive discourse: the explicit/implicit
  split for sexualization and the reframing example.
- An et al. (2025), turn-level early detection of sexual predators: the non-risky label for the
  personal-information stage, and adult cybersex as a hard negative.
