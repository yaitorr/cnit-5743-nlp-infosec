1\. Introduction \& Purpose

Define the goal of the taxonomy: The primary objective of this taxonomy is to establish a rigorous, standardized operational baseline for how the AI-assisted safety architecture detects and flags potential child grooming in gaming chat environments. Because predatory communication rarely manifests as an isolated, self-evident violation from the outset, automated systems cannot rely on a single detection method.



Core Classification Split: To balance early intervention with operational feasibility, this framework splits chat log detections into two distinct operational categories: \*\*explicit violations\*\* and \*\*inferred risk of violation\*\*. Explicit violations capture overt policy breaches that are identifiable on an utterance level, whereas inferred risks capture communication patterns that unfold across multi-turn exchanges and require ongoing contextual tracking before an interaction escalates or migrates off-platform



2\. Category A: Explicit Detections

Definition: Direct violations of platform safety policies. These represent objective, overt statements or lexical tokens that leave no room for subjective interpretation and violate clear platform ground rules. Because their harmful or prohibited nature is directly observable in the surface form of the language, they can be reliably captured using deterministic rule-based filters, regular expressions, blacklists, or basic keyword and pattern matching.



Examples to Include:

Overt Requests for Personally Identifiable Information (PII):Direct solicitations for sensitive contact or locating details, including phone numbers, physical residential addresses, social security data, or specific school names.

Direct Propositions to Meet In Person: Explicit physical contact proposals or offline rendezvous solicitations, such as stating "let’s meet IRL tomorrow" or detailing logistics to travel and meet face-to-face.

Explicitly Prohibited Vocabulary: Outright deployment of blacklisted profanity, non-consensual sexual terms, overt hate speech, or banned illicit strings that violate absolute platform community guidelines.

Policy Action: Because explicit flags exhibit near-zero semantic ambiguity and high confidence, they should trigger immediate high-priority administrative alerts for immediate trust and safety escalation, eliminating the need to wait for multi-turn pattern accumulation.



3\. Category B: Inferred Detections

Definition: Behavioral patterns and conversational tactics that suggest grooming or malicious intent over time. Inferred detections represent the primary domain where natural language processing (NLP) and decision models provide essential value, capturing subtle, context-dependent communicative strategies that evade simple keyword scanners. These behaviors resemble ordinary digital socialization in isolation, meaning predatory intent must be inferred from discourse flow, participant roles, and evolving conversational dynamics.



Examples to Include:

Age/Power Dynamics: subtle, informal inquiries designed to establish an age disparity or generational authority (e.g., casually asking "how old are you?" or probing maturity to adopt an older mentorship or authoritative persona).

Isolation Tactics \& Off-Platform Migration: Gradual attempts to sever a minor's connection to protective peers or platform safeguards, specifically encouraging the user to transition the dialogue to unmonitored external communications (e.g., Discord, Snapchat, or private voice servers) where platform visibility is lost.

Boundary Testing: Incrementally testing compliance and escalating emotional intimacy or personal questioning (e.g., probing parental supervision, offering in-game gifts to induce obligation, or sharing veiled compliments to gauge receptiveness to rule-breaking).



Policy Action: Rather than acting on a single keyword strike—which risks misinterpreting harmless gaming banter—inferred flags require deep semantic understanding and rely on a cumulative risk score or calibrated probability output by the model. Interactions crossing defined risk thresholds are flagged for human moderator review to verify behavioral context before any punitive action is taken



4\. Justification: Why This Framing Matters

Controlling Human Review Burden: Separating explicit from inferred signals directly dictates platform moderation workload. Explicit violations are high-confidence and can be safely automated or routed directly to enforcement queues. In contrast, inferred flags operate in an ambiguous space where harmless gamer communication—such as squad coordination, competitive trash talk, or sharing Discord handles for gaming matches—can easily trip oversensitive detectors. Treating every ambiguous turn as an incident would overwhelm human moderation teams with massive false-positive volumes.



Calibrating Intervention Thresholds: By framing inferred detections around cumulative, calibrated confidence scores rather than binary alarms, the system enables platforms to establish empirically tuned intervention thresholds. This allows safety teams to optimize the operational trade-off between early detection latency (catching predatory behavior before off-platform migration occurs) and false-positive rates (avoiding unwarranted surveillance and wrongful moderation of innocent children’s private conversations). This defense directly establishes the empirical evaluation criteria needed for the tuning and testing phases in TASK-22.

