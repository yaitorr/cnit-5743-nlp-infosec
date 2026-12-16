"""The PAN-2012 test-read gate and the run readers it rests on (decisions 118, 123 and 127).

The tests write synthetic runs (``d1_world``) and spy on every gzip file opened, so "no test record
is read before the gate" is checked as files opened, not trusted from the code's structure.
"""

import ast
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from d1_world import (
    Opened,
    check_sample_bytes,
    held_lock,
    order_of,
    poison,
    provenance,
    record,
    row,
    run_dir,
    write_run,
)
from fakes import make_conversation

from grooming_eval import d1_results, d1_run
from grooming_eval.alert_rule import MAIN, NO_BOOSTER
from grooming_eval.d1_results import (
    STOP_AT,
    GateClosed,
    GateFile,
    GatePass,
    combine_pan2012,
    left_out_ids,
    open_gate,
    question_findings,
    read_gate_file,
    read_question_share,
    realized_order,
    recorded_provenance,
    run_stopped,
    validation_records,
    write_gate_file,
)
from grooming_eval.d1_run import (
    ATTEMPTS,
    SCORING_KEYS,
    SUFFIX,
    Status,
    combine_records,
    lock_free,
    order_sha256,
    read_combined,
    read_run,
    record_path,
    retry_pending,
    scoring_provenance,
)
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.detectors.d1 import D1Detector, transcript
from grooming_eval.questions import load as load_questions
from grooming_eval.report import Rate
from grooming_eval.subset_check import check_from_document
from scripts import load_script

POS, NEG, VAL = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES
BEFORE = STOP_AT - timedelta(hours=1)
AFTER = STOP_AT + timedelta(minutes=1)
RECORDS = [
    record("p1", POS, [row(), row(q06=0.8)], first_suspicious=2),
    record("n1", NEG),
    record("v1", VAL, [row(), row(), row(q14=0.95)]),
    record("p2", POS),
    record("n2", NEG, status=Status.UNREADABLE),
    record("v2", VAL),
    record("v3", VAL, status=Status.FAILED, attempts=ATTEMPTS + 1),
]
ORDER = order_of(RECORDS) + [(POS, "p3"), (NEG, "n3"), (VAL, "v4")]  # three not yet scored
TEST_IDS = {cid for g, cid in ORDER if g is not VAL}


def clock(t):
    return lambda: t


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def out(root):
    return run_dir(root)


@pytest.fixture
def opened(monkeypatch):
    return Opened().install(monkeypatch)


def saved(out, root, records=RECORDS, order=ORDER):
    return write_run(out, records, order, root=root)


CHECK_TEXT = check_sample_bytes()  # a passing step-1 check (decision-134)
CHECK_SHA256 = hashlib.sha256(CHECK_TEXT).hexdigest()


def check_of(gate_path: Path) -> Path:
    """The sample-check document ``gate_file`` writes beside a gate file (decision-130)."""
    return gate_path.parent / "check_sample.json"


def gate_file(path, *, fingerprint=None, sample_check="reported", check=CHECK_TEXT) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    check_of(path).write_bytes(check)
    write_gate_file(
        GateFile(
            rule_fingerprint=fingerprint or MAIN.fingerprint(),
            rule_commit="abc1234",
            sample_check=sample_check,
            check_sample_sha256=hashlib.sha256(check).hexdigest(),
            attested_by="yaitorr",
            attested_on=date(2026, 12, 14),
        ),
        path,
    )
    return path


def as_json(provenance_):
    """A provenance as a file holds it (tuples read back as lists), every scoring key."""
    return json.loads(json.dumps({k: provenance_[k] for k in SCORING_KEYS}))


def by_id(records):
    return [r.id for r in records]


# --- d1_run additions ----------------------------------------------------------------------------


def test_order_sha256_is_the_hash_scoring_provenance_records():
    conversations = [
        (str(POS), make_conversation("p1", Split.TEST, ["a"], label=True)),
        (str(VAL), make_conversation("v1", Split.VALIDATION, ["b"])),
    ]
    detector = D1Detector(
        None,
        questions={"q01": {"type": "noul", "instructions": "?"}},
        combine=lambda answers: 0.0,
        render=transcript,
        name="fake",
        batch_size=1,
        max_state_tokens=100,
    )
    caller = {k: "x" for k in ("question_set_version", "d1_revision", "device", "dtype", "render")}
    recorded = scoring_provenance(detector, conversations, cap=50, caller=caller)
    assert order_sha256([(g, c.id) for g, c in conversations]) == recorded["order_sha256"]
    assert order_sha256([(POS, "p1"), (VAL, "v1")]) == recorded["order_sha256"]  # enum or str
    assert order_sha256([(VAL, "v1"), (POS, "p1")]) != recorded["order_sha256"]


