---
id: decision-80
title: >-
  The validation carve-out and the evaluation subset draw with one salted hash
  rule, hash_order; a carve-out group's key is its smallest conversation id
date: '2026-12-08T20:08:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-72 ranks the carve-out's author groups by 'SHA-256 of a group key' without fixing the formula; TASK-11's first implementation used the hex digest of SALT + key with no separator. decision-77 (TASK-35's evaluation subset) ranks ids by the first 8 bytes, big-endian, of SHA-256 over salt, a NUL byte and the id, ties by id. Two rules for the same job read as an accident, and the unseparated one lets salt 'ab' with id 'c' hash like salt 'a' with id 'bc'. Neither had drawn a sample. The group key (smallest id) and half-up rounding had been settled in code only (TASK-11 architectural review). Yai chose to unify, 2026-12-08.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
grooming_eval.data.hash_order.hash_order(salt, ids) is the one rule: ids ranked by the first 8 bytes (big-endian) of SHA-256 over the UTF-8 salt, a NUL byte and the UTF-8 id, ties broken by the id; a repeated id raises. carve_out ranks each label's author groups by hash_order(SALT, keys), where a group's key is its smallest conversation id, and takes the first floor(share * n + 0.5). SALT becomes grooming-eval/validation/v2 (v1, the unseparated hex digest, never drew a sample). TASK-35's evaluation subset uses the same function with its own salts. Everything else in decision-72 stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One function to explain and test; the carve-out and the subset differ only by salt. TASK-35 adds the identical module (same path, same content) and imports hash_order from it, so the two branches merge without conflict. Changing the rule, the key or the salt after a run redraws the sample and needs a new decision. The key is order-independent: any member's id would change with input order, the smallest does not.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep both formulas and note the difference in decisions 72 and 77: no code change, but two rules for one job. Move the carve-out's formula into decision-77's module: couples the dataset-agnostic carve-out to a PAN-specific subset module. Key a group by its largest id or by a sorted join of its ids: equally stable, no advantage.
<!-- SECTION:ALTERNATIVES:END -->

