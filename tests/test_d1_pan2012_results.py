"""Track B's post-stop commands (scripts/d1_pan2012_results.py), end to end on a synthetic run.

Every record and id is synthetic; the real run's folder, data and results are never touched.
"""

import hashlib
import json
import re
from datetime import date, timedelta

import pytest
from d1_world import order_of, record, row, run_dir, write_run

from grooming_eval.alert_rule import MAIN, NO_BOOSTER, RULES
from grooming_eval.d1_results import STOP_AT, GateClosed, read_gate_file
from grooming_eval.d1_run import CALLER_KEYS, Status, read_combined
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, SUBSET_VERSION, Group
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import COMPARISON, SWEEP_SCHEMA, read_sweep
from scripts import load_script

results = load_script("d1_pan2012_results")
POS, NEG, VAL = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES
BEFORE, AFTER = STOP_AT - timedelta(hours=1), STOP_AT + timedelta(minutes=1)
LONG = [row()] * (MIN_MESSAGES - 1)  # with one more row, long enough for the flagged slice
RECORDS = [
    record("p1", POS, [*LONG, row(q06=0.9, q01=1.0)], first_suspicious=2),
    record("n1", NEG, [*LONG, row()]),
    *(record(f"v{i}", VAL, [*LONG, row(q04=0.1 * (i % 5))]) for i in range(12)),
    record("p2", POS, [row(q14=0.95, q01=0.8)], multiple_authors=False),
    record("n2", NEG, status=Status.UNREADABLE),
    record("n3", NEG, [row(q09=0.6)]),
    record("v12", VAL, status=Status.FAILED, attempts=4),
]
ORDER = [*order_of(RECORDS), (VAL, "v13")]  # v13 not yet saved: before the clock, not stopped
IDS = {r.id for r in RECORDS}


def clock(t):
    return lambda: t


@pytest.fixture
def world(tmp_path):
    out = run_dir(tmp_path)
    expect = write_run(out, RECORDS, ORDER, root=tmp_path)
    return tmp_path, out, expect


def no_id_in(text):
    """No record id appears as a whole token, quoted in JSON or not."""
    return not any(re.search(rf"(?<![\w-]){re.escape(cid)}(?![\w-])", text) for cid in IDS)


def test_no_id_in_finds_ids_in_json_and_prose():
    assert not no_id_in(json.dumps({"ids": ["p1", "n2"]}))
    assert not no_id_in("left out: v12")
    assert no_id_in("q01 p10 v123 alert-rule")


def test_the_check_is_refused_before_the_stop(world, tmp_path):
    _, out, expect = world
    with pytest.raises(SystemExit, match="not stopped"):
        results.check(out, ORDER, expect, output=tmp_path / "c.json", now=clock(BEFORE))
    assert not (tmp_path / "c.json").exists()


def test_a_rehearsal_writes_nothing_and_shows_no_outcome(world, tmp_path, capsys):
    _, out, expect = world
    output = tmp_path / "c.json"
    assert (
        results.check(out, ORDER, expect, rehearse=True, output=output, now=clock(BEFORE)) is None
    )
    printed = capsys.readouterr().err
    assert not output.exists()
    assert "12 scored validation negatives (1 left out)" in printed
    assert not any(word in printed for word in ("pass", "near", "miss", "threshold", "score "))


def test_the_check_does_not_replace_its_output_without_force(world, tmp_path):
    _, out, expect = world
    output = tmp_path / "c.json"
    output.write_text("{}")
    with pytest.raises(SystemExit, match="force"):
        results.check(out, ORDER, expect, output=output, now=clock(AFTER))
    assert output.read_text() == "{}"
    results.check(out, ORDER, expect, force=True, output=output, now=clock(AFTER))
    assert json.loads(output.read_text())["rule_fingerprint"] == MAIN.fingerprint()


def test_after_the_stop_the_check_is_written_with_no_id(world, tmp_path, capsys):
    _, out, expect = world
    output = tmp_path / "c.json"
    check = results.check(out, ORDER, expect, output=output, now=clock(AFTER))
    data = json.loads(output.read_text())
    assert data["rule_fingerprint"] == MAIN.fingerprint()
    assert (data["n_negatives"], data["n_left_out"]) == (12, 1)
    assert data["revision_needed"] == check.revision_needed
    assert no_id_in(output.read_text()) and no_id_in(capsys.readouterr().err)