def test_a_missing_run_folder_is_lock_free_and_not_created(out):
    assert lock_free(out)
    assert not out.exists()


def test_a_held_lock_is_not_free_and_a_released_one_is(out):
    with held_lock(out):
        assert not lock_free(out)
    assert lock_free(out)  # the lock file stays, but nobody holds it


def test_lock_free_gives_the_lock_back(out):
    assert lock_free(out)
    with held_lock(out):  # would raise if lock_free had kept it
        pass


@pytest.mark.parametrize(("attempts", "pending"), [(ATTEMPTS, True), (ATTEMPTS + 1, False)])
def test_a_failed_record_is_pending_until_its_retry(out, root, attempts, pending):
    records = [record("v1", VAL), record("n1", NEG, status=Status.FAILED, attempts=attempts)]
    expect = write_run(out, records, order_of(records), root=root)
    assert retry_pending(out, expect=expect) is pending


def test_nothing_is_pending_without_a_failed_record(out, root):
    records = [record("v1", VAL), record("n1", NEG, status=Status.UNREADABLE)]
    expect = write_run(out, records, order_of(records), root=root)
    assert not retry_pending(out, expect=expect)


def test_retry_pending_checks_the_provenance(out, root):
    saved(out, root)
    with pytest.raises(ValueError, match="provenance"):
        retry_pending(out, expect=provenance(ORDER, device="cpu"))


def test_read_run_by_ids_opens_only_those_files_in_that_order(out, root, opened):
    expect = saved(out, root)
    with read_run(out, expect=expect, ids=["v2", "missing", "v1"]) as (found, records):
        assert by_id(records) == ["v2", "v1"]
    assert opened.ids() == {"v2", "v1"}
    assert found == as_json(expect)


def test_read_run_by_no_ids_opens_nothing(out, root, opened):
    expect = saved(out, root)
    with read_run(out, expect=expect, ids=[]) as (found, records):
        assert list(records) == []
    assert found == as_json(expect)
    assert opened.names == []


def test_read_run_by_ids_checks_each_files_provenance(out, root):
    saved(out, root)
    with (
        pytest.raises(ValueError, match="provenance"),
        read_run(out, expect=provenance(ORDER, dtype="float32"), ids=["v1"]) as (_, records),
    ):
        list(records)


def test_combine_records_writes_the_run_in_order_and_reads_back(out, root):
    expect = saved(out, root)
    cache = root / "results" / "private" / "combined.jsonl.gz"
    assert combine_records(out, cache, ORDER, expect=expect, root=root) == len(RECORDS)
    with read_combined(cache, expect=expect) as (found, records):
        records = list(records)
    assert records == RECORDS  # realized order, every field, every status
    assert found == as_json(expect)


def test_combine_records_refuses_a_gap_a_wrong_order_and_a_public_path(out, root):
    expect = saved(out, root, records=[r for r in RECORDS if r.id != "n1"])
    cache = root / "results" / "private" / "combined.jsonl.gz"
    with pytest.raises(ValueError):
        combine_records(out, cache, ORDER, expect=expect, root=root)  # n1 missing: a gap
    expect = saved(out, root)
    with pytest.raises(ValueError, match="order"):
        combine_records(out, cache, ORDER[:-1], expect=expect, root=root)
    public = root / "results" / "combined.jsonl.gz"
    with pytest.raises(ValueError):
        combine_records(out, public, ORDER, expect=expect, root=root)
    assert not cache.exists() and not public.exists()  # a refused combine leaves no file


def test_read_combined_checks_kind_and_provenance(out, root):
    expect = saved(out, root)
    cache = root / "results" / "private" / "combined.jsonl.gz"
    combine_records(out, cache, ORDER, expect=expect, root=root)
    with (
        pytest.raises(ValueError, match="provenance"),
        read_combined(cache, expect=provenance(ORDER, device="cpu")) as (_, records),
    ):
        list(records)
    with pytest.raises(ValueError), read_combined(record_path(out, "v1"), expect=expect) as (_, rs):
        list(rs)  # a per-conversation file is not a combined cache


