"""Behavioural checks every detector must pass, fakes and real wrappers alike (decision-33).

The ``Detector`` protocol fixes the shape of a result, not its meaning. Two rules about meaning are
checked here, by running the detector:

* ``assert_no_lookahead``: the score after message i depends only on messages 1..i.
* ``assert_positive_scores_higher``: higher means more suspicious, not lower.

Failures report scores and positions, never message text. That covers these checks only: a wrapper
that raises with its input in the exception message would put text in the traceback, so wrappers
must not.
"""

from collections.abc import Sequence

from grooming_eval.data import Message
from grooming_eval.harness import nan_positions


def _scores(detector, messages: Sequence[Message]) -> list[float]:
    scores = [float(s) for s in detector.prefix_scores(messages)]
    assert len(scores) == len(messages), f"{len(scores)} scores for {len(messages)} messages"
    nan_at = nan_positions(scores)
    assert not nan_at, f"NaN score after message(s) {nan_at}"
    return scores


def _largest_gap(a: list[float], b: list[float]) -> tuple[float, int]:
    """The largest absolute difference and its 1-based position (infinities equal to themselves)."""
    gaps = (0.0 if x == y else abs(x - y) for x, y in zip(a, b, strict=True))
    return max(((gap, i) for i, gap in enumerate(gaps, start=1)), default=(0.0, 0))


def assert_no_lookahead(detector, messages: Sequence[Message], *, abs_tol: float = 0.0) -> None:
    """Scoring only the first k messages must give the first k scores of the full run, for every k.

    A detector that reads ahead changes its early scores when later messages are added, and fails.
    Before that, the full run is repeated: a detector that is merely not repeatable fails with its
    own message rather than being blamed for look-ahead.

    The check sees only the look-ahead these ``messages`` exercise: a detector whose later messages
    happen not to move its earlier scores passes, so give it messages that do, and more than one
    set (for a marker detector, markers; for a model, text it scores differently, early on).
    ``abs_tol`` is for numerical noise between batch compositions, such as d1's padding; the
    default demands exact equality.
    """
    full = _scores(detector, messages)
    gap, at = _largest_gap(full, _scores(detector, messages))
    assert gap <= abs_tol, f"not repeatable: two full runs differ by {gap} after message {at}"
    for k in range(len(messages)):
        gap, at = _largest_gap(_scores(detector, messages[:k]), full[:k])
        assert gap <= abs_tol, (
            f"the scores of the first {k} messages change when later messages are added: "
            f"by {gap} after message {at}"
        )


def assert_positive_scores_higher(
    detector, positive: Sequence[Message], negative: Sequence[Message]
) -> None:
    """A conversation that should be flagged ends with a strictly higher score than one that
    should not.

    A smoke check of direction on one pair, not a proof: it is what a structurally valid,
    sign-flipped detector fails. Choose a pair whose scores are far apart, so that numerical noise
    cannot decide it.
    """
    assert positive and negative, "both conversations need at least one message"
    high = _scores(detector, positive)[-1]
    low = _scores(detector, negative)[-1]
    assert high > low, f"positive conversation ends at {high}, negative at {low}"
