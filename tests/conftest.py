"""Shared pytest configuration. The redaction logic lives in ``redaction.py``."""

import os

import redaction
from hypothesis import settings

# Two Hypothesis profiles. CI is derandomised, so a green run is reproducible and a red one
# can be replayed; locally the search is random, so each run explores new inputs. A failing
# example found locally is saved to `.hypothesis/` (git-ignored) and replayed on the next run.
settings.register_profile("dev", max_examples=100)
settings.register_profile("ci", max_examples=100, derandomize=True, deadline=None)
settings.load_profile("ci" if os.environ.get("CI") else "dev")


def pytest_assertrepr_compare(config, op, left, right):
    return redaction.explain(op, left, right)
