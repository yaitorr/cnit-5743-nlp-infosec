"""Sentinel's sweeps on the shared evaluation subset (TASK-39 AC #1), from its cached log ratios.

Three evaluations, one change at a time (docs/evaluation-subset.md): ``CHECK_SAMPLE`` (the realized
sample, uncapped, at the full split's thresholds, keeping every realized conversation,
decision-116), ``CHECK_CAP`` (capped at 50, leaving out what d1 could not read or failed on) and
``COMPARISON`` (capped, at the threshold set on the realized validation negatives: the rows d1 is
compared with). ``subset_check`` compares the resulting files; this module only produces them.

The run's ids come from TASK-13's d1 run through ``d1_results`` (decision-128): the realized order
from file names before the gate, the left-out ids after it. They stay in memory; nothing here
prints or writes an id.
"""

from collections.abc import Callable, Sequence

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group, evaluation_order
from grooming_eval.evaluation import (
    CHECK_SAMPLE,
    Configuration,
    Evaluation,
    EvaluationSet,
    Sampling,
    SweepFile,
    SweepMeta,
    ThresholdSource,
)
from grooming_eval.sentinel_run import CachedConversation, sentinel_sweep

TEST_GROUPS = (Group.TEST_POSITIVES, Group.TEST_NEGATIVES)


def subset_order(records: Sequence[CachedConversation]) -> list[tuple[Group, str]]:
    """decision-77's whole order, rebuilt from the cache's validation and test records
    (``evaluation_order``; train records, if any, are skipped). Not checked here: the caller hands
    it to ``d1_results.realized_order``, which refuses an order that does not hash to the run's, so
    the Sentinel sweeps walk the order d1 walked."""
    return evaluation_order(r for r in records if r.split is not Split.TRAIN)


def subset_records(
    records: Sequence[CachedConversation],
    realized: Sequence[tuple[Group, str]],
    *,
    evaluation: Evaluation,
    sampling: Sampling,
) -> list[CachedConversation]:
    """The validation and test records a subset step sweeps, validation first: the one place that
    chooses them, so ``subset_sweep`` and anything that re-reads the swept records cannot choose
    differently. Test records, and validation records under ``SUBSET_VALIDATION``, keep
    ``realized`` order.

    ``realized`` is ``d1_results.realized_order``'s output, and ``sampling`` is
    ``evaluation.subset_sampling``'s over it, built once per left-out list by the caller:
    empty exclusions for ``CHECK_SAMPLE`` (decision-116), the run's unreadable and failed ids for
    ``CHECK_CAP`` and ``COMPARISON``, which therefore share one ``Sampling``. From ``records``
    (the whole cache), test is each test group's realized ids less its ``sampling.left_out``;
    validation is every cached validation negative when ``evaluation.threshold_source`` is
    ``validation`` (``sweep`` checks they are all there), otherwise the realized validation
    negatives less their left-out ids.

    Raises ``ValueError`` for ``FULL_SPLIT``, for ``CHECK_SAMPLE`` with a non-empty left-out group,
    for a ``sampling`` without its in-memory ``left_out`` (one read from a file), for a repeated
    cached id and for a realized id with no cached record.
    """
    if evaluation.evaluation_set is not EvaluationSet.SUBSET:
        raise ValueError(
            f"{evaluation.evaluation_set} is not a subset step: sweep the full split with "
            "sentinel_run.sentinel_sweep"
        )
    if sampling.left_out is None:
        raise ValueError(
            "a sampling read from a file has no left-out ids to choose records by; "
            "build it with subset_sampling"
        )
    if evaluation == CHECK_SAMPLE and any(sampling.left_out.values()):
        raise ValueError(
            "step 1 keeps every realized conversation (decision-116), but this sampling has "
            f"{sum(map(len, sampling.left_out.values()))} left out"
        )
    by_id = {r.id: r for r in records}
    if len(by_id) != len(records):
        raise ValueError(f"the cache holds {len(records) - len(by_id)} repeated ids")
    if missing := sum(cid not in by_id for _, cid in realized):
        raise ValueError(f"{missing} realized conversations have no record in the cache")
    kept = {
        group: [cid for g, cid in realized if g is group and cid not in sampling.left_out[group]]
        for group in Group
    }
    test = [by_id[cid] for group in TEST_GROUPS for cid in kept[group]]
    if evaluation.threshold_source is ThresholdSource.VALIDATION:  # the full split's thresholds
        validation = [r for r in records if r.split is Split.VALIDATION and not r.label]
    else:
        validation = [by_id[cid] for cid in kept[Group.VALIDATION_NEGATIVES]]
    return [*validation, *test]


def subset_sweep(
    records: Sequence[CachedConversation],
    realized: Sequence[tuple[Group, str]],
    *,
    evaluation: Evaluation,
    sampling: Sampling,
    meta: SweepMeta,
    near_tolerance: float,
    on_swept: Callable[[Configuration, int], None] | None = None,
) -> SweepFile:
    """``sentinel_run.sentinel_sweep`` over ``subset_records``' choice. Raises where
    ``subset_records`` does, and where ``sentinel_sweep`` does (``sweep``'s identity check
    compares the swept ids with ``sampling``'s hashes)."""
    return sentinel_sweep(
        subset_records(records, realized, evaluation=evaluation, sampling=sampling),
        evaluation=evaluation,
        sampling=sampling,
        meta=meta,
        near_tolerance=near_tolerance,
        on_swept=on_swept,
    )