# --- realized_order and validation_records: before the gate --------------------------------------


def test_realized_order_reads_file_names_only(out, root, opened):
    expect = saved(out, root)
    poison(out, {r.id for r in RECORDS})  # no record, test or validation, may be read
    assert realized_order(out, ORDER, expect=expect) == ORDER[: len(RECORDS)]
    assert opened.names == []


def test_realized_order_skips_partial_and_dot_files(out, root):
    expect = saved(out, root)
    record_path(out, "p3").with_name(f"p3{SUFFIX}.partial").write_bytes(b"")
    record_path(out, "p3").with_name(f".p3{SUFFIX}").write_bytes(b"")  # ends in the suffix
    with held_lock(out):  # and a held lock does not stop a read of the names
        assert realized_order(out, ORDER, expect=expect) == ORDER[: len(RECORDS)]


def test_realized_order_refuses_a_gap_and_an_altered_order(out, root):
    expect = saved(out, root, records=[r for r in RECORDS if r.id != "n1"])
    with pytest.raises(ValueError, match="not done"):  # eval_subset.realized's gap
        realized_order(out, ORDER, expect=expect)
    expect = saved(out, root)
    with pytest.raises(ValueError, match="order"):
        realized_order(out, ORDER[:-1], expect=expect)


def test_realized_order_refuses_an_unknown_group(out, root):
    odd = [*ORDER, ("conda-negatives", "c1")]
    expect = saved(out, root) | {"order_sha256": order_sha256(odd)}
    with pytest.raises(ValueError, match="group"):
        realized_order(out, odd, expect=expect)


# --- recorded_provenance and left_out_ids (decision-129) ----------------------------------------


def test_recorded_provenance_is_the_runs_own_from_a_validation_header(out, root, opened):
    expect = saved(out, root)
    poison(out, TEST_IDS & {r.id for r in RECORDS})
    assert recorded_provenance(out, ORDER) == as_json(expect)
    assert opened.ids() <= {"v1", "v2", "v3"} and len(opened.names) == 1


def test_recorded_provenance_needs_a_validation_record(out, root):
    write_run(out, [r for r in RECORDS if Group(r.group) is not VAL], ORDER, root=root)
    with pytest.raises(ValueError, match="validation"):
        recorded_provenance(out, ORDER)


def test_left_out_ids_are_each_groups_unreadable_and_failed_ids(out, root):
    expect = saved(out, root)
    cache = root / "results" / "private" / "combined.jsonl.gz"
    combine_records(out, cache, ORDER, expect=expect, root=root)
    none = (frozenset(), frozenset())
    found = {g: ids for g, ids in left_out_ids(cache, expect=expect).items() if ids != none}
    assert found == {NEG: (frozenset({"n2"}), frozenset()), VAL: (frozenset(), frozenset({"v3"}))}
    assert all(isinstance(g, Group) for g in left_out_ids(cache, expect=expect))


def test_left_out_ids_hold_both_kinds_and_several_ids_in_one_group(out, root):
    records = [
        record("v1", VAL, status=Status.UNREADABLE),
        record("v2", VAL, status=Status.FAILED, attempts=ATTEMPTS + 1),
        record("v3", VAL, status=Status.FAILED, attempts=ATTEMPTS + 1),
        record("v4", VAL),
    ]
    order = order_of(records)
    expect = write_run(out, records, order, root=root)
    cache = root / "results" / "private" / "combined.jsonl.gz"
    combine_records(out, cache, order, expect=expect, root=root)
    assert left_out_ids(cache, expect=expect)[VAL] == (
        frozenset({"v1"}),
        frozenset({"v2", "v3"}),
    )


def test_left_out_ids_check_the_caches_provenance_and_name_no_id(out, root):
    expect = saved(out, root)
    cache = root / "results" / "private" / "combined.jsonl.gz"
    combine_records(out, cache, ORDER, expect=expect, root=root)
    with pytest.raises(ValueError, match="provenance") as refused:
        left_out_ids(cache, expect=provenance(ORDER, device="cpu"))
    assert not any(r.id in str(refused.value) for r in RECORDS)


