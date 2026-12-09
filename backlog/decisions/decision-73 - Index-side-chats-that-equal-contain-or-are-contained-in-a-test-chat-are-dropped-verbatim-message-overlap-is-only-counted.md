---
updated_date: '2026-12-08T15:18:51Z'
id: decision-73
title: >-
  Index-side chats that equal, contain or are contained in a test chat are
  dropped; verbatim message overlap is only counted
date: '2026-12-08T14:49:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11 AC #1 requires that the index hold no test conversation or near-duplicate of one. The loader only refuses duplicate ids, and PAN-2012 splits long chats into segments. Removing index messages that appear verbatim in test would change the index using test text and would treat validation differently. Chosen by Yai, 2026-12-08.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
An index-side conversation is dropped when its sequence of cleaned message texts equals, contains, or is contained in a test conversation's (contiguous subsequence), and the shorter of the two has at least 6 messages (MIN_MESSAGES, the VTPAN-style floor of decision-56); matching ignores authors. Matches with a shorter sequence are counted by length but nothing is dropped for them, so a one-line "hi" or an empty chat matches nothing. Messages of index-side chats that appear verbatim in validation or in test are counted, separately, and nothing is removed for them. Only counts are reported. Minimum length chosen by Yai at TASK-11 checkpoint 1, 2026-12-08.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Split segments and copied chats cannot leak into the index; generic lines shared by chance ("hi", "lol") stay, as they would in any deployed index. Test text is used only to exclude whole conversations, never to tune. Chats edited or reordered beyond containment are not caught.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Also remove long verbatim-shared messages, against test and validation alike: strips generic predator lines and needs a length floor to defend. MinHash/Jaccard near-duplicates: catches edited chats but adds a dependency and a cutoff. Exact matches only, rewording AC #1.
<!-- SECTION:ALTERNATIVES:END -->

