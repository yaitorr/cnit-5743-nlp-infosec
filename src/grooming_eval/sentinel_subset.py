"""Sentinel's sweeps on the shared evaluation subset (TASK-39 AC #1), from its cached log ratios.

Three evaluations, one change at a time (docs/evaluation-subset.md): ``CHECK_SAMPLE`` (the realized
sample, uncapped, at the full split's thresholds, keeping every realized conversation,
decision-116), ``CHECK_CAP`` (capped at 50, leaving out what d1 could not read or failed on) and
``COMPARISON`` (capped, at the threshold set on the realized validation negatives: the rows d1 is
compared with). ``subset_check`` compares the resulting files; this module only produces them.

The run's ids come from TASK-13's d1 run through ``d1_results`` (decision-123): the realized order
from file names before the gate, the left-out ids after it. They stay in memory; nothing here
prints or writes an id.
"""

from collections.abc import Callable, Sequence

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import Configuration, Evaluation, Sampling, SweepFile, SweepMeta
from grooming_eval.sentinel_run import CachedConversation


def subset_order(records: Sequence[CachedConversation]) -> list[tuple[Group, str]]:
    """decision-77's whole order, rebuilt from the cache's validation and test records
    (``evaluation_order``; train records, if any, are skipped). Not checked here: the caller hands
    it to ``d1_results.realized_order``, which refuses an order that does not hash to the run's, so
    the Sentinel sweeps walk the order d1 walked."""
    raise NotImplementedError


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
    """``sentinel_run.sentinel_sweep`` over the records ``realized`` and ``sampling`` describe.

    ``realized`` is ``d1_results.realized_order``'s output, and ``sampling`` is
    ``evaluation.subset_sampling``'s over it, built once per left-out list by the caller:
    empty exclusions for ``CHECK_SAMPLE`` (decision-116), the run's unreadable and failed ids for
    ``CHECK_CAP`` and ``COMPARISON``, which therefore share one ``Sampling``. From ``records``
    (the whole cache), test is each test group's realized ids less its ``sampling.left_out``;
    validation is every cached validation record when ``evaluation.threshold_source`` is
    ``validation`` (``sweep`` checks they are all there), otherwise the realized validation
    negatives less their left-out ids.

    Raises ``ValueError`` for ``FULL_SPLIT``, for ``CHECK_SAMPLE`` with a non-empty left-out group,
    for a ``sampling`` without its in-memory ``left_out`` (one read from a file), and for a
    realized id with no cached record; and where ``sentinel_sweep`` does (``sweep``'s identity
    check compares the swept ids with ``sampling``'s hashes).
    """
    raise NotImplementedError