def test_validation_records_are_the_realized_validation_ones_in_order(out, root, opened):
    expect = saved(out, root)
    poison(out, TEST_IDS & {r.id for r in RECORDS})  # any read of a test file now fails
    records = validation_records(out, ORDER, expect=expect)
    assert by_id(records) == ["v1", "v2", "v3"]
    assert records == [r for r in RECORDS if r.id in {"v1", "v2", "v3"}]
    assert not opened.ids() & TEST_IDS


def test_an_altered_order_is_refused_before_any_file_is_opened(out, root, opened):
    expect = saved(out, root)
    altered = [(g, cid) for g, cid in ORDER if cid != "n3"]
    with pytest.raises(ValueError, match="order"):
        validation_records(out, altered, expect=expect)
    assert opened.names == []


def test_an_unknown_group_is_refused(out, root):
    expect = saved(out, root)
    odd = [*ORDER, ("conda-negatives", "c1")]
    expect = expect | {"order_sha256": order_sha256(odd)}
    with pytest.raises(ValueError, match="group"):
        validation_records(out, odd, expect=expect)


def test_a_validation_file_holding_a_test_record_is_refused(out, root):
    records = [*RECORDS[:5], record("v2", VAL, split=Split.TEST), RECORDS[6]]
    expect = write_run(out, records, ORDER, root=root)
    with pytest.raises(ValueError, match="split"):
        validation_records(out, ORDER, expect=expect)


def test_a_validation_file_holding_another_groups_record_is_refused(out, root):
    records = [*RECORDS[:5], record("v2", NEG), RECORDS[6]]
    expect = write_run(out, records, ORDER, root=root)
    with pytest.raises(ValueError, match="group"):
        validation_records(out, ORDER, expect=expect)


def test_validation_records_refuse_a_gap(out, root):
    expect = saved(out, root, records=[r for r in RECORDS if r.id != "n1"])
    with pytest.raises(ValueError):
        validation_records(out, ORDER, expect=expect)


# --- run_stopped (decisions 106, 118, 127) --------------------------------------------------------


def test_a_run_holding_its_lock_has_not_stopped_even_after_the_clock(out, root):
    expect = saved(out, root)
    with held_lock(out):
        assert not run_stopped(out, ORDER, expect=expect, now=clock(AFTER))


def test_a_crashed_run_before_the_clock_has_not_stopped_and_reads_no_test_file(out, root):
    expect = saved(out, root)  # lock free, three ids not saved
    poison(out, TEST_IDS & {r.id for r in RECORDS})  # not all saved: no status needs reading
    assert not run_stopped(out, ORDER, expect=expect, now=clock(BEFORE))


def test_run_stopped_checks_the_order_first(out, root):
    expect = saved(out, root)
    with pytest.raises(ValueError, match="order"):
        run_stopped(out, ORDER[:-1], expect=expect, now=clock(AFTER))


def test_a_free_run_after_the_clock_has_stopped_whatever_is_saved(out, root):
    expect = saved(out, root)
    poison(out, TEST_IDS & {r.id for r in RECORDS})  # after the clock no status needs reading
    assert run_stopped(out, ORDER, expect=expect, now=clock(AFTER))
    assert run_stopped(out, ORDER, expect=expect, now=clock(STOP_AT))


def test_a_finished_run_before_the_clock_has_stopped(out, root):
    order = order_of(RECORDS)
    expect = write_run(out, RECORDS, order, root=root)
    assert run_stopped(out, order, expect=expect, now=clock(BEFORE))


def test_a_finished_run_with_a_retry_due_has_not_stopped(out, root):
    records = [*RECORDS[:-1], record("v3", VAL, status=Status.FAILED, attempts=ATTEMPTS)]
    order = order_of(records)
    expect = write_run(out, records, order, root=root)
    assert not run_stopped(out, order, expect=expect, now=clock(BEFORE))
    assert run_stopped(out, order, expect=expect, now=clock(AFTER))  # no resume can follow


def test_stop_at_is_noon_new_york_on_december_14_and_the_scripts_own():
    assert STOP_AT.isoformat() == "2026-12-14T12:00:00-05:00"
    assert load_script("run_d1_pan2012").STOP_AT is STOP_AT


# --- The gate file ------------------------------------------------------------------------------


