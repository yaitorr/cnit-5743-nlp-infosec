"""Guardrails: the repo is public (no data or derived artifacts tracked), and pins stay in sync."""

import importlib.util
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ALLOWED = {"data/README.md", "artifacts/.gitkeep", "dist/.gitkeep"}
FORBIDDEN_PREFIXES = ("data/", "artifacts/", "results/private/", "dist/")


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout
    return out.splitlines()


def test_no_data_or_artifacts_tracked():
    leaked = [f for f in tracked_files() if f.startswith(FORBIDDEN_PREFIXES) and f not in ALLOWED]
    assert not leaked, f"Sensitive paths are tracked in git: {leaked}"


@pytest.fixture
def fetch_script():
    """scripts/ is not a package, and the script defers its heavy imports, so loading is cheap."""
    spec = importlib.util.spec_from_file_location(
        "fetch_encoder", REPO / "scripts" / "fetch_encoder.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_encoder_pin_in_readme_matches_fetch_script(fetch_script):
    """The README's pinned-artifacts row and scripts/fetch_encoder.py must name the same commit."""
    assert re.fullmatch(r"[0-9a-f]{40}", fetch_script.REVISION), "REVISION must be a full SHA"

    readme = (REPO / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Pinned third-party artifacts", 1)[1].split("\n## ", 1)[0]
    rows = [
        line
        for line in section.splitlines()
        if line.startswith("|") and f"`{fetch_script.REPO_ID}`" in line
    ]
    assert len(rows) == 1, f"expected one pinned-artifacts row for {fetch_script.REPO_ID}"
    pins = re.findall(r"`([0-9a-f]{40})`", rows[0])
    assert pins == [fetch_script.REVISION], f"README pins {pins}, script {fetch_script.REVISION}"


def test_files_not_at_revision_round_trips_through_huggingface_hub(
    fetch_script, tmp_path, monkeypatch
):
    """Write download records with huggingface_hub's own writer, so API drift fails here.

    Skipped unless huggingface_hub is installed, which the default dev environment does not have.
    To run it:
    ``uv run --no-project --with pytest --with 'huggingface_hub<1' \\
    pytest tests/test_repo_hygiene.py``
    """
    pytest.importorskip("huggingface_hub")
    from huggingface_hub.file_download import write_download_metadata

    monkeypatch.setattr(fetch_script, "DEST", tmp_path)
    good = "a" * 40
    monkeypatch.setattr(fetch_script, "REVISION", good)
    wrong_commit, no_record, no_file, *fine = fetch_script.FILES
    for name in fetch_script.FILES:
        if name != no_file:
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_bytes(b"x")
    for name in (wrong_commit, no_file, *fine):
        write_download_metadata(tmp_path, name, good, "etag")
    write_download_metadata(tmp_path, wrong_commit, "b" * 40, "etag")  # overwrite with a stale one

    assert fetch_script.files_not_at_revision() == [wrong_commit, no_record, no_file]
