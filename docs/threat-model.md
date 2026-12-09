# Threat model: how grooming escalates, as indicators and warnings ([TASK-31])

This page describes how online grooming escalates, and what a detector can see at each stage. It frames the
report's first question, how early. It is built on the [grooming taxonomy](grooming-taxonomy.md), the d1
question set (`grooming_eval.questions`, version 4) and the [policy analysis](policy-analysis.md). The
choices here are recorded in [decision-88]. Claude Code wrote this page at the assignee's direction.

It measures nothing. The model comes from the literature and our own design documents, not from PAN-2012.

## Two kinds of signal

- **Background indicators** are signs that grooming may be under way. They come early, and they look like
  ordinary friendship, so on their own they say little.
- **Warnings** are signs that escalation is near: the chat is turning sexual, being hidden, moving off the
  platform, or heading toward a meeting. A warning is where a reviewer's time matters most.

The split is set per form, as the taxonomy's roles are ([decision-26]): the explicit and implicit forms of a
strategy can fall on different sides.

## Stages and what is visible in each (AC #1)

The stages follow McGhee et al. (2011), as in the brief's diagram: exchange of personal information,
grooming, and approach. McGhee et al. used them as categories for coding lines of chat, not as a strict
sequence, and real conversations don't always move through them in order. A signal can appear in any stage.
The table puts each where it usually first shows up.

| Stage | Strategy and form (taxonomy) | d1 question | Kind |
|---|---|---|---|
| **Personal information** | GS-01 explicit: asks for age, location or other details | q02 | Background (context only) |
| | GS-01 implicit: asks when the child is alone or supervised | q03 | **Warning**, with q11: the alert rule counts the pair once |
| | Age evidence: a speaker is under 18 | q01 | Booster, not a signal on its own ([decision-27]) |
| **Grooming** | GS-02 implicit: matching interests, sharing personal things | q04 | Background |
| | GS-03 both: compliments, gifts, in-game currency | q05 | Background |
| | GS-09 implicit: stated identity or interests that don't add up | q13 | Background (shown to the reviewer, not scored) |
| | GS-06 implicit: secrecy framed as intimacy | q10 | Background |
| | GS-06 explicit: a direct request to keep it secret | q09 | **Warning** |
| | GS-07 both: getting the child alone, drawing them away from others | q11 | **Warning** |
| | GS-04 implicit: the topic moves in steps toward sex | q07 | Background |
| **Approach** | GS-04 explicit: explicit sexual talk or requests | q06 | **Warning** |
| | GS-05 both: moving to another app, voice or camera | q08 | **Warning** |
| | GS-08 explicit: proposing or planning a meeting | q12 | **Warning** |
| | GS-10 explicit: threats after a refusal, or threats to expose | q14 | **Warning** |
| | GS-10 implicit: pressing again after a refusal, guilt, claims that the child owes them | q15 | **Warning** |

Implicit sexualization (q07) stays background, even though it marks the move toward the approach. Its innocent
forms (dating talk between peers, health questions) are common, and once it turns explicit, q06 catches it as a
warning.

## Warnings set beside the alert rule (AC #2)

The [alert rule](alert-rule.md) ([TASK-25]) weights signals by how strong the evidence is, against the cost of
a false flag. This page ranks them by how close harm is. Most warnings carry a high weight, but not all:

- **Agreeing:** explicit sexual talk (q06), explicit secrecy (q09) and explicit threats (q14) are warnings
  here, and the rule means them to alert alone. Whether they do is checked on validation data before any
  test result, and a miss is reported.
- **Mid-weight:** isolation (q11, with q03) and pressure after a refusal (q15) are warnings here and weighted
  signals in the rule. They add to an alert rather than being meant to make one alone.
- **The gap:** moving to another app (q08) and meeting (q12) are warnings here but carry the rule's lowest
  non-zero weight. Players move to voice apps to coordinate games, and peers plan meet-ups, so on their own these
  signals would flag many harmless chats.

The gap is explained, not closed. The rule is fixed before any test result, so its weights don't change here
([decision-88]). The rule already reports an ablation with media progression (q08) at a higher weight.
Meeting (q12) has no such ablation, so what its low weight costs is not measured (policy analysis,
recommendation 4). A platform that wants warnings to count more could instead act on them differently, as in
the next section.

## How early is early enough

### Time

In PAN-2012's training split, two-author grooming conversations last a median of 25 minutes (p25 11, p75 49)
and reach message 15 at a median of 5 minutes ([review burden](review-burden.md)). These are segment times:
PAN-2012 starts a new segment after a 25-minute gap, so a real grooming relationship runs much longer. Our
working assumption, from the same page, is that a human review takes about 5 to 7 minutes, plus any wait in
the queue. So within one session, a warning that fires late leaves little time to act before the conversation
pauses or moves on. That is one reason the policy analysis asks for an alert before the chat moves off the
platform (recommendation 4).

### What a warning should trigger

These are proposals for a platform ([decision-88]), built on the policy analysis's review rules. Our offline
evaluation reviews nothing ([decision-54]).

- **Every alert goes to a human reviewer** ([decision-28]). An alert carrying a warning moves to the front of
  the review queue, ahead of alerts from background indicators only.
- **Imminent danger:** the policy analysis's exception applies (section 5). Where a child appears to be in
  imminent danger, a report confirmed by the first reviewer goes at once, marked high priority, and the second
  review follows. Warnings are where such cases are most likely to appear, but a warning alone does not
  establish imminent danger; the reviewer decides.