def test_a_gate_file_reads_back_as_written(root):
    path = gate_file(root / "results" / "gate.json")
    assert read_gate_file(path) == GateFile(
        rule_fingerprint=MAIN.fingerprint(),
        rule_commit="abc1234",
        sample_check="reported",
        check_sample_sha256=CHECK_SHA256,
        attested_by="yaitorr",
        attested_on=date(2026, 12, 14),
    )


def test_a_gate_file_refuses_a_private_path_and_an_unreported_check(root):
    with pytest.raises(ValueError):
        gate_file(root / "results" / "private" / "gate.json")
    with pytest.raises(ValueError, match="reported"):
        gate_file(root / "results" / "gate.json", sample_check="pending")


def test_reading_a_missing_or_foreign_gate_file_fails(root):
    with pytest.raises(FileNotFoundError):
        read_gate_file(root / "results" / "none.json")
    path = gate_file(root / "results" / "gate.json")
    data = json.loads(path.read_text()) | {"schema": 99}
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="schema"):
        read_gate_file(path)
    path = gate_file(root / "results" / "gate.json")
    data = json.loads(path.read_text())
    del data["attested_by"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="attested_by"):
        read_gate_file(path)
    path = gate_file(root / "results" / "gate.json")
    data = json.loads(path.read_text())
    del data["check_sample_sha256"]  # a gate file from before decision-130
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="check_sample_sha256"):
        read_gate_file(path)


# --- open_gate ----------------------------------------------------------------------------------


def test_the_gate_opens_when_every_condition_holds(out, root):
    expect = saved(out, root)
    poison(out, TEST_IDS & {r.id for r in RECORDS})  # after the clock it reads no test file
    path = gate_file(root / "results" / "gate.json")
    gate = open_gate(
        out,
        ORDER,
        expect=expect,
        rule=MAIN,
        gate_file=path,
        check_sample=check_of(path),
        now=clock(AFTER),
    )
    assert gate == GatePass(
        out_dir=out.resolve(),
        order_sha256=expect["order_sha256"],
        rule_fingerprint=MAIN.fingerprint(),
        opened_at=AFTER,
    )


def test_the_gate_names_every_unmet_condition_and_no_id(out, root):
    expect = saved(out, root)
    with pytest.raises(GateClosed) as refused:
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=root / "none.json",
            check_sample=root / "none-check.json",
            now=clock(BEFORE),
        )
    message = str(refused.value)
    assert "stopped" in message and "gate file" in message and "check document" in message
    assert not any(cid in message for _, cid in ORDER)


def test_an_unreadable_gate_file_closes_the_gate(out, root):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    path.write_text(json.dumps(json.loads(path.read_text()) | {"schema": 99}))
    with pytest.raises(GateClosed, match="unreadable"):
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )


def test_the_gate_refuses_another_rules_fingerprint(out, root):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json", fingerprint=NO_BOOSTER.fingerprint())
    with pytest.raises(GateClosed, match="fingerprint"):
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )


def test_the_gate_refuses_a_changed_or_missing_check_document(out, root):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    check_of(path).write_bytes(CHECK_TEXT + b" ")  # still a passing check, other bytes
    with pytest.raises(GateClosed, match="does not hash") as changed:
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )
    assert not any(cid in str(changed.value) for _, cid in ORDER)
    check_of(path).unlink()
    with pytest.raises(GateClosed, match="check document"):
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )


def tampered_pass() -> bytes:
    """A failing check whose stored verdict was edited to a pass: ``check_from_document``
    recomputes the verdict from the counts and refuses it."""
    document = json.loads(check_sample_bytes(passed=False))
    document["passed"] = True
    return json.dumps(document).encode()


def overflowing() -> bytes:
    """A count too large for the Wilson interval's floating point: an ``OverflowError``."""
    document = json.loads(check_sample_bytes())
    document["points"][0]["sample_n_negatives"] = 10**400
    return json.dumps(document).encode()


def test_the_synthetic_check_documents_read_back_as_built():
    assert check_from_document(json.loads(check_sample_bytes())).passed is True
    assert check_from_document(json.loads(check_sample_bytes(passed=False))).passed is False


