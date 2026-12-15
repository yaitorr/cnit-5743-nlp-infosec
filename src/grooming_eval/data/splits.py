"""The split every detector is evaluated on (TASK-11, reused by TASK-13 and TASK-18).

Train is carved into the index side and validation (``validation.carve_out``, decision-80), and test
is loaded whole. Every detector chooses its threshold on validation and reports on test, so d1 and
the cascade are compared with Sentinel on the same conversations; d1's evaluation subset (TASK-35)
is drawn from this test.
"""

from dataclasses import dataclass, field

from grooming_eval.data.base import Conversation, DatasetLoader, Split
from grooming_eval.data.validation import CarveOutCounts, carve_out


@dataclass(frozen=True, slots=True, kw_only=True)
class EvaluationSplit:
    """Train minus validation (``Split.TRAIN``: Sentinel's index side), validation
    (``Split.VALIDATION``) and test (``Split.TEST``), each in the loader's order. The conversations
    are left out of ``repr``."""

    index_side: tuple[Conversation, ...] = field(repr=False)
    validation: tuple[Conversation, ...] = field(repr=False)
    test: tuple[Conversation, ...] = field(repr=False)
    carve_out_counts: CarveOutCounts


def evaluation_split(loader: DatasetLoader) -> EvaluationSplit:
    """Carve validation out of ``loader``'s train at the fixed share and salt, and load its test.

    The share is not a parameter: every detector must see the same validation (decision-72).
    Raises ``ValueError`` if the loader's train is empty (``carve_out``): such a loader, CONDA for
    one, is for evaluation only.
    """
    split = carve_out(loader.conversations(Split.TRAIN))
    return EvaluationSplit(
        index_side=split.index_side,
        validation=split.validation,
        test=tuple(loader.conversations(Split.TEST)),
        carve_out_counts=split.counts,
    )
