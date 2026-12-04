"""Shared plumbing for the scripts that pin a Hugging Face repo at one exact commit.

``fetch_encoder.py`` (environment A) and ``fetch_d1.py`` (environment B) each download a snapshot
into ``artifacts/models/`` and check the local copy. What they share lives here. What differs stays
in the scripts: the repo, the revision, the file list, and what "loads correctly" means.

This is a module beside the scripts, not part of ``grooming_eval``, because the scripts run under
``uv run --no-project`` (no package installed). The functions work with either ``huggingface_hub``
major. The scripts' PEP 723 headers pin different versions only because each ``check()`` imports a
different model stack, so the pins mirror the two environments as they stand today. Whether to
unify them (and merge the scripts) depends on Spike B (TASK-8). ``huggingface_hub`` is imported
inside the functions, so a test can load this module without the package.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path


def download(repo_id: str, revision: str, dest: Path, files: Sequence[str]) -> None:
    """Download ``files`` of ``repo_id`` at exactly ``revision`` into ``dest``."""
    from huggingface_hub import snapshot_download

    snapshot_download(repo_id, revision=revision, local_dir=dest, allow_patterns=list(files))


def files_not_at_revision(dest: Path, revision: str, files: Sequence[str]) -> list[str]:
    """Files with no valid download record at ``revision`` (missing, stale, or modified since).

    ``snapshot_download(local_dir=...)`` writes the commit it fetched each file from beside the
    files, so an older download or an edited revision is caught even though the model still loads.
    ``read_download_metadata`` also returns None for a file that is missing or modified after its
    record (checked by hand against huggingface_hub 2.4 on 2026-12-04; the tests cover only the
    missing and stale-commit cases). A modification time is not an integrity check.
    """
    from huggingface_hub.file_download import read_download_metadata

    stale = []
    for name in files:
        meta = read_download_metadata(dest, name)
        if meta is None or meta.commit_hash != revision:
            stale.append(name)
    return stale