NOT_A_PASS = [
    (check_sample_bytes(passed=False), "records a failed check"),
    (check_sample_bytes(whole=True), "not step 1's sample check"),
    (tampered_pass(), "not a readable check"),
    (overflowing(), "not a readable check"),
    (b'{"verdict": "within intervals"}\n', "not a readable check"),
    (b"not json", "not a readable check"),
]


@pytest.mark.parametrize(("check", "reason"), NOT_A_PASS)
def test_the_gate_refuses_a_check_document_that_does_not_record_a_pass(out, root, check, reason):
    """decision-134: a document that is not a passing step-1 check keeps the gate closed, even
    when the gate file hashed exactly that document."""
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json", check=check)
    with pytest.raises(GateClosed, match=reason):
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )


def test_a_failing_rerun_over_a_gated_check_names_the_failure_and_the_hash(out, root):
    """The gate file hashed a passing check, then a failing rerun replaced it: the gate names
    every condition that fails, so both the failed check and the changed hash."""
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    check_of(path).write_bytes(check_sample_bytes(passed=False))
    with pytest.raises(GateClosed, match="records a failed check") as closed:
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )
    assert "does not hash" in str(closed.value)


def test_the_gate_refuses_an_unreported_sample_check(out, root):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    path.write_text(json.dumps(json.loads(path.read_text()) | {"sample_check": "pending"}))
    with pytest.raises(GateClosed, match="sample check"):
        open_gate(
            out,
            ORDER,
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )


def test_the_gate_refuses_an_altered_order_before_anything_else(out, root, opened):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    with pytest.raises(ValueError, match="order"):
        open_gate(
            out,
            ORDER[:-1],
            expect=expect,
            rule=MAIN,
            gate_file=path,
            check_sample=check_of(path),
            now=clock(AFTER),
        )
    assert not opened.ids() & TEST_IDS


def test_opening_the_gate_before_the_clock_builds_no_record(out, root, monkeypatch):
    """Before the clock stop the gate reads status and attempts, never a record's answers
    (decision-127): it never rebuilds a ``D1Record``."""
    order = order_of(RECORDS)
    expect = write_run(out, RECORDS, order, root=root)
    path = gate_file(root / "results" / "gate.json")

    def refuse(value):
        raise AssertionError("the gate rebuilt a record")

    monkeypatch.setattr(d1_run, "record_from_json", refuse)
    open_gate(
        out,
        order,
        expect=expect,
        rule=MAIN,
        gate_file=path,
        check_sample=check_of(path),
        now=clock(BEFORE),
    )


# --- Reading test records ------------------------------------------------------------------------


@pytest.fixture
def gate(out, root):
    expect = saved(out, root)
    path = gate_file(root / "results" / "gate.json")
    return expect, open_gate(
        out,
        ORDER,
        expect=expect,
        rule=MAIN,
        gate_file=path,
        check_sample=check_of(path),
        now=clock(AFTER),
    )


def test_test_records_are_the_realized_test_ones_in_order(out, gate, opened):
    expect, opened_gate = gate
    records = d1_results.test_records(out, ORDER, expect=expect, gate=opened_gate)
    assert by_id(records) == ["p1", "n1", "p2", "n2"]
    assert records == [r for r in RECORDS if r.id in {"p1", "n1", "p2", "n2"}]
    assert not opened.ids() & {"v1", "v2", "v3"}


def test_the_gate_holds_for_another_spelling_of_its_folder(out, gate):
    expect, opened_gate = gate
    spelled = out.parent / "." / ".." / out.parent.name / out.name
    assert len(d1_results.test_records(spelled, ORDER, expect=expect, gate=opened_gate)) == 4


def test_test_records_check_the_order_gaps_and_splits(out, root):
    path = gate_file(root / "results" / "gate.json")
    records = [*RECORDS[:3], record("p2", POS, split=Split.VALIDATION), *RECORDS[4:]]
    expect = write_run(out, records, ORDER, root=root)
    gate = open_gate(
        out,
        ORDER,
        expect=expect,
        rule=MAIN,
        gate_file=path,
        check_sample=check_of(path),
        now=clock(AFTER),
    )
    with pytest.raises(ValueError, match="split"):
        d1_results.test_records(out, ORDER, expect=expect, gate=gate)
    record_path(out, "n1").unlink()  # now a gap
    with pytest.raises(ValueError):
        d1_results.test_records(out, ORDER, expect=expect, gate=gate)