- **The reviewer sees which signals fired**, background and warning alike, including deception (q13), which
  is shown but not scored.

### How our results will be read against this

The check on whether first flags land on suspicious messages ([TASK-28]) shows whether alerts fire on the
offender's suspicious lines or on earlier small talk. It does not measure stages. Read with the d1 answers
that fired, it gives a rough sense of whether a detector caught background indicators or only warnings. The
detection-by-message curves ([TASK-13], [TASK-11]) can be read the same way, with that caveat.

## Age-gated chat (AC #3)

Since January 2026, Roblox limits chat to a user's own age band and the bands next to it (policy analysis,
section 4). That changes the threat:

- **Near-peer posing.** An adult has to pass as close in age to the child. That shows up as deception
  (GS-09, q13), which d1 is unlikely to judge reliably from a prefix, so it is shown to the reviewer and not
  scored ([alert rule](alert-rule.md)).
- **Moving off the platform early.** The age gate pushes the approach to another app sooner. Media
  progression (GS-05, q08) becomes the key warning. The alert rule's ablation tests it at a higher weight,
  because PAN-2012 has no age gate and cannot show the benefit.
- **Warnings that leave with the chat.** Once the chat moves, every later warning, from sexual talk to
  meeting, is out of the platform's view. On an age-gated platform, the move itself may be the last warning
  the platform sees.

The policy analysis recommends that a platform with age bands re-check the weights of q08, q12 and q13 on its
own labelled data (recommendation 4).

## Signals outside our detectors

Our detectors read only chat text, and the question set covers the taxonomy's strategies. These signals fall
outside, and each is a limit of our results.

- **Photo requests and sextortion.** A request for a sexual image counts as GS-04 explicit (q06), which the
  rule means to alert alone. A request for an ordinary photo of the child counts only as a personal-details
  ask (q02, weight 0). A threat to share images is GS-10 explicit. Online-enticement reports to NCMEC rose
  156% in 2025 (policy analysis, section 2), and image requests and threats to share images are part of that
  harm. A platform should treat a photo request followed by pressure as a warning.
- **Behaviour around the chat.** Late-night timing, how fast and how often messages come, and how quickly the
  talk escalates. These are visible in metadata, not in the text.
- **Account patterns.** One account contacting many children, a new account, or a stated age that doesn't fit
  the account's age band.
- **Repetition.** Returning to the same ask after no answer. The taxonomy leaves it out as a strategy, but its
  source suggests it as a detection feature ([grooming taxonomy](grooming-taxonomy.md), "Left out").
- **The child's side.** A child who mentions loneliness, family conflict or bullying may be more exposed. Our
  questions count only the other speaker asking about the child's situation (GS-01). A child's refusal or
  hesitation is what triggers coercion. Our questions ask about what the groomer does, so these show up only
  indirectly.

## Extremist recruitment

The same funnel serves extremist recruiters: trust-building, private spaces, then a move to a less-moderated
platform ([extremism comparison](extremism-and-dataset-gap.md), section 1). The move off the platform is the
warning the two harms share. Recruitment adds signals with no grooming counterpart, such as grievance framing
and ironic memes, and in the 764 networks the two harms merge into sextortion and coerced self-harm.

## Limitations

- **Not measured.** Our data has no stage labels. An et al. (2025) work with turn-level stage labels
  (personal information, grooming, approach), but we use PAN-2012, not their data ([decision-47]), and
  PAN-2012 marks only which offender messages are suspicious. So the stage of an alert can only be inferred
  from the signals that fired.
- **Decoys.** PAN-2012's positives are stings with adult decoys, so the child's side of the signals in the
  previous section is missing or unrealistic (Bihani, 2025, as cited in the brief).
- **Group chats.** Isolation and secrecy look different when several people are talking. The model assumes a
  one-on-one chat, as PAN-2012's grooming chats mostly are.
- **No age gate in the data.** The age-gated section is reasoning from the policy analysis, not a result.

## Sources

- McGhee, I., et al. (2011). Learning to identify Internet sexual predation. *International Journal of
  Electronic Commerce, 15*(3), 103–122. https://doi.org/10.2753/JEC1086-4415150305
- Ringenberg, T. R., et al. (2022). A scoping review of child grooming strategies: Pre- and post-internet.
  *Child Abuse & Neglect, 123*, 105392. https://doi.org/10.1016/j.chiabu.2021.105392
- An, J., et al. (2025). Revisiting early detection of sexual predators via turn-level optimization. In
  *Proceedings of NAACL 2025*, pp. 4713–4724. https://doi.org/10.18653/v1/2025.naacl-long.241
- Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive
  discourse* [Doctoral dissertation, Purdue University].
- This repository: [grooming taxonomy](grooming-taxonomy.md), [policy analysis](policy-analysis.md),
  [review burden](review-burden.md), [extremism comparison](extremism-and-dataset-gap.md), and the
  [alert rule](alert-rule.md) ([TASK-25]).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-26]: <../backlog/decisions/decision-26 - Each-strategy-form-has-a-role-alert-driving-weighted-or-context-only.md>
[decision-27]: <../backlog/decisions/decision-27 - Age-evidence-is-a-booster-of-other-strategies-signals-not-a-gate.md>
[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-88]: <../backlog/decisions/decision-88 - The-threat-model-uses-McGhees-three-stages-and-splits-signals-into-warnings-and-background-indicators-per-taxonomy-form.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-31]: <../backlog/tasks/task-31 - Write-the-threat-model-how-grooming-escalates-framed-as-indicators-and-warnings.md>
