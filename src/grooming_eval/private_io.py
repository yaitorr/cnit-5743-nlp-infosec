"""Where per-conversation output may be written: only under ``results/private/`` or ``artifacts/``.

Both are git-ignored, and ``tests/test_repo_hygiene.py`` fails if anything under them is tracked
(AGENTS.md, decision-40). Every writer of per-conversation output (the Sentinel cache, d1's
per-prefix answers in TASK-13, the cascade's handoff in TASK-18) checks its path here first.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PRIVATE_DIRS = ("results/private", "artifacts")


def private_path(path: Path, *, root: Path = REPO_ROOT) -> Path:
    """``path`` resolved (symlinks followed), if it lies under one of ``root``'s private
    directories; otherwise ``ValueError``. Tests pass ``root=tmp_path``."""
    raise NotImplementedError