def gate_and_check(root, *, rule_fingerprint=None):
    check_sample = root / "results" / "check.json"
    check_sample.parent.mkdir(parents=True, exist_ok=True)
    check_sample.write_text('{"verdict": "within"}\n')
    alone = root / "results" / "alone.json"
    alone.write_text(json.dumps({"rule_fingerprint": rule_fingerprint or MAIN.fingerprint()}))
    path = root / "results" / "gate.json"
    results.gate(
        attested_by="yaitorr",
        rule_commit="abc1234",
        check_sample=check_sample,
        check=alone,
        path=path,
        today=date(2026, 12, 14),
    )
    return path, check_sample


def test_the_gate_command_refuses_a_second_gate_a_missing_document_or_another_rules_check(
    tmp_path,
):
    path, check_sample = gate_and_check(tmp_path)
    alone = tmp_path / "results" / "alone.json"
    kwargs = {"attested_by": "yaitorr", "rule_commit": "abc", "check_sample": check_sample}
    with pytest.raises(SystemExit, match="exists"):
        results.gate(**kwargs, check=alone, path=path)
    other = tmp_path / "results" / "other-gate.json"
    with pytest.raises(SystemExit, match="check document"):
        results.gate(**kwargs | {"check_sample": tmp_path / "none.json"}, check=alone, path=other)
    alone.write_text(json.dumps({"rule_fingerprint": NO_BOOSTER.fingerprint()}))
    with pytest.raises(SystemExit, match="run the check"):
        results.gate(**kwargs, check=alone, path=other)
    assert not other.exists()


def test_the_gate_command_records_the_rule_and_the_check_documents_hash(tmp_path):
    path, check_sample = gate_and_check(tmp_path)
    gate = read_gate_file(path)
    assert gate.rule_fingerprint == MAIN.fingerprint() and gate.sample_check == "reported"
    assert gate.check_sample_sha256 == hashlib.sha256(check_sample.read_bytes()).hexdigest()


def opened(world):
    root, out, expect = world
    path, check_sample = gate_and_check(root)
    cache = root / "results" / "private" / "answers.jsonl.gz"
    n = results.open_test_set(
        out,
        ORDER,
        expect,
        cache=cache,
        gate_file=path,
        check_sample=check_sample,
        root=root,
        now=clock(AFTER),
    )
    return cache, n


def test_open_writes_the_cache_and_prints_counts_only(world, capsys):
    cache, n = opened(world)
    assert n == len(RECORDS)
    with read_combined(cache, expect=world[2]) as (_, records):
        assert list(records) == RECORDS
    printed = capsys.readouterr().err
    assert "test-negatives: 1 unreadable, 0 failed" in printed
    assert "validation-negatives: 0 unreadable, 1 failed" in printed
    assert no_id_in(printed)


def test_open_is_refused_before_the_stop_and_writes_nothing(world):
    root, out, expect = world
    path, check_sample = gate_and_check(root)
    cache = root / "results" / "private" / "a.jsonl.gz"
    with pytest.raises(GateClosed, match="stopped"):
        results.open_test_set(
            out,
            ORDER,
            expect,
            cache=cache,
            gate_file=path,
            check_sample=check_sample,
            root=root,
            now=clock(BEFORE),
        )
    assert not cache.exists()


def counts(populations):
    """The parts of ``results/pan2012_eval_subset_counts.json`` a sampling reads."""
    return {
        "subset_version": SUBSET_VERSION,
        "prefix_cap": PREFIX_CAP,
        "floor": FLOOR,
        "groups": {
            g.value: {
                "population": {
                    "full": {"conversations": full},
                    "flagged": {"conversations": flagged},
                }
            }
            for g, (full, flagged) in populations.items()
        },
    }


