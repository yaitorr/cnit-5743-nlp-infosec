"""A synthetic world of two detectors' paired comparison records, for the tests of TASK-37's
uncertainty module and of ``scripts/comparison_uncertainty.py``. Every record is synthetic.

Author groups of a chosen size, each group's conversations sharing one flag pattern (so flags
are perfectly correlated within a group when ``alike`` is set), drawn with a known true rate.
``SYNTHETIC_ID`` matches every id ``world`` makes, so a test can check that output shows none.
"""

import itertools
import math
import random
import re
from collections import Counter
from dataclasses import replace

from subset_world import META

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, SUBSET_VERSION, Group
from grooming_eval.evaluation import (
    COMPARISON,
    GRIDS,
    HIGHEST_SCORE,
    Configuration,
    ReportedPoint,
    SweepInput,
    subset_sampling,
    sweep_all,
)
from grooming_eval.harness import ScoredConversation
from grooming_eval.uncertainty import (
    REPORTED_FPRS,
    Estimand,
    Interval,
    PairedSample,
    PointInterval,
    Slice,
    Sources,
    expected_design_effect,
)

SENTINEL = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
D1 = Configuration(detector="d1", score="main", aggregator="max")
SOURCES = Sources(
    sentinel_sweep_sha256="a" * 64, d1_sweep_sha256="b" * 64, d1_rule_fingerprint="c" * 64
)
LENGTH = 8  # every synthetic conversation: long enough for the flagged slice
COMMUNITY = ("n", 0)  # the author group ``merged`` and ``merged_validation`` build
SYNTHETIC_ID = re.compile(r"\b(?:[pnv]\d+-\d+|v-empty|v-minus-inf)\b")
"""Every id ``world`` makes: ``p{g}-{k}``, ``n{g}-{k}``, ``v{g}-{k}`` and the odd validation ids."""


def score(first_flag, high):
    """``LENGTH`` scores rising to ``high`` at ``first_flag`` (``None``: stays at 0.0)."""
    if first_flag is None:
        return (0.0,) * LENGTH
    return tuple(high if i >= first_flag else 0.0 for i in range(1, LENGTH + 1))


def world(
    *,
    groups=60,
    size=2,
    recall=0.6,
    fpr=0.1,
    d1_recall=None,
    d1_fpr=None,
    d1_earlier=0,
    jitter=False,
    alike=True,
    graded=False,
    one_author_every=0,
    spanning=0,
    merged=0,
    merged_validation=0,
    odd_validation=False,
    seed=0,
):
    """Synthetic records for both detectors, their sampling and author groups.

    ``groups`` author groups of ``size`` conversations in each of the three sampling groups. With
    ``alike``, a group's conversations share one flag (clustered); otherwise each draws its own.
    Validation negatives score uniformly, so the target rates fall at known quantiles. d1 differs
    from Sentinel only as asked: its own recall or false-positive rate, flagging ``d1_earlier``
    messages sooner, or with ``jitter`` 0 to 2 messages sooner at random.

    With ``graded``, test negatives score like validation (uniform), so where the threshold falls
    changes which are flagged; otherwise they score 0 or 2, far from any threshold. Every
    ``one_author_every``-th test conversation has one author, so it is in the full slice only.
    The first ``spanning`` test-positive groups share their author group with a validation group,
    so those author groups span two sampling groups. The first ``merged`` test-negative groups
    are one author group, a community that dominates its sampling group, and so are the first
    ``merged_validation`` validation groups, so the community reaches validation too (moving
    the thresholds when it is left out). ``odd_validation`` adds
    a validation negative with no score and one whose every score is -inf.
    """
    if merged_validation and not merged:
        raise ValueError("merged_validation joins the community that merged makes")
    rng = random.Random(seed)
    d1_recall = recall if d1_recall is None else d1_recall
    d1_fpr = fpr if d1_fpr is None else d1_fpr
    records = {"sentinel": [], "d1": []}
    validation = {"sentinel": [], "d1": []}
    group_of = {}
    realized = []
    counter = itertools.count()

    def flags(rate):
        shared = rng.random() < rate
        return [shared if alike else rng.random() < rate for _ in range(size)]

    def authors():
        return not one_author_every or next(counter) % one_author_every != 0

    def add_validation(cid, scores, key):
        group_of[cid] = key
        realized.append((Group.VALIDATION_NEGATIVES, cid))
        for name in validation:
            validation[name].append(
                ScoredConversation(
                    id=cid,
                    split=Split.VALIDATION,
                    label=False,
                    has_multiple_authors=True,
                    scores=scores,
                )
            )

    for g in range(groups):
        caught = flags(recall)
        d1_caught = caught if d1_recall == recall else flags(d1_recall)
        for k in range(size):
            cid = f"p{g}-{k}"
            group_of[cid] = ("p", g)
            realized.append((Group.TEST_POSITIVES, cid))
            several = authors()
            sooner = rng.randint(0, 2) if jitter else d1_earlier
            for name, hit, start in (("sentinel", caught[k], 4), ("d1", d1_caught[k], 4 - sooner)):
                records[name].append(scored(cid, True, score(start if hit else None, 2.0), several))
        flagged = flags(fpr)
        d1_flagged = flagged if d1_fpr == fpr else flags(d1_fpr)
        for k in range(size):
            cid = f"n{g}-{k}"
            group_of[cid] = COMMUNITY if g < merged else ("n", g)
            realized.append((Group.TEST_NEGATIVES, cid))
            several = authors()
            graded_scores = (rng.random(),) * LENGTH
            for name, hit in (("sentinel", flagged[k]), ("d1", d1_flagged[k])):
                scores = graded_scores if graded else score(5 if hit else None, 2.0)
                records[name].append(scored(cid, False, scores, several))
        for k in range(size):
            if g < merged_validation:
                key = COMMUNITY
            elif g < spanning:
                key = ("p", g)
            else:
                key = ("v", g)
            add_validation(f"v{g}-{k}", (rng.random(),) * LENGTH, key)
    if odd_validation:
        add_validation("v-empty", (), ("v", "empty"))
        add_validation("v-minus-inf", (-math.inf,) * LENGTH, ("v", "minus-inf"))
    n = groups * size
    n_validation = n + 2 * odd_validation
    counts = {
        "subset_version": SUBSET_VERSION,
        "prefix_cap": PREFIX_CAP,
        "floor": FLOOR,
        "groups": {
            Group.TEST_POSITIVES.value: population(n, n),
            Group.TEST_NEGATIVES.value: population(20 * n, 10 * n),
            Group.VALIDATION_NEGATIVES.value: population(2 * n_validation, n_validation),
        },
    }
    sampling = subset_sampling(counts, realized, unreadable=set(), failed=set())
    inputs = {
        name: SweepInput(
            configuration=SENTINEL if name == "sentinel" else D1,
            validation=validation[name],
            test=records[name],
            near_tolerance=0.0,
            near=HIGHEST_SCORE,
        )
        for name in records
    }
    numbers = {key: i for i, key in enumerate(sorted(set(group_of.values()), key=str))}
    return inputs, sampling, {cid: numbers[key] for cid, key in group_of.items()}


