# Grooming-strategy taxonomy: explicit versus inferred detections

## Introduction and purpose

### Goal

The primary objective of this taxonomy is to establish a rigorous, standardized operational baseline for how the AI-assisted safety architecture detects and flags potential child grooming in gaming chat environments. Because predatory communication rarely manifests as an isolated, self-evident violation from the outset, automated systems cannot rely on a single detection method.

### Core classification split

To balance early intervention with operational feasibility, this framework splits chat log detections into two distinct operational categories: **explicit violations** and **inferred risk of violation**. Explicit violations capture overt policy breaches that are identifiable on an utterance level, whereas inferred risks capture communication patterns that unfold across multi-turn exchanges and require ongoing contextual tracking before an interaction escalates or migrates off-platform.

## Category A: explicit detections

### Definition

Direct violations of platform safety policies. These represent objective, overt statements or lexical tokens that leave no room for subjective interpretation and violate clear platform ground rules. Because their harmful or prohibited nature is directly observable in the surface form of the language, they can be reliably captured using deterministic rule-based filters, regular expressions, blacklists, or basic keyword and pattern matching.

### Examples

- **Overt requests for personally identifiable information (PII):** Direct solicitations for sensitive contact or locating details, including phone numbers, physical residential addresses, social security data, or specific school names.
- **Direct propositions to meet in person:** Explicit physical contact proposals or offline rendezvous solicitations, such as stating "let’s meet IRL tomorrow" or detailing logistics to travel and meet face-to-face.
- **Explicitly prohibited vocabulary:** Outright deployment of blacklisted profanity, non-consensual sexual terms, overt hate speech, or banned illicit strings that violate absolute platform community guidelines.

### Policy action

Because explicit flags exhibit near-zero semantic ambiguity and high confidence, they should trigger immediate high-priority administrative alerts for immediate trust and safety escalation, eliminating the need to wait for multi-turn pattern accumulation.

## Category B: inferred detections

### Definition

Behavioral patterns and conversational tactics that suggest grooming or malicious intent over time. Inferred detections represent the primary domain where natural language processing (NLP) and decision models provide essential value, capturing subtle, context-dependent communicative strategies that evade simple keyword scanners. These behaviors resemble ordinary digital socialization in isolation, meaning predatory intent must be inferred from discourse flow, participant roles, and evolving conversational dynamics.

### Examples

- **Age/power dynamics:** Subtle, informal inquiries designed to establish an age disparity or generational authority (e.g., casually asking "how old are you?" or probing maturity to adopt an older mentorship or authoritative persona).
- **Isolation tactics and off-platform migration:** Gradual attempts to sever a minor's connection to protective peers or platform safeguards, specifically encouraging the user to transition the dialogue to unmonitored external communications (e.g., Discord, Snapchat, or private voice servers) where platform visibility is lost.
- **Boundary testing:** Incrementally testing compliance and escalating emotional intimacy or personal questioning (e.g., probing parental supervision, offering in-game gifts to induce obligation, or sharing veiled compliments to gauge receptiveness to rule-breaking).

### Policy action

Rather than acting on a single keyword strike—which risks misinterpreting harmless gaming banter—inferred flags require deep semantic understanding and rely on a cumulative risk score or calibrated probability output by the model. Interactions crossing defined risk thresholds are flagged for human moderator review to verify behavioral context before any punitive action is taken.

## Justification: why this framing matters

### Controlling human review burden

Separating explicit from inferred signals directly dictates platform moderation workload. Explicit violations are high-confidence and can be safely automated or routed directly to enforcement queues. In contrast, inferred flags operate in an ambiguous space where harmless gamer communication—such as squad coordination, competitive trash talk, or sharing Discord handles for gaming matches—can easily trip oversensitive detectors. Treating every ambiguous turn as an incident would overwhelm human moderation teams with massive false-positive volumes.

### Calibrating intervention thresholds

By framing inferred detections around cumulative, calibrated confidence scores rather than binary alarms, the system enables platforms to establish empirically tuned intervention thresholds. This allows safety teams to optimize the operational trade-off between early detection latency (catching predatory behavior before off-platform migration occurs) and false-positive rates (avoiding unwarranted surveillance and wrongful moderation of innocent children’s private conversations). This defense directly establishes the empirical evaluation criteria needed for the tuning and testing phases in TASK-22.

## Sources

Full citations and what each source supports are in [`docs/references/`](references/README.md).

- Ringenberg, Seigfried-Spellar, Rayz and Rogers (2022), a scoping review of child grooming strategies: the primary source for the strategies this taxonomy is built from (TASK-21).
- Bihani (2025), a Purdue dissertation on detecting grooming and coercive discourse: a secondary source that regroups the strategies into six categories.
- An et al. (2025), turn-level early detection of sexual predators: cited in TASK-12 for the treatment of age and location questions in the d1 question set.
