"""The d1 fetch script's guards on the remote code (TASK-6): what was reviewed is what would run."""

import hashlib

import pytest

from scripts import load_script


@pytest.fixture
def fetch_d1():
    return load_script("fetch_d1")


def test_reviewed_hashes_cover_exactly_the_code_files(fetch_d1):
    """A sixth .py file, or a dropped one, must not slip past the hash check."""
    assert sorted(fetch_d1.CODE_SHA256) == sorted(fetch_d1.CODE_FILES)
    python_files = {name for name in fetch_d1.FILES if name.endswith(".py")}
    assert python_files == set(fetch_d1.CODE_FILES)
    for digest in fetch_d1.CODE_SHA256.values():
        assert len(digest) == 64 and int(digest, 16) >= 0


def test_code_files_changed_reports_edited_and_missing_files(fetch_d1, tmp_path, monkeypatch):
    sources = {name: f"# {name}\n".encode() for name in fetch_d1.CODE_FILES}
    monkeypatch.setattr(
        fetch_d1, "CODE_SHA256", {n: hashlib.sha256(b).hexdigest() for n, b in sources.items()}
    )
    monkeypatch.setattr(fetch_d1, "DEST", tmp_path)
    for name, body in sources.items():
        (tmp_path / name).write_bytes(body)
    assert fetch_d1.code_files_changed() == []

    (tmp_path / "prompt.py").write_bytes(sources["prompt.py"] + b"import os\n")  # a one-line edit
    (tmp_path / "vision.py").unlink()
    assert fetch_d1.code_files_changed() == ["prompt.py", "vision.py"]


def test_check_refuses_when_code_changed(fetch_d1, monkeypatch, capsys):
    """check() must fail on changed code even when every download record is fine."""
    monkeypatch.setattr(fetch_d1, "files_not_at_revision", lambda: [])
    monkeypatch.setattr(fetch_d1, "code_files_changed", lambda: ["encoder.py"])
    assert fetch_d1.check() == 1
    assert "encoder.py" in capsys.readouterr().err


def test_snapshot_code_matches_the_reviewed_hashes(fetch_d1):
    """The real snapshot. Skipped until `uv run --no-project scripts/fetch_d1.py` has been run."""
    if not fetch_d1.DEST.is_dir():
        pytest.skip("d1 not fetched: run `uv run --no-project scripts/fetch_d1.py`")
    assert fetch_d1.code_files_changed() == []
