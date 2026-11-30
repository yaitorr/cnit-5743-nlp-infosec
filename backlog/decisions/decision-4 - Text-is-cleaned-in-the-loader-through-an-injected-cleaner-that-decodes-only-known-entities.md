---
id: decision-4
title: >-
  Text is cleaned in the loader through an injected cleaner that decodes only
  known entities
date: '2026-11-30T19:03:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel and d1 must read identical text. PAN-2012 text is double escaped: about 8% of messages change under cleaning and none become blank. html.unescape also rewrites legacy names without a semicolon and unknown names that start with a known one (about 0.01% of messages).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The loader cleans, then drops blanks, then numbers. Pan2012(root, clean=...) takes the cleaner. The default decodes only whole known entities that end in a semicolon, collapses whitespace and strips; it leaves case and punctuation alone. The loader is a frozen record so the cleaner cannot change mid-run. Owner agreed at plan review 2026-11-30, to be re-evaluated later.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One policy by construction, and it can be swapped or switched off in one place for an ablation. clean_text is not idempotent on doubly escaped text, so loaders clean exactly once.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Cleaning outside the loader (the policy could diverge per detector). Plain html.unescape. ftfy (changes quotes and normalises Unicode; see the mojibake decision).
<!-- SECTION:ALTERNATIVES:END -->