def population(full, flagged):
    return {"population": {"full": {"conversations": full}, "flagged": {"conversations": flagged}}}


def scored(cid, label, scores, several=True):
    return ScoredConversation(
        id=cid, split=Split.TEST, label=label, has_multiple_authors=several, scores=scores
    )


def paired(**kwargs):
    inputs, sampling, groups = world(**kwargs)
    return PairedSample(inputs["sentinel"], inputs["d1"], sampling, groups), inputs, sampling


def committed(inputs, sampling, name):
    """``name``'s comparison sweep over ``inputs``, as the detector's script commits it."""
    configuration = inputs[name].configuration
    meta = replace(
        META,
        reported=tuple(
            ReportedPoint(configuration=configuration, max_fpr=rate) for rate in REPORTED_FPRS
        ),
    )
    return sweep_all(
        [inputs[name]],
        meta=meta,
        grid=GRIDS[COMPARISON],
        evaluation=COMPARISON,
        sampling=sampling,
    )


def held_world(**kwargs):
    """The first 20 of 60 test-negative author groups of 2 are one community: 40 conversations
    held fixed, the rest 40 groups of 2, 40.0 effective. d1 catches fewer positives and flags
    fewer negatives, so every paired difference is non-zero."""
    return paired(
        **{"groups": 60, "size": 2, "fpr": 0.3, "d1_recall": 0.4, "d1_fpr": 0.15, "merged": 20}
        | {"seed": 11}
        | kwargs
    )


def community_world():
    """80 author groups of 2 per sampling group; the first 20 test-negative groups and the first
    20 validation groups are one community (40 + 40 conversations), so test negatives and
    validation negatives have 160^2 / (40^2 + 60 * 4) = 13.9 effective groups, 60 once it is
    held; its validation negatives include some of the highest, so leaving it out moves the
    thresholds. Test negatives score like validation, so where thresholds fall decides what is
    flagged; d1 catches fewer positives, 0 to 2 messages sooner at random; every third test
    conversation has one author."""
    return paired(
        groups=80,
        size=2,
        d1_recall=0.5,
        jitter=True,
        graded=True,
        merged=20,
        merged_validation=20,
        one_author_every=3,
        seed=11,
    )


def community_number(sample):
    ((number, _),) = Counter(
        sample.groups[r.id] for r in sample.sentinel.test if not r.label
    ).most_common(1)
    return number


def join_shared_positives(sample, inputs, keep):
    """``sample`` with the shared-catch positive groups past the first ``keep`` joined to the
    community: their positives are then held fixed and left out."""
    number = community_number(sample)
    both = [
        s.id
        for s, d in zip(inputs["sentinel"].test, inputs["d1"].test, strict=True)
        if s.label and max(s.scores) > 1 and max(d.scores) > 1
    ]
    shared_groups = sorted({sample.groups[c] for c in both})
    assert len(shared_groups) > keep
    joined = set(shared_groups[keep:])
    return replace(
        sample, groups={c: number if g in joined else g for c, g in sample.groups.items()}
    )


def held_rate_point(**change):
    """A Sentinel recall point at 5% on the full slice with groups held: 4 of 8 resampled
    conversations, every interval 0.4 to 0.6, its design effect computed; ``change`` overrides
    any field."""
    interval = Interval(estimate=0.5, low=0.4, high=0.6, level=0.95, mc_error=0.0)
    fields = {
        "configuration": SENTINEL,
        "max_fpr": 0.05,
        "slice": Slice.FULL,
        "estimand": Estimand.RECALL,
        "p_anchor": None,
        "interval": interval,
        "fixed": interval,
        "count": (5, 10),
        "without_held": 0.5,
        "without_held_count": (4, 8),
        "resampled_count": (4, 8),
        "resampled_undefined_rounds": 0,
        "resampled_fixed": interval,
    } | change
    effect = expected_design_effect(
        **{k: fields[k] for k in ("fixed", "count", "resampled_fixed", "resampled_count")}
    )
    return PointInterval(**{"design_effect": effect} | fields)