def test_the_sweep_covers_every_rule_on_the_comparison(world, tmp_path):
    cache, _ = opened(world)
    counts_path = tmp_path / "counts.json"
    counts_path.write_text(json.dumps(counts({POS: (20, 10), NEG: (200, 100), VAL: (300, 150)})))
    output = tmp_path / "results" / "sweep.json"
    carve_out = CarveOutCounts(
        share=0.1,
        salt="s",
        n_groups=(10, 2),
        n_validation_groups=(3, 0),
        n_index_side=(700, 20),
        n_validation=(300, 0),
        largest_group=(5, 2),
    )
    gate_path = world[0] / "results" / "gate.json"
    results.sweep(
        world[2], carve_out, cache=cache, counts=counts_path, gate_file=gate_path, output=output
    )
    swept = read_sweep(output)
    assert swept.schema == SWEEP_SCHEMA and swept.evaluation == COMPARISON
    assert {row.configuration.score for row in swept.rows} == {r.name for r in RULES}
    assert swept.meta.settings[MAIN.name] == MAIN.fingerprint()
    assert swept.meta.settings["n_validation_records"] == 12  # v12 failed: left out
    assert swept.meta.pins == {
        "d1_revision": "rev-1",
        "device": "mps",
        "dtype": "float16",
        "render": "transcript",
    }
    assert "question_ids" not in swept.meta.settings
    assert swept.meta.settings["window"] == "none"
    groups = swept.sampling.groups
    assert (groups[NEG].unreadable, groups[NEG].failed) == (1, 0)
    assert (groups[VAL].unreadable, groups[VAL].failed) == (0, 1)
    assert (groups[POS].realized, groups[NEG].realized, groups[VAL].realized) == (2, 3, 13)
    assert no_id_in(output.read_text())


def test_sweep_and_age_share_refuse_a_cache_opened_for_another_rule(world, tmp_path):
    cache, _ = opened(world)
    gate_path = world[0] / "results" / "gate.json"
    with pytest.raises(SystemExit, match="another rule"):
        results.write_age_share(
            world[2], cache=cache, rule=NO_BOOSTER, gate_file=gate_path, output=tmp_path / "a"
        )
    with pytest.raises(SystemExit, match="another rule"):
        results.sweep(world[2], None, cache=cache, rules=(NO_BOOSTER,), gate_file=gate_path)


def test_age_share_is_written_by_group(world, tmp_path):
    cache, _ = opened(world)
    output = tmp_path / "age.json"
    results.write_age_share(
        world[2], cache=cache, gate_file=world[0] / "results" / "gate.json", output=output
    )
    data = json.loads(output.read_text())
    by_group = {g["group"]: (g["n_yes"], g["n_scored"]) for g in data["groups"]}
    assert by_group == {str(POS): (2, 2), str(NEG): (0, 2), str(VAL): (0, 12)}
    assert data["rule_fingerprint"] == MAIN.fingerprint()


@pytest.mark.parametrize(
    "argv",
    [
        ["open", "--rehearse"],
        ["sweep", "--force"],
        ["gate"],
        ["gate", "--attested-by", "yaitorr"],
    ],
)
def test_the_command_line_refuses_misused_flags(argv, monkeypatch):
    monkeypatch.setattr(results, "gate", lambda **_: pytest.fail("gate must not run"))
    with pytest.raises(SystemExit) as refused:
        results.main(argv)
    assert refused.value.code == 2  # argparse's usage error, before any step runs


@pytest.mark.parametrize(
    ("argv", "step", "expected_kwargs"),
    [
        (["check", "--rehearse", "--out", "RUN"], "check", {"rehearse": True, "force": False}),
        (["check", "--force", "--out", "RUN"], "check", {"rehearse": False, "force": True}),
        (["open", "--out", "RUN"], "open_test_set", {}),
    ],
)
def test_the_command_line_passes_out_and_flags_to_the_step(
    argv, step, expected_kwargs, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(results, "expected", lambda data: (ORDER, {"e": 1}, None))
    monkeypatch.setattr(results, step, lambda *args, **kwargs: calls.append((args, kwargs)))
    argv = [str(tmp_path) if a == "RUN" else a for a in argv]
    assert results.main(argv) == 0
    ((args, kwargs),) = calls
    assert args == (tmp_path, ORDER, {"e": 1}) and kwargs == expected_kwargs


def test_the_results_script_rebuilds_exactly_the_caller_keys_the_run_records(monkeypatch):
    run_script = load_script("run_d1_pan2012")
    monkeypatch.setattr(run_script, "environment_pins", lambda packages: {"torch": "x"})
    scoring = run_script.scoring_caller(question_set_version=4)
    assert scoring.keys() == CALLER_KEYS
    full = run_script.caller_provenance(question_set_version=4, commit="c", purpose="run")
    assert {k: full[k] for k in scoring} == scoring