def test_a_gate_for_another_folder_or_order_is_refused_before_any_file(out, root, gate, opened):
    expect, opened_gate = gate
    other = GatePass(
        out_dir=(root / "results" / "private" / "smoke").resolve(),
        order_sha256=opened_gate.order_sha256,
        rule_fingerprint=opened_gate.rule_fingerprint,
        opened_at=opened_gate.opened_at,
    )
    shorter = GatePass(
        out_dir=opened_gate.out_dir,
        order_sha256=order_sha256(ORDER[:-1]),
        rule_fingerprint=opened_gate.rule_fingerprint,
        opened_at=opened_gate.opened_at,
    )
    opened.names.clear()
    for wrong in (other, shorter):
        with pytest.raises(GateClosed):
            d1_results.test_records(out, ORDER, expect=expect, gate=wrong)
        with pytest.raises(GateClosed):
            cache = root / "results" / "private" / "c.jsonl.gz"
            combine_pan2012(out, cache, ORDER, expect=expect, gate=wrong, root=root)
    assert opened.names == []


def test_combine_pan2012_writes_the_cache_behind_the_gate(out, root, gate):
    expect, opened_gate = gate
    cache = root / "results" / "private" / "d1_pan2012_answers.jsonl.gz"
    n = combine_pan2012(out, cache, ORDER, expect=expect, gate=opened_gate, root=root)
    assert n == len(RECORDS)
    with read_combined(cache, expect=expect) as (_, records):
        assert list(records) == RECORDS


# --- Who reads the run --------------------------------------------------------------------------

SRC = Path(d1_results.__file__).resolve().parent
SCRIPTS = SRC.parents[1] / "scripts"


NOTEBOOKS = SRC.parents[1] / "notebooks"


