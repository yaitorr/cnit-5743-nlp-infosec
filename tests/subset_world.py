"""A small synthetic evaluation subset for the sweep's subset tests (TASK-39; decisions 114 to 116).

Built by hand, so every count can be checked on paper:

* Test positives, population 4 (2 in the flagged slice), all realized:
  ``p0`` long, 0.9 at message 3; ``p1`` long, 0.85 at message 51 only (past the cap);
  ``p2`` short, 0.95; ``p3`` short, 0.1.
* Test negatives, population 60 (20 flagged), 7 realized, of which ``n6`` is unreadable:
  ``n0`` long, 0.95 throughout; ``n1`` long, 0.1; ``n2`` short, 0.92; ``n3``..``n5`` short, 0.1;
  ``n6`` short, 0.99.
* Validation negatives, population 20 (the whole carve-out; 1 flagged), the first 11 realized:
  ``v0``..``v9`` short, highest score (k + 1) / 10; ``v10`` long, 5.0 at message 52 only;
  ``v11``..``v19`` short, 0.0.

``threshold_at_fpr`` lets ``floor(max_fpr · n)`` negatives be flagged and puts the threshold just
above the next highest maximum; a score equal to the threshold flags. So:

* ``COMPARISON`` (``v0``..``v10``, capped: ``v10`` scores 0): at 20%, 2 of 11 (1.0, 0.9), threshold
  just above 0.8; at 10%, 1 of 11, just above 0.9. Uncapped, ``v10``'s 5.0 would take a place and
  push the 20% threshold above 0.9, unflagging ``p0``.
* ``validation`` source (all 20, uncapped): at 20%, 4 of 20 (5.0, 1.0, 0.9, 0.8), just above 0.7.

Every id is synthetic; nothing here is a real conversation.
"""

from dataclasses import replace

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, SUBSET_VERSION, Group
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    COMPARISON,
    FULL_SPLIT,
    HIGHEST_SCORE,
    Configuration,
    Grid,
    Slice,
    SweepInput,
    SweepMeta,
    subset_sampling,
    sweep,
    sweep_all,
)
from grooming_eval.harness import ScoredConversation

CONFIG = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
OTHER = Configuration(detector="sentinel", score="clipped", aggregator="top3_mean")
LONG = 6
HASH = "0" * 64  # a well-formed hash for counts built by hand


def rec(cid, scores, *, label=False, split=Split.TEST, authors=True):
    return ScoredConversation(
        id=cid, split=split, label=label, has_multiple_authors=authors, scores=tuple(scores)
    )


def spike(at, value, length):
    """``length`` scores of 0.0 with ``value`` at message ``at``."""
    return [value if i == at else 0.0 for i in range(1, length + 1)]


POSITIVES = [
    rec("p0", [0.0, 0.0, 0.9, 0.0, 0.0, 0.0], label=True),
    rec("p1", spike(51, 0.85, 55), label=True),
    rec("p2", [0.95], label=True),
    rec("p3", [0.1], label=True),
]
NEGATIVES = [
    rec("n0", [0.95] * LONG),
    rec("n1", [0.1] * LONG),
    rec("n2", [0.92]),
    *(rec(f"n{k}", [0.1]) for k in range(3, 6)),
]
UNREADABLE = rec("n6", [0.99])  # Sentinel has a score; d1 could not read it
CARVE_OUT = [
    *(rec(f"v{k}", [(k + 1) / 10], split=Split.VALIDATION) for k in range(10)),
    rec("v10", spike(52, 5.0, 60), split=Split.VALIDATION),
    *(rec(f"v{k}", [0.0], split=Split.VALIDATION) for k in range(11, 20)),
]
REALIZED_VALIDATION = CARVE_OUT[:11]
TEST = [*POSITIVES, *NEGATIVES]  # the comparison's test records: n6 left out

REALIZED = [
    *((Group.TEST_POSITIVES, r.id) for r in POSITIVES),
    *((Group.TEST_NEGATIVES, r.id) for r in [*NEGATIVES, UNREADABLE]),
    *((Group.VALIDATION_NEGATIVES, r.id) for r in REALIZED_VALIDATION),
]


def counts_file(*, version=SUBSET_VERSION, cap=PREFIX_CAP):
    """The parts of ``results/pan2012_eval_subset_counts.json`` a sampling is built from."""

    def group(full, flagged):
        return {
            "population": {"full": {"conversations": full}, "flagged": {"conversations": flagged}}
        }

    return {
        "subset_version": version,
        "prefix_cap": cap,
        "floor": FLOOR,
        "groups": {
            Group.TEST_POSITIVES.value: group(4, 2),
            Group.TEST_NEGATIVES.value: group(60, 20),
            Group.VALIDATION_NEGATIVES.value: group(20, 1),
        },
    }


def comparison_sampling(*, failed=frozenset()):
    """The comparison's sampling: n6 left out as unreadable."""
    return subset_sampling(counts_file(), REALIZED, unreadable={"n6"}, failed=set(failed))


def check_sampling():
    """Step 1 of the check keeps what d1 could not read (decision-116)."""
    return subset_sampling(counts_file(), REALIZED, unreadable=set(), failed=set())


SMALL = Grid(max_fprs=(0.1, 0.2), p_anchors=(15,), max_messages=PREFIX_CAP, slices=(Slice.FULL,))
SMALL_BOTH = replace(SMALL, slices=(Slice.FULL, Slice.FLAGGED))
UNCAPPED = replace(SMALL, max_messages=60)
UNCAPPED_BOTH = replace(SMALL_BOTH, max_messages=60)


def run(evaluation, validation, test, sampling, grid=SMALL, *, near_tolerance=0.0):
    return sweep(
        CONFIG,
        validation,
        test,
        grid,
        near_tolerance=near_tolerance,
        near=HIGHEST_SCORE,
        evaluation=evaluation,
        sampling=sampling,
    )


def at(entries, max_fpr, slice_=Slice.FULL):
    """The one row or curve of ``entries`` at ``max_fpr`` and ``slice_`` (one anchor in SMALL)."""
    (match,) = [e for e in entries if (e.max_fpr, e.slice) == (max_fpr, slice_)]
    return match


META = SweepMeta(
    dataset="pan2012",
    pins={"environment": "B"},
    settings={"top_k": 5},
    carve_out=CarveOutCounts(
        share=0.2,
        salt="test-salt",
        n_groups=(20, 10),
        n_validation_groups=(4, 2),
        n_index_side=(16, 8),
        n_validation=(4, 2),
        largest_group=(1, 1),
    ),
    leakage=None,
    reported=(),
)


def an_input(validation, test, configuration=CONFIG):
    return SweepInput(
        configuration=configuration,
        validation=validation,
        test=test,
        near_tolerance=0.0,
        near=HIGHEST_SCORE,
    )


def subset_file():
    return sweep_all(
        [an_input(REALIZED_VALIDATION, TEST)],
        meta=META,
        grid=SMALL_BOTH,
        evaluation=COMPARISON,
        sampling=comparison_sampling(),
    )


def full_file():
    return sweep_all(
        [an_input(CARVE_OUT, TEST)], meta=META, grid=UNCAPPED, evaluation=FULL_SPLIT, sampling=None
    )
