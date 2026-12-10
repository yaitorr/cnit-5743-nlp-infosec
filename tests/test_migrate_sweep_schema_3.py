"""The one-off migration of a schema-2 sweep to schema 3 (decision-114).

A schema-2 file is a schema-3 full-split file without what schema 3 added, so most tests take a
schema-3 file, remove those parts, and check the migration puts back exactly what was there. That
inverse is this file's own, so the last test checks the one real schema-2 file, Sentinel's
committed sweep (an aggregate), against a fingerprint of its content taken before migration.
Synthetic records otherwise (``subset_world``'s).
"""

import hashlib
import json
from pathlib import Path

import pytest
from subset_world import full_file

from grooming_eval.evaluation import FULL_SPLIT, Population, read_sweep, write_sweep
from scripts import load_script

migrate = load_script("migrate_sweep_schema_3")


def as_schema_2(document):
    """``document`` as TASK-11 wrote it: no evaluation, sampling or populations."""
    old = {k: v for k, v in document.items() if k not in {"evaluation", "sampling"}}
    old["schema"] = 2
    old["rows"] = [
        {k: v for k, v in row.items() if k not in {"evaluation", "population"}}
        for row in document["rows"]
    ]
    old["curves"] = [
        {k: v for k, v in curve.items() if k != "evaluation"} for curve in document["curves"]
    ]
    return old


@pytest.fixture
def written(tmp_path):
    path = tmp_path / "sweep.json"
    write_sweep(full_file(), path)
    return path


def test_upgrade_restores_what_schema_3_added(written):
    document = json.loads(written.read_text(encoding="utf-8"))
    assert migrate.upgrade(as_schema_2(document)) == document


def test_main_rewrites_the_file_in_place_as_write_sweep_would(written):
    """Read back equal, and byte for byte what ``write_sweep`` writes, key order included."""
    expected = written.read_text(encoding="utf-8")
    old = as_schema_2(json.loads(expected))
    written.write_text(json.dumps(old, indent=2), encoding="utf-8")
    migrate.main([str(written)])
    assert written.read_text(encoding="utf-8") == expected
    assert read_sweep(written) == full_file()


@pytest.mark.parametrize("schema", [1, 3])
def test_only_schema_2_is_upgraded(written, schema):
    document = json.loads(written.read_text(encoding="utf-8")) | {"schema": schema}
    with pytest.raises(ValueError, match="schema"):
        migrate.upgrade(document)


def test_a_file_that_fails_the_checks_is_left_as_it_was(written):
    """A schema-2 file holding one cell twice fails SweepFile's checks (decision-101); the
    migration refuses before it replaces anything."""
    old = as_schema_2(json.loads(written.read_text(encoding="utf-8")))
    old["rows"][1]["configuration"] = old["rows"][0]["configuration"]
    old["rows"][1]["max_fpr"] = old["rows"][0]["max_fpr"]
    old["rows"][1]["slice"] = old["rows"][0]["slice"]
    before = json.dumps(old, indent=2)
    written.write_text(before, encoding="utf-8")
    with pytest.raises(ValueError):
        migrate.main([str(written)])
    assert written.read_text(encoding="utf-8") == before


# SHA-256 of the committed schema-2 sweep's rows, curves, grid and meta, as canonical JSON (sorted
# keys, no spaces), taken before the migration ran.
SCHEMA_2_CONTENT = "c4dcb279c2c6ae27c2aceb2749b2e30d393e1a595aeada7129234d9ba39cd96a"
COMMITTED = Path(__file__).resolve().parents[1] / "results" / "sentinel_pan2012_sweep.json"


def test_the_committed_sweep_was_migrated_without_changing_a_number():
    """Every row and curve keeps its values; what schema 3 added is the full split's: its own
    counts as population, and no sampling."""
    document = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert document["schema"] == 3
    old = as_schema_2(document)
    content = {k: old[k] for k in ("rows", "curves", "grid", "meta")}
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode()).hexdigest() == SCHEMA_2_CONTENT
    file = read_sweep(COMMITTED)
    assert (file.evaluation, file.sampling) == (FULL_SPLIT, None)
    for row in file.rows:
        assert row.population == Population(negatives=row.fp + row.tn, positives=row.tp + row.fn)
