"""The d1 fetch script's guards: what was reviewed is what would run (TASK-6)."""

import hashlib
import json
import re
from pathlib import Path

import pytest

from scripts import load_script

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def fetch_d1():
    return load_script("fetch_d1")


@pytest.fixture
def fake_snapshot(fetch_d1, tmp_path, monkeypatch):
    """A directory that passes every check: code with registered hashes, the expected config."""
    sources = {name: f"# {name}\n".encode() for name in fetch_d1.CODE_SHA256}
    monkeypatch.setattr(
        fetch_d1, "CODE_SHA256", {n: hashlib.sha256(b).hexdigest() for n, b in sources.items()}
    )
    monkeypatch.setattr(fetch_d1, "DEST", tmp_path)
    monkeypatch.setattr(fetch_d1, "REPO_ROOT", tmp_path)  # check() prints DEST relative to it
    monkeypatch.setattr(fetch_d1, "files_not_at_revision", lambda: [])  # needs huggingface_hub
    for name, body in sources.items():
        (tmp_path / name).write_bytes(body)
    (tmp_path / "config.json").write_text(json.dumps({"auto_map": fetch_d1.EXPECTED_AUTO_MAP}))
    return tmp_path


def test_reviewed_hashes_are_sha256_and_cover_exactly_the_code_files(fetch_d1):
    """A sixth .py file, or a dropped one, must not slip past the hash check."""
    for digest in fetch_d1.CODE_SHA256.values():
        assert re.fullmatch(r"[0-9a-f]{64}", digest)
    python_files = {name for name in fetch_d1.FILES if name.endswith(".py")}
    assert python_files == set(fetch_d1.CODE_SHA256)


def test_the_doc_quotes_the_same_hashes(fetch_d1):
    """docs/d1-environment.md lists 12 digits of each hash, so a new hash must update it."""
    doc = (REPO / "docs" / "d1-environment.md").read_text(encoding="utf-8")
    for name, digest in fetch_d1.CODE_SHA256.items():
        assert f"`{digest[:12]}`" in doc, f"docs/d1-environment.md does not quote {name}'s hash"


def test_code_files_changed_reports_edited_and_missing_files(fetch_d1, fake_snapshot):
    assert fetch_d1.code_files_changed() == []

    (fake_snapshot / "prompt.py").write_bytes(b"# prompt.py\nimport os\n")  # a one-line edit
    (fake_snapshot / "vision.py").unlink()
    assert fetch_d1.code_files_changed() == ["prompt.py", "vision.py"]


def test_code_files_changed_can_check_another_directory(fetch_d1, fake_snapshot, tmp_path_factory):
    """The smoke test passes the directory transformers actually executes."""
    other = tmp_path_factory.mktemp("executed")
    assert fetch_d1.code_files_changed(other) == sorted(fetch_d1.CODE_SHA256)  # all missing
    for name in fetch_d1.CODE_SHA256:
        (other / name).write_bytes((fake_snapshot / name).read_bytes())
    assert fetch_d1.code_files_changed(other) == []


def test_a_good_snapshot_has_no_problems_and_check_passes(fetch_d1, fake_snapshot, capsys):
    assert fetch_d1.snapshot_problems() == []
    assert fetch_d1.check() == 0
    assert capsys.readouterr().out.startswith("OK:")


def test_stale_download_records_are_a_problem(fetch_d1, fake_snapshot, monkeypatch, capsys):
    monkeypatch.setattr(fetch_d1, "files_not_at_revision", lambda: ["model.safetensors"])
    (problem,) = fetch_d1.snapshot_problems()
    assert "model.safetensors" in problem and fetch_d1.REVISION in problem
    assert fetch_d1.check() == 1
    assert "model.safetensors" in capsys.readouterr().err


def test_changed_code_is_a_problem(fetch_d1, fake_snapshot, capsys):
    (fake_snapshot / "encoder.py").write_bytes(b"changed")
    (problem,) = fetch_d1.snapshot_problems()
    assert "encoder.py" in problem
    assert fetch_d1.check() == 1
    assert "encoder.py" in capsys.readouterr().err


def test_a_config_naming_other_code_is_a_problem(fetch_d1, fake_snapshot, capsys):
    other = {"AutoModel": "elsewhere.Model"}
    (fake_snapshot / "config.json").write_text(json.dumps({"auto_map": other}))
    (problem,) = fetch_d1.snapshot_problems()
    assert "elsewhere.Model" in problem
    assert fetch_d1.check() == 1
    assert "auto_map" in capsys.readouterr().err


@pytest.mark.parametrize("body", ["{not json", None])
def test_an_unreadable_config_is_a_problem_not_a_traceback(fetch_d1, fake_snapshot, body):
    """Malformed or missing config.json must come back as a message, so check() fails cleanly."""
    config = fake_snapshot / "config.json"
    if body is None:
        config.unlink()
    else:
        config.write_text(body)
    (problem,) = fetch_d1.snapshot_problems()
    assert "config.json cannot be read" in problem
    assert fetch_d1.check() == 1


def test_the_real_snapshot_is_the_reviewed_one(fetch_d1):
    """The downloaded snapshot. Skipped until `uv run --no-project scripts/fetch_d1.py` has run.

    Uses only the checks that need no huggingface_hub, so it also runs in the default environment.
    """
    if not fetch_d1.DEST.is_dir():
        pytest.skip("d1 not fetched: run `uv run --no-project scripts/fetch_d1.py`")
    assert fetch_d1.code_files_changed() == []
    assert fetch_d1.auto_map() == fetch_d1.EXPECTED_AUTO_MAP
