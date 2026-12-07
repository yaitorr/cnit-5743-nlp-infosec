"""Skip a test that needs an environment CI does not build, unless that environment is expected.

A test that needs Sentinel (environment A) cannot run in CI or in the default environment, so it
skips there. On a machine that *is* meant to have environment A, a skip hides a broken install: the
suite ends green and nothing was checked. Setting ``GROOMING_REQUIRE_SENTINEL=1`` there turns those
skips into failures. ``GROOMING_REQUIRE_D1=1`` does the same for the d1 environment.

Hardware that a machine may simply lack (MPS, say) is not an environment and stays a plain skip.
"""

import os
from typing import NoReturn

import pytest

REQUIRE_SENTINEL = "GROOMING_REQUIRE_SENTINEL"
REQUIRE_D1 = "GROOMING_REQUIRE_D1"


def skip_or_fail(reason: str, variable: str) -> NoReturn:
    """Skip, but fail where ``variable`` is set to ``1``. Read at call time, not import time."""
    if os.environ.get(variable) == "1":
        pytest.fail(f"{reason} (failing, not skipping, because {variable}=1)", pytrace=False)
    pytest.skip(reason)
