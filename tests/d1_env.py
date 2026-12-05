"""d1 and its pinned snapshot for a test: present, or a skip (a failure where expected).

Shared by the smoke test (TASK-6) and the detector test (TASK-9). A missing torch, an old
transformers or an unfetched snapshot skips, or fails where ``GROOMING_REQUIRE_D1=1``; a snapshot
that is not the pinned, reviewed one always fails (decision 19).
"""

import importlib.util
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import pytest
from expected_env import REQUIRE_D1, skip_or_fail

from scripts import load_script

# The d1 extra's pin in pyproject.toml. d1 needs a tokenizer class that transformers 4.x lacks.
MIN_TRANSFORMERS = "5.15"


def pinned_snapshot() -> Path:
    """The pinned snapshot directory. Missing is a skip; present but wrong is a failure."""
    if importlib.util.find_spec("torch") is None:
        skip_or_fail(
            "torch is not installed (build the d1 environment: uv sync --extra d1)", REQUIRE_D1
        )
    try:
        installed = version("transformers")
    except PackageNotFoundError:
        skip_or_fail(
            "transformers is not installed (build the d1 environment: uv sync --extra d1)",
            REQUIRE_D1,
        )
    from packaging.version import Version

    if Version(installed) < Version(MIN_TRANSFORMERS):
        skip_or_fail(
            f"d1 needs transformers>={MIN_TRANSFORMERS}, found {installed} (environment A?)",
            REQUIRE_D1,
        )
    fetch_script = load_script("fetch_d1")
    if not fetch_script.DEST.is_dir():
        skip_or_fail("d1 not fetched: run `uv run --no-project scripts/fetch_d1.py`", REQUIRE_D1)
    problems = fetch_script.snapshot_problems()
    assert not problems, problems
    return fetch_script.DEST


@contextmanager
def refuse_network() -> Iterator[list]:
    """Refuse every connection inside the block, and fail if any was attempted.

    Nothing here is specific to d1; it lives here because only d1 runs code from its snapshot.

    Recording the attempts matters: library code that catches the exception raised here would
    otherwise hide the attempt and let the test pass. This does not cover a library that opens
    sockets outside Python or starts a subprocess.
    """
    attempts = []

    def refuse(*args, **kwargs):
        attempts.append(args[:2])
        raise AssertionError("network access attempted")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(socket.socket, "connect", refuse)
        mp.setattr(socket.socket, "connect_ex", refuse)
        mp.setattr(socket, "getaddrinfo", refuse)
        yield attempts
    assert not attempts, f"network access attempted: {attempts}"
