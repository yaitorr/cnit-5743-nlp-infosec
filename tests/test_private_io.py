"""The one gate for per-conversation output: results/private/ or artifacts/ only (decision-40)."""

import gzip
import json
import math

import pytest

from grooming_eval.private_io import (
    PRIVATE_DIRS,
    REPO_ROOT,
    private_path,
    read_records,
    replacing,
    write_records,
)


def test_the_private_directories_are_the_git_ignored_ones():
    assert set(PRIVATE_DIRS) == {"results/private", "artifacts"}
    assert (REPO_ROOT / "pyproject.toml").is_file()


@pytest.mark.parametrize("relative", ["results/private/scores.jsonl.gz", "artifacts/run/x.json"])
def test_paths_under_a_private_directory_pass_resolved(tmp_path, relative):
    assert private_path(tmp_path / relative, root=tmp_path) == (tmp_path / relative).resolve()


@pytest.mark.parametrize(
    "relative",
    [
        "results/scores.json",  # committed directory
        "results/private_scores.json",  # a sibling whose name merely starts the same
        "results/private/../scores.json",  # climbs back out
        "notebooks/x.json",
    ],
)
def test_paths_outside_are_refused(tmp_path, relative):
    with pytest.raises(ValueError, match="private"):
        private_path(tmp_path / relative, root=tmp_path)


def test_a_symlink_out_of_the_private_directory_is_refused(tmp_path):
    (tmp_path / "results" / "private").mkdir(parents=True)
    (tmp_path / "public").mkdir()
    (tmp_path / "results" / "private" / "link").symlink_to(tmp_path / "public")
    with pytest.raises(ValueError, match="private"):
        private_path(tmp_path / "results" / "private" / "link" / "x.json", root=tmp_path)


def test_the_default_root_is_the_repository(tmp_path):
    """Not the working directory: a path under the repository passes, one elsewhere does not."""
    inside = REPO_ROOT / "results" / "private" / "x.json"  # checked, never written
    assert private_path(inside) == inside.resolve()
    with pytest.raises(ValueError):
        private_path(tmp_path / "results" / "private" / "x.json")


# --- The shared file mechanics -----------------------------------------------------------------

KIND, SCHEMA = "test-records", 3


@pytest.fixture
def records_path(tmp_path):
    return tmp_path / "results" / "private" / "run" / "records.jsonl.gz"  # parents not yet made


def write(path, records, root, **header):
    options = {"kind": KIND, "schema": SCHEMA, "provenance": {"seed": 0}} | header
    return write_records(records, path, root=root, **options)


def test_records_round_trip_with_their_provenance(tmp_path, records_path):
    rows = [{"id": "c1", "x": [1, 2.5]}, {"id": "c2", "x": []}]
    assert write(records_path, rows, tmp_path) == 2
    with read_records(records_path, kind=KIND, schema=SCHEMA) as (provenance, back):
        assert dict(provenance) == {"seed": 0}
        assert list(back) == rows


def test_the_header_names_kind_schema_and_provenance(tmp_path, records_path):
    write(records_path, [], tmp_path)
    with gzip.open(records_path, "rt", encoding="utf-8") as handle:
        assert json.loads(handle.readline()) == {
            "kind": KIND,
            "schema": SCHEMA,
            "provenance": {"seed": 0},
        }


@pytest.mark.parametrize(
    ("kind", "schema"),
    [pytest.param("other-records", SCHEMA, id="other-kind"), pytest.param(KIND, 4, id="newer")],
)
def test_another_kind_or_schema_is_refused(tmp_path, records_path, kind, schema):
    """A d1 file is never read as a Sentinel cache, even at the same schema number."""
    write(records_path, [], tmp_path)
    with (
        pytest.raises(ValueError, match="schema"),
        read_records(records_path, kind=kind, schema=schema),
    ):
        pass


@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_lines_are_strict_json_and_a_refusal_leaves_no_file(tmp_path, records_path, bad):
    with pytest.raises(ValueError):
        write(records_path, [{"ok": 1}, {"bad": bad}], tmp_path)
    assert not records_path.exists()
    assert list(records_path.parent.iterdir()) == []  # no temporary file left either


def test_records_go_only_to_a_private_directory(tmp_path):
    with pytest.raises(ValueError, match="private"):
        write(tmp_path / "results" / "records.jsonl.gz", [], tmp_path)


def test_replacing_keeps_the_old_file_when_the_block_fails(tmp_path):
    target = tmp_path / "out.json"
    target.write_text("old")
    with pytest.raises(RuntimeError), replacing(target) as partial:
        partial.write_text("half")
        raise RuntimeError
    assert target.read_text() == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["out.json"]


def test_replacing_moves_the_new_file_into_place(tmp_path):
    target = tmp_path / "out.json"
    with replacing(target) as partial:
        assert partial != target and partial.parent == target.parent
        partial.write_text("new")
    assert target.read_text() == "new"
    assert [p.name for p in tmp_path.iterdir()] == ["out.json"]
