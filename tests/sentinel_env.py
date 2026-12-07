"""Sentinel and the pinned encoder for a test: present, or a skip (a failure where expected).

Shared by the smoke test (TASK-5) and the detector test (TASK-9). Plain functions rather than
fixtures, so each test module decides scope and order in its own fixtures. A missing package or
encoder skips, or fails where ``GROOMING_REQUIRE_SENTINEL=1``; an encoder present at the wrong
revision always fails, so no test can pass against an encoder other than the pin (decision-10).
"""

import importlib.util
from pathlib import Path

import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail

from scripts import load_script

REPO = Path(__file__).resolve().parents[1]


def index_class():
    """``SentinelLocalIndex``. Skips only when sentinel is absent: a broken install (a missing
    torch, say) must fail here, and ``importorskip`` would turn that into a skip."""
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail(
            "sentinel is not installed (build environment A: uv sync --extra sentinel)",
            REQUIRE_SENTINEL,
        )
    from sentinel.sentinel_local_index import SentinelLocalIndex

    return SentinelLocalIndex


def pinned_encoder() -> str:
    """The pinned encoder as the repo-relative path Sentinel is given (decision 10)."""
    fetch_script = load_script("fetch_encoder")
    if not fetch_script.DEST.is_dir():
        skip_or_fail(
            "encoder not fetched: run `uv run --no-project scripts/fetch_encoder.py`",
            REQUIRE_SENTINEL,
        )
    stale = fetch_script.files_not_at_revision()
    assert not stale, f"{stale} not at pinned revision; re-run scripts/fetch_encoder.py"
    return str(fetch_script.DEST.relative_to(REPO))


def build_index(index_class, encoder: str, positive: list[str], negative: list[str]):
    """Sentinel records the encoder as a relative path, which only resolves from the repo root."""
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(REPO)
        return index_class.from_texts(positive, negative, model_name=encoder)
