---
updated_date: '2026-12-09T11:17:22Z'
id: decision-98
title: >-
  Run utilities shared by every detector live in the package by concern: the
  evaluation split in data.splits, environment pins in pins, the sweep loop in
  evaluation, and Sentinel's index inputs and sweep inputs in sentinel_run
date: '2026-12-09T11:04:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11's run script held the carve-out plus test loading, the environment pins and the loop over configurations that builds the sweep file. TASK-13 (d1) must use the same split and threshold protocol as Sentinel, and TASK-18 (the cascade) both detectors' records on that split, so those pieces would otherwise be copied into each task's script and could drift.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
grooming_eval.data.splits: EvaluationSplit (train minus validation as Sentinel's index side, validation, test, carve-out counts) and evaluation_split(loader), with the carve-out share fixed. grooming_eval.pins: environment_pins(packages): environment A, B, d1 or other from sys.prefix (never recorded), Python, platform, installed package versions, and torch's thread count when torch is pinned; a model's commit is a pin the run adds itself. grooming_eval.evaluation: SweepInput (one configuration's records, tolerance and near rule) and sweep_all(inputs, meta, grid, on_swept) -> SweepFile. The grid is required (GRID is the full split's). sweep_all records n_validation_records and n_test_records itself, and refuses a configuration given twice, configurations on different record counts, and a reported point that is not a row. grooming_eval.sentinel_run: index_inputs(split, harmful_authors) (leakage drop, then index texts), cache_provenance (the one definition of what a score cache records, which sweep_meta reads back) and sweep_inputs(records, tolerance) (one SweepInput per configuration from the cache). The probe, the command line, progress printing and default paths stay in the script. Chosen by Yai at TASK-11 checkpoint 4 (split by concern over one run module).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-13 builds its validation and test with evaluation_split and writes its sweep with sweep_all and environment_pins. Its full-split rows use GRID and join TASK-11's cell by cell; rows on the evaluation subset (decisions 77 and 78: prefixes capped at 50, their own threshold, false positives scaled by the sampling fraction) join only once the full/subset dimension enters the sweep format (decision-79), which this decision does not add. A generic sweep_meta is not provided: it assumes Sentinel's cache provenance, and d1's shape is left to TASK-13. sweep_inputs needs Sentinel's aggregators, so TASK-18's second stage in d1's environment can read the cache but not rebuild Sentinel's per-configuration scores. The committed sweep is unchanged by the move.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
One grooming_eval/run.py with every shared run utility: easier to find, but mixes data, environment and evaluation concerns, while evaluation already holds the sweep and data already holds the carve-out.
<!-- SECTION:ALTERNATIVES:END -->