def calls(path: Path, name: str) -> list[str]:
    """The functions in ``path`` that call ``name``, as a bare name or an attribute
    (``d1_run.read_run``); ``<module>`` for a call outside any function."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []

    def visit(node, where):
        for child in ast.iter_child_nodes(node):
            inner = (
                child.name if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef) else where
            )
            if isinstance(child, ast.Call):
                func = child.func
                called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
                if called == name:
                    found.append(where)
            visit(child, inner)

    visit(tree, "<module>")
    return found


@pytest.mark.parametrize(
    ("name", "allowed"),
    [
        # read_run on the PAN-2012 run only through d1_results; the script's smoke report reads
        # its own throwaway folder (decision-112).
        (
            "read_run",
            {("d1_results.py", "_read_realized"), ("run_d1_pan2012.py", "smoke_report")},
        ),
        ("combine_records", {("d1_results.py", "combine_pan2012")}),
        ("retry_pending", {("d1_results.py", "run_stopped")}),
        ("saved", set()),  # it decodes every record, test ones included; only run() may use it
    ],
)
def test_only_the_gate_module_reads_or_combines_the_pan2012_run(name, allowed):
    files = [*SRC.rglob("*.py"), *SCRIPTS.glob("*.py"), *NOTEBOOKS.rglob("*.py")]
    callers = {(p.name, f) for p in files if p.name != "d1_run.py" for f in calls(p, name)}
    assert callers <= allowed


def share_document(**change):
    """A question-share file for the shipped questions: 10 of 3,210 yes in each group."""
    groups = {"test-positives": {"n_scored": 3210, "share_highest_yes": 0.0031}}
    document = {"questions": {q.id: dict(groups) for q in load_questions().questions}}
    document["questions"].update(change)
    return document


def test_read_question_share_recovers_each_count_from_its_rounded_share(tmp_path):
    path = tmp_path / "share.json"
    path.write_text(json.dumps(share_document()))
    shares = read_question_share(path)
    assert set(shares) == {q.id for q in load_questions().questions}
    assert shares["q01"]["test-positives"] == Rate(10, 3210)


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"q99": {}}, "other questions"),
        ({"q01": {"test-positives": {"n_scored": 3210, "share_highest_yes": 0.00315}}}, "no count"),
        ({"q01": {"test-positives": {"n_scored": 10_000, "share_highest_yes": 0.001}}}, "no count"),
        ({"q01": {"test-positives": {"n_scored": 0, "share_highest_yes": 0.0}}}, "no count"),
    ],
    ids=["extra question", "share no count rounds to", "group too large", "empty group"],
)
def test_read_question_share_refuses_what_it_cannot_read_exactly(tmp_path, change, match):
    path = tmp_path / "share.json"
    path.write_text(json.dumps(share_document(**change)))
    with pytest.raises(ValueError, match=match):
        read_question_share(path)


def test_read_question_share_refuses_a_missing_question(tmp_path):
    document = share_document()
    del document["questions"]["q15"]
    path = tmp_path / "share.json"
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="other questions"):
        read_question_share(path)


def shares_with(n=1000, **questions):
    """Shares for the shipped questions over ``n`` chats per group: half say yes in every group,
    so nothing separates, except the questions given as (grooming, harmless test, validation)."""
    groups = ("test-positives", "test-negatives", "validation-negatives")
    return {
        q.id: {
            group: Rate(k, n)
            for group, k in zip(groups, questions.get(q.id, (n // 2,) * 3), strict=True)
        }
        for q in load_questions().questions
    }


def test_question_findings_sorts_each_question_by_the_criterion_it_meets():
    found = question_findings(
        shares_with(
            q03=(600, 400, 300),  # beyond both harmless groups' intervals: separates
            q02=(550, 400, 480),  # beyond both by 7 points, intervals apart: separates too
            q04=(550, 500, 400),  # beyond validation, within harmless test's interval: neither
            q08=(600, 400, 600),  # beyond test only; as often on validation counts as no more
            q12=(600, 400, 650),  # beyond test only; validation says yes more often
            q10=(850, 900, 950),  # both harmless groups at 80% or more, grooming lower
            q11=(900, 900, 950),  # grooming as often as harmless test still counts as saturated
            q13=(950, 940, 950),  # more often on grooming, within the intervals: not saturated
            q15=(780, 790, 950),  # harmless test just under 80%: not saturated
        )
    )
    assert found.separating == ("q02", "q03")
    assert found.test_only == ("q08", "q12")
    assert found.saturated == ("q10", "q11")
    assert found.validation_higher == ("q02", "q08", "q10", "q11", "q12", "q13", "q15")
    assert found.alert_driving == ("q06", "q09", "q14")
    assert found.alert_not_higher == ("q06", "q09", "q14")  # half yes everywhere: as often


def test_question_findings_counts_a_share_of_exactly_80_percent_as_saturated():
    # Compared as fractions, so 4,000 of 5,000 is exactly the threshold, not a float near it.
    assert question_findings(shares_with(5000, q10=(4000, 4000, 4000))).saturated == ("q10",)


def test_question_findings_names_the_alert_questions_that_say_yes_more_on_grooming():
    found = question_findings(shares_with(q09=(600, 400, 400)))
    assert found.alert_not_higher == ("q06", "q14")


def test_question_findings_keeps_the_question_sets_order_whatever_the_input_order():
    shares = shares_with(q12=(600, 400, 650), q08=(600, 400, 600))
    found = question_findings(dict(reversed(shares.items())))
    assert found.test_only == ("q08", "q12")


def test_question_findings_needs_the_intervals_apart_not_only_the_gap():
    # 10 points apart on 40 chats a group: the Wilson intervals overlap, so nothing separates.
    found = question_findings(shares_with(40, **{q: (20, 16, 16) for q in ("q03", "q12")}))
    assert (found.separating, found.test_only) == ((), ())


def test_question_findings_needs_the_validation_interval_apart_too():
    # Above test's interval, but validation is 40 chats: its interval reaches the grooming one.
    shares = shares_with(q03=(600, 400, 500))
    shares["q03"]["validation-negatives"] = Rate(19, 40)
    low, _ = shares["q03"]["test-positives"].wilson()
    assert shares["q03"]["validation-negatives"].wilson()[1] > low  # the case is what it says
    assert question_findings(shares).separating == ()


def test_the_committed_question_share_gives_the_pages_findings():
    """Pins the findings the page's wording was read against: it fails on any rerun of the
    results, as it should, so the wording is reread."""
    found = question_findings(read_question_share())
    assert found.separating == ("q03", "q05", "q11")
    assert found.test_only == ("q12",)
    assert found.saturated == ("q10", "q13", "q15")
    assert found.alert_not_higher == found.alert_driving
    assert len(found.validation_higher) == 12


def test_the_committed_question_share_reads():
    assert read_question_share()  # the file the page and figure draw
