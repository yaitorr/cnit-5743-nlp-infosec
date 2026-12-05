"""Shims for running the same code in environment A and in the single environment B.

Everything here exists only while A (sentence-transformers 3) and B (sentence-transformers 6) are
both kept, which is until TASK-26 settles Spike B (decision-32). Each shim names the version that
needs it, so decommissioning is: delete this module, use the B-side branch at each call site
(``grep -rn grooming_eval.compat``), and run the suite in B. That is TASK-27.
"""

from __future__ import annotations

# Loading a missing, relative encoder path is refused by both versions, with a message containing
# "not found", but as ValueError in sentence-transformers 3 and FileNotFoundError in 6.
MISSING_ENCODER_PATH_ERRORS: tuple[type[Exception], ...] = (ValueError, FileNotFoundError)


def encoder_inputs(model, texts: list[str]) -> dict:
    """What ``model.encode`` feeds the network for ``texts``.

    sentence-transformers 6 encodes through ``preprocess`` (its ``tokenize`` is a deprecated alias
    that calls it with the same arguments); version 3 has no ``preprocess`` and encodes through
    ``tokenize``. In B alone this is ``model.preprocess(texts)``.
    """
    return (model.preprocess if hasattr(model, "preprocess") else model.tokenize)(texts)
