"""The resumable d1 run (TASK-13 A2; decisions 106, 108-111). All conversations are synthetic.

A fake d1 stands in for the model: its answers are a fixed function of the state, its tokenizer
counts words, and time passes only while it works (one minute per call), so stopping by the clock
is tested without sleeping. Markers in a message make it misbehave; a marker in message 1 affects
every prefix of that conversation. Each conversation starts with its own first message, so the
states sent to the fake tell which conversation was scored.
"""

import fcntl
import gzip
import math
from datetime import UTC, datetime, timedelta

import pytest
from fakes import make_conversation

from grooming_eval import d1_run, private_io
from grooming_eval.d1_run import (
    ATTEMPTS,
    CALLER_KEYS,
    CONSECUTIVE_FAILURES,
    DERIVED_KEYS,
    RUN_KIND,
    RUN_SCHEMA,
    SCORING_KEYS,
    Status,
    StopReason,
    read_run,
    record_path,
    run,
    saved,
    score_conversation,
    scoring_provenance,
)
from grooming_eval.data import Split
from grooming_eval.detectors.d1 import D1Detector, transcript

CAP = 4
LIMIT = 60  # words; a state over it is unreadable
QIDS = ("q01", "q02", "q03")
QUESTIONS = {q: {"type": "noul", "instructions": f"Question {q}?"} for q in QIDS}
CALLER = {
    "question_set_version": 4,
    "d1_revision": "rev-1",
    "device": "cpu",
    "dtype": "float32",
    "render": "transcript",
    "commit": "aaaa",  # recorded only
}
T0 = datetime(2026, 12, 9, 22, 0, tzinfo=UTC)
FAR = T0 + timedelta(days=30)
LONG = "word " * LIMIT  # one message over the limit on its own


class Crash(BaseException):
    """The process dying: not an ``Exception``, so no retry logic can swallow it."""


def p_yes(state: str, qid: str) -> float:
    """The fake d1's answer: distinct values in (0, 1), with odd decimals no log line holds."""
    return ((len(state.split()) * 7 + int(qid[1:]) * 13) % 97) / 100 + 0.001234


class FakeD1:
    def __init__(self, clock=None, *, crash_after=None, flaky=0):
        self.clock = clock
        self.calls = 0
        self.crash_after = crash_after  # raise Crash on this call number
        self.flaky = flaky  # calls on a "flaky" state that raise before it answers
        self.states: list[str] = []

    @staticmethod
    def tokenizer(text, add_special_tokens=True):
        return {"input_ids": text.split()}

    def system_one_batch(self, requests):
        self.calls += 1
        if self.clock is not None:
            self.clock.t += timedelta(minutes=1)
        if self.crash_after is not None and self.calls >= self.crash_after:
            raise Crash
        results = []
        for state, questions in requests:
            self.states.append(state)
            if "boom" in state:
                raise RuntimeError(
                    f"model error on {state!r}"
                )  # chat in the message, as can happen
            if "flaky" in state and self.flaky > 0:
                self.flaky -= 1
                raise RuntimeError(f"transient model error on {state!r}")
            if "short" in state:
                continue  # one result too few
            answers = {q: {"type": "noul", "noul": p_yes(state, q)} for q in questions}
            if "nan" in state:
                answers["q02"]["noul"] = math.nan
            if "big" in state:
                answers["q02"]["noul"] = 1.5
            if "drop" in state:
                del answers["q03"]
            if "extra" in state:
                answers["q99"] = {"type": "noul", "noul": 0.5}
            usage = {"input_tokens": len(state.split()) * len(questions), "output_tokens": 0}
            results.append({"answers": answers, "usage": usage})
        return results


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t


def detector(model=None, *, questions=QUESTIONS, **options):
    settings = {"batch_size": 1, "max_state_tokens": LIMIT} | options
    return D1Detector(
        model or FakeD1(),
        questions=questions,
        combine=lambda answers: 0.0,
        render=transcript,
        name="fake",
        **settings,
    )


def conversation(cid, n, *, first=None, rest=None, split=Split.TEST, label=False, **kw):
    """``n`` messages: ``first`` (default ``start <cid>``, where markers go), then ``rest`` or
    plain filler."""
    texts = [first or f"start {cid}"] + (rest or [f"message {i}" for i in range(2, n + 1)])
    return make_conversation(cid, split, texts[:n], label=label, **kw)


def order_of(*conversations):
    def group(c):
        if c.split is Split.VALIDATION:
            return "validation-negatives"
        return "test-positives" if c.label else "test-negatives"

    return [(group(c), c) for c in conversations]


ORDER = order_of(
    conversation("c0", 2, label=True, suspicious=frozenset({2})),
    conversation("c1", 6),  # longer than the cap
    conversation("c2", 3, split=Split.VALIDATION),
    conversation("c3", 1),
    conversation("c4", 5, label=True),
)


def states_of(c, cap=CAP):
    return [transcript(c.messages[:n]) for n in range(1, min(len(c.messages), cap) + 1)]


def bad(prefix, n):
    """``n`` one-message conversations d1 always fails on."""
    return [conversation(f"{prefix}{i}", 1, first="boom") for i in range(n)]


@pytest.fixture
def out(tmp_path):
    return tmp_path / "results" / "private" / "d1-run"


def run_all(out, root, order=ORDER, model=None, *, det=None, provenance=CALLER, **kw):
    kw = {"stop_at": FAR, "cap": CAP, "log": lambda _: None, "root": root} | kw
    return run(order, det or detector(model), out, provenance=provenance, **kw)


def expect_for(order=ORDER, det=None, cap=CAP):
    return scoring_provenance(det or detector(), order, cap=cap, caller=CALLER)


def records_in(out, order=ORDER, det=None):
    with read_run(out, expect=expect_for(order, det)) as (_, records):
        return {r.id: r for r in records}


def refused(out, root, match=None, **kw):
    """The run refuses with ``ValueError`` before any model call."""
    model = FakeD1()
    with pytest.raises(ValueError, match=match):
        run_all(out, root, model=model, **kw)
    assert model.calls == 0


# --- score_conversation ------------------------------------------------------------------------


def test_a_scored_record_holds_every_question_at_every_prefix_up_to_the_cap():
    c = conversation("c", 6, label=True, suspicious=frozenset({3, 5}))
    record = score_conversation(c, "test-positives", detector(), cap=CAP)
    states = states_of(c)
    assert record.status is Status.SCORED
    assert record.p_yes == tuple(tuple(p_yes(s, q) for q in QIDS) for s in states)
    assert record.state_tokens == tuple(len(s.split()) for s in states)
    assert record.input_tokens == tuple(len(s.split()) * len(QIDS) for s in states)
    assert (record.id, record.group, record.split, record.label) == (
        "c",
        "test-positives",
        Split.TEST,
        True,
    )
    assert record.first_suspicious == 3
    assert record.has_multiple_authors


def test_a_short_conversation_has_one_entry_per_message():
    record = score_conversation(conversation("c", 2), "g", detector(), cap=CAP)
    assert len(record.p_yes) == len(record.state_tokens) == len(record.input_tokens) == 2


def test_batching_does_not_change_the_record():
    c = conversation("c", 6)
    one = score_conversation(c, "g", detector(batch_size=1), cap=CAP)
    assert score_conversation(c, "g", detector(batch_size=3), cap=CAP) == one


@pytest.mark.parametrize(
    "texts",
    [
        [LONG, "a", "b"],  # over the limit from message 1
        ["a", "b", "c", LONG],  # over the limit only at the last prefix under the cap
    ],
)
def test_a_state_over_the_limit_is_unreadable_without_a_model_call(texts):
    model = FakeD1()
    c = conversation("c", len(texts), first=texts[0], rest=texts[1:], label=True)
    record = score_conversation(c, "test-positives", detector(model), cap=CAP)
    assert record.status is Status.UNREADABLE
    assert record.p_yes == record.state_tokens == record.input_tokens == ()
    assert (record.id, record.group, record.label) == ("c", "test-positives", True)
    assert model.calls == 0


def test_a_long_message_past_the_cap_is_never_read():
    c = conversation("c", CAP + 1, rest=["a", "b", "c", LONG])
    assert score_conversation(c, "g", detector(), cap=CAP).status is Status.SCORED


@pytest.mark.parametrize(
    ("marker", "match"),
    [
        ("nan", "finite"),
        ("big", r"\[0, 1\]"),
        ("drop", "q03"),
        ("extra", "q99"),
        ("short", "result"),
    ],
)
def test_an_unusable_result_is_refused(marker, match):
    c, det = conversation("c", 2, first=marker), detector()
    with pytest.raises(ValueError, match=match):
        score_conversation(c, "g", det, cap=CAP)


# --- provenance ----------------------------------------------------------------------------------


def test_scoring_provenance_derives_what_the_detector_and_order_do():
    prov = expect_for()
    assert SCORING_KEYS <= prov.keys()
    assert prov["question_ids"] == list(QIDS)
    settings = (prov["batch_size"], prov["window"], prov["max_state_tokens"], prov["prefix_cap"])
    assert settings == (1, None, LIMIT, CAP)
    assert prov["commit"] == "aaaa"
    assert expect_for() == prov  # deterministic


EDITED = {**QUESTIONS, "q01": {"type": "noul", "instructions": "Edited?"}}
SWAPPED = [ORDER[1], ORDER[0], *ORDER[2:]]  # same ids, another order
RELABELLED = [("relabelled", ORDER[0][1]), *ORDER[1:]]  # same order, another group


@pytest.mark.parametrize(
    ("key", "options", "order", "cap"),
    [
        ("batch_size", {"batch_size": 2}, ORDER, CAP),
        ("window", {"window": 2}, ORDER, CAP),
        ("max_state_tokens", {"max_state_tokens": LIMIT + 1}, ORDER, CAP),
        ("questions_sha256", {"questions": EDITED}, ORDER, CAP),
        ("prefix_cap", {}, ORDER, CAP + 1),
        ("order_sha256", {}, SWAPPED, CAP),
        ("order_sha256", {}, RELABELLED, CAP),
    ],
)
def test_each_setting_that_changes_what_d1_computes_changes_its_key(key, options, order, cap):
    base = expect_for()
    changed = expect_for(order, detector(**options), cap)
    assert {k for k in base if base[k] != changed[k]} == {key}


@pytest.mark.parametrize("key", sorted(CALLER_KEYS))
def test_provenance_refuses_a_missing_caller_key(key):
    caller = {k: v for k, v in CALLER.items() if k != key}
    with pytest.raises(ValueError, match=key):
        scoring_provenance(detector(), ORDER, cap=CAP, caller=caller)


def test_provenance_refuses_a_derived_key_that_disagrees_and_a_check_turned_off():
    with pytest.raises(ValueError, match="batch_size"):
        scoring_provenance(detector(), ORDER, cap=CAP, caller=CALLER | {"batch_size": 16})
    with pytest.raises(ValueError, match="max_state_tokens"):
        scoring_provenance(detector(max_state_tokens=None), ORDER, cap=CAP, caller=CALLER)


def test_the_key_sets_are_disjoint_and_complete():
    assert not DERIVED_KEYS & CALLER_KEYS
    assert DERIVED_KEYS | CALLER_KEYS == SCORING_KEYS


# --- record paths --------------------------------------------------------------------------------


def test_a_record_path_is_the_id_in_the_folder(out):
    assert record_path(out, "a1b2") == out / "a1b2.jsonl.gz"


@pytest.mark.parametrize("cid", ["", "../x", "a/b", ".hidden", "x/../../y"])
def test_an_id_that_is_not_a_plain_file_name_is_refused(out, cid):
    with pytest.raises(ValueError):
        record_path(out, cid)


# --- a whole run ---------------------------------------------------------------------------------


def test_a_run_saves_one_record_per_conversation_and_reaches_the_end(out, tmp_path):
    summary = run_all(out, tmp_path)
    assert summary.stop is StopReason.END_OF_ORDER
    counts = (summary.already_done, summary.scored, summary.unreadable, summary.failed)
    assert counts == (0, 5, 0, 0)
    assert summary.remaining == 0
    assert sorted(records_in(out)) == ["c0", "c1", "c2", "c3", "c4"]


def test_a_record_reads_back_exactly_as_it_was_scored(out, tmp_path):
    run_all(out, tmp_path)
    group, c = ORDER[0]
    assert records_in(out)["c0"] == score_conversation(c, group, detector(), cap=CAP)


def test_an_empty_order_ends_at_once(out, tmp_path):
    summary = run_all(out, tmp_path, order=[])
    assert (summary.stop, summary.scored, summary.remaining) == (StopReason.END_OF_ORDER, 0, 0)


def test_a_crashed_run_resumes_to_the_same_result_as_an_uninterrupted_one(tmp_path):
    private = tmp_path / "results" / "private"
    run_all(private / "whole", tmp_path)
    # c0 takes calls 1-2, c1 takes 3-6: the crash on call 5 is inside c1.
    with pytest.raises(Crash):
        run_all(private / "broken", tmp_path, model=FakeD1(crash_after=5))
    assert saved(private / "broken", ORDER, expect=expect_for()) == {"c0": Status.SCORED}
    resumed = FakeD1()
    summary = run_all(private / "broken", tmp_path, model=resumed)
    assert summary.already_done == 1
    assert not set(states_of(ORDER[0][1])) & set(resumed.states)  # finished work is not redone
    assert resumed.states[:CAP] == states_of(ORDER[1][1])  # the one in progress is redone whole
    assert records_in(private / "broken") == records_in(private / "whole")


def test_a_crash_while_writing_a_record_leaves_no_record(out, tmp_path, monkeypatch):
    line = private_io._json_line

    def crash_on_a_record(value):
        if isinstance(value, dict) and "p_yes" in value:
            raise Crash
        return line(value)

    monkeypatch.setattr(private_io, "_json_line", crash_on_a_record)
    with pytest.raises(Crash):
        run_all(out, tmp_path)
    monkeypatch.undo()
    assert saved(out, ORDER, expect=expect_for()) == {}
    assert run_all(out, tmp_path).scored == 5


def test_a_partial_file_left_by_a_crash_is_ignored(out, tmp_path):
    out.mkdir(parents=True)
    (out / ".c0.jsonl.gz.abc.partial").write_bytes(b"truncated")
    assert run_all(out, tmp_path).scored == 5


def test_a_finished_run_resumes_to_nothing(out, tmp_path):
    run_all(out, tmp_path)
    model = FakeD1()
    summary = run_all(out, tmp_path, model=model)
    assert (summary.stop, summary.already_done, summary.scored) == (StopReason.END_OF_ORDER, 5, 0)
    assert model.calls == 0


def test_records_hold_no_message_text(out, tmp_path):
    order = order_of(conversation("c0", 3, first="zebracorn"))
    run_all(out, tmp_path, order=order)
    raw = gzip.decompress(record_path(out, "c0").read_bytes())
    assert b"zebracorn" not in raw and b"message" not in raw


def test_an_unreadable_conversation_counts_as_done(out, tmp_path):
    order = order_of(
        conversation("c0", 2), conversation("c1", 2, first=LONG), conversation("c2", 2)
    )
    summary = run_all(out, tmp_path, order=order)
    assert (summary.scored, summary.unreadable) == (2, 1)
    assert records_in(out, order)["c1"].status is Status.UNREADABLE
    assert run_all(out, tmp_path, order=order).already_done == 3


# --- stopping by the clock -----------------------------------------------------------------------


def test_the_clock_stops_the_run_between_conversations(out, tmp_path):
    clock = Clock()
    # c0 ends at T0+2, c1 at T0+6: a stop at T0+3 lets c1 start and finish, and c2 never starts.
    stop = T0 + timedelta(minutes=3)
    summary = run_all(out, tmp_path, model=FakeD1(clock), now=clock, stop_at=stop)
    assert summary.stop is StopReason.CLOCK
    assert (summary.scored, summary.remaining) == (2, 3)
    assert sorted(records_in(out)) == ["c0", "c1"]


def test_a_clock_stopped_run_resumes_to_the_same_result(tmp_path):
    private = tmp_path / "results" / "private"
    run_all(private / "whole", tmp_path)
    clock = Clock()
    stop = T0 + timedelta(minutes=3)
    run_all(private / "stopped", tmp_path, model=FakeD1(clock), now=clock, stop_at=stop)
    run_all(private / "stopped", tmp_path)
    assert records_in(private / "stopped") == records_in(private / "whole")


def test_a_stop_time_already_past_scores_nothing(out, tmp_path):
    model = FakeD1()
    summary = run_all(out, tmp_path, model=model, now=Clock(), stop_at=T0)
    assert (summary.stop, summary.scored, model.calls) == (StopReason.CLOCK, 0, 0)


def test_naive_times_are_refused(out, tmp_path):
    refused(out, tmp_path, stop_at=datetime(2026, 12, 14, 12))
    refused(out, tmp_path, now=lambda: datetime(2026, 12, 9))


# --- refusals before any model call --------------------------------------------------------------


def test_a_resume_under_other_scoring_settings_is_refused(out, tmp_path):
    run_all(out, tmp_path)
    refused(out, tmp_path, match="dtype", provenance=CALLER | {"dtype": "float16"})
    refused(out, tmp_path, match="batch_size", det=detector(batch_size=2))


def test_a_resume_with_only_recorded_keys_changed_goes_ahead(out, tmp_path):
    clock = Clock()
    run_all(out, tmp_path, model=FakeD1(clock), now=clock, stop_at=T0 + timedelta(minutes=1))
    fixed = CALLER | {"commit": "bbbb", "torch": "2.9.1"}  # a fix to the runner, say
    summary = run_all(out, tmp_path, provenance=fixed)
    assert (summary.already_done, summary.scored) == (1, 4)
    assert len(records_in(out)) == 5


def test_a_gap_in_the_saved_records_is_refused(out, tmp_path):
    run_all(out, tmp_path)
    record_path(out, "c1").unlink()
    refused(out, tmp_path)


def test_a_changed_order_is_refused(out, tmp_path):
    run_all(out, tmp_path)
    refused(out, tmp_path, match="order_sha256", order=SWAPPED)


def rewrite(out, root, cid, new_name=None, **changes):
    """Copy ``cid``'s record to ``new_name`` (default: in place) with ``changes`` to its fields."""
    with private_io.read_records(record_path(out, cid), kind=RUN_KIND, schema=RUN_SCHEMA) as (
        prov,
        rows,
    ):
        rows = [row | changes for row in rows]
    target = out / f"{new_name or cid}.jsonl.gz"
    private_io.write_records(
        rows, target, kind=RUN_KIND, schema=RUN_SCHEMA, provenance=prov, root=root
    )


@pytest.mark.parametrize(
    ("changes", "match"),
    [
        ({"new_name": "c9"}, "c9"),  # the file name and the id disagree
        ({"new_name": "zz", "id": "zz"}, "zz"),  # an id not in the order
        ({"group": "test-negatives"}, "group"),  # another group than the order gives it
    ],
)
def test_saved_refuses_a_record_that_does_not_belong(out, tmp_path, changes, match):
    run_all(out, tmp_path)
    rewrite(out, tmp_path, "c0", **changes)
    with pytest.raises(ValueError, match=match):
        saved(out, ORDER, expect=expect_for())


def test_ids_that_collide_are_refused(out, tmp_path):
    refused(out, tmp_path, order=order_of(conversation("ab", 2), conversation("AB", 2)))
    refused(out, tmp_path, order=order_of(conversation("ab", 2), conversation("ab", 3)))


def test_a_folder_outside_the_private_directories_is_refused(tmp_path):
    public = tmp_path / "results" / "d1-run"
    refused(public, tmp_path)
    assert not public.exists()


def test_a_second_process_on_the_same_folder_is_refused(out, tmp_path):
    out.mkdir(parents=True)
    model = FakeD1()
    with open(out / d1_run.LOCK_FILE, "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="lock|another process"):
            run_all(out, tmp_path, model=model)
    assert model.calls == 0
    assert not list(out.glob("*.jsonl.gz"))


# --- failures (decision-111) ---------------------------------------------------------------------


def test_a_conversation_that_always_fails_is_recorded_as_failed_and_the_run_goes_on(out, tmp_path):
    order = order_of(
        conversation("c0", 2),
        conversation("c1", 2, first="boom", label=True),
        conversation("c2", 2),
    )
    model = FakeD1()
    summary = run_all(out, tmp_path, order=order, model=model)
    assert (summary.stop, summary.scored, summary.failed) == (StopReason.END_OF_ORDER, 2, 1)
    assert sum("boom" in s for s in model.states) == ATTEMPTS + 1  # three tries, one retry
    record = records_in(out, order)["c1"]
    assert (record.status, record.p_yes, record.state_tokens) == (Status.FAILED, (), ())
    assert (record.group, record.label) == ("test-positives", True)


@pytest.mark.parametrize("marker", ["nan", "big", "drop", "extra", "short"])
def test_an_unusable_result_ends_as_failed_with_nothing_scored_saved(out, tmp_path, marker):
    order = order_of(conversation("c0", 2, first=marker))
    summary = run_all(out, tmp_path, order=order)
    assert (summary.scored, summary.failed) == (0, 1)
    assert records_in(out, order)["c0"].status is Status.FAILED


def test_a_transient_failure_is_retried_within_its_attempts(out, tmp_path):
    order = order_of(conversation("c0", 2, first="flaky"), conversation("c1", 2))
    model = FakeD1(flaky=ATTEMPTS - 1)
    summary = run_all(out, tmp_path, order=order, model=model)
    assert (summary.scored, summary.failed) == (2, 0)
    # Scored on its last attempt in order, not by the end-of-order retry: before c1 started.
    last_c0 = max(i for i, s in enumerate(model.states) if "flaky" in s)
    assert last_c0 < model.states.index(states_of(order[1][1])[0])


def test_a_failed_conversation_is_retried_once_when_the_order_is_done(out, tmp_path):
    order = order_of(conversation("c0", 2, first="flaky"), conversation("c1", 2))
    model = FakeD1(flaky=ATTEMPTS)  # fails every attempt in order, then answers
    summary = run_all(out, tmp_path, order=order, model=model)
    assert (summary.stop, summary.scored, summary.failed) == (StopReason.END_OF_ORDER, 2, 0)
    assert records_in(out, order)["c0"].status is Status.SCORED
    last_c0 = max(i for i, s in enumerate(model.states) if "flaky" in s)
    assert model.states.index(states_of(order[1][1])[0]) < last_c0  # c1 came before the retry


def test_no_retry_after_the_clock_stops(out, tmp_path):
    clock = Clock()
    order = order_of(conversation("c0", 1, first="flaky"))
    model = FakeD1(clock, flaky=ATTEMPTS)  # a retry would succeed, if it ran
    # Three failed one-call attempts take 3 minutes; the stop falls before the retry.
    stop = T0 + timedelta(minutes=2)
    summary = run_all(out, tmp_path, order=order, model=model, now=clock, stop_at=stop)
    assert (summary.stop, summary.failed, model.calls) == (StopReason.CLOCK, 1, ATTEMPTS)
    assert records_in(out, order)["c0"].status is Status.FAILED


def test_consecutive_failures_stop_the_run_without_a_retry(out, tmp_path):
    order = order_of(*bad("b", CONSECUTIVE_FAILURES), conversation("ok", 2))
    model = FakeD1()
    summary = run_all(out, tmp_path, order=order, model=model)
    assert summary.stop is StopReason.CONSECUTIVE_FAILURES
    assert (summary.failed, summary.remaining) == (CONSECUTIVE_FAILURES, 1)
    assert model.calls == CONSECUTIVE_FAILURES * ATTEMPTS  # no retry pass, "ok" never tried


def test_a_scored_conversation_resets_the_streak(out, tmp_path):
    n = CONSECUTIVE_FAILURES - 1
    order = order_of(*bad("a", n), conversation("ok1", 1), *bad("b", n), conversation("ok2", 1))
    summary = run_all(out, tmp_path, order=order)
    assert (summary.stop, summary.failed) == (StopReason.END_OF_ORDER, 2 * n)


def test_an_unreadable_conversation_does_not_add_to_the_streak(out, tmp_path):
    long = conversation("long", 1, first=LONG)
    order = order_of(*bad("a", CONSECUTIVE_FAILURES - 1), long, conversation("ok", 1))
    assert run_all(out, tmp_path, order=order).stop is StopReason.END_OF_ORDER


def test_an_unreadable_conversation_does_not_reset_the_streak(out, tmp_path):
    long = conversation("long", 1, first=LONG)
    order = order_of(*bad("a", CONSECUTIVE_FAILURES - 1), long, *bad("b", 1), conversation("ok", 1))
    summary = run_all(out, tmp_path, order=order)
    assert (summary.stop, summary.remaining) == (StopReason.CONSECUTIVE_FAILURES, 1)


def test_a_failed_record_counts_as_done_on_resume(out, tmp_path):
    order = order_of(conversation("c0", 2, first="boom"), conversation("c1", 2))
    run_all(out, tmp_path, order=order)
    model = FakeD1()
    assert run_all(out, tmp_path, order=order, model=model).already_done == 2
    assert model.calls == 0


# --- retries at the start of a session (decision-126) --------------------------------------------


def fail_then_stop(out, root, order, n_failed=1):
    """A first session in which the first ``n_failed`` conversations of ``order`` fail all their
    attempts (one call each, a minute each) and the clock then stops it."""
    clock = Clock()
    stop = T0 + timedelta(minutes=n_failed * ATTEMPTS)
    model = FakeD1(clock, flaky=n_failed * ATTEMPTS)
    summary = run_all(out, root, order=order, model=model, now=clock, stop_at=stop)
    assert (summary.stop, summary.failed) == (StopReason.CLOCK, n_failed)


def test_a_failed_conversation_is_retried_first_in_the_next_session(out, tmp_path):
    order = order_of(conversation("c0", 1, first="flaky"), conversation("c1", 2))
    fail_then_stop(out, tmp_path, order)
    model = FakeD1()  # fresh memory: the flaky conversation now answers
    summary = run_all(out, tmp_path, order=order, model=model)
    assert (summary.stop, summary.already_done, summary.scored, summary.failed) == (
        StopReason.END_OF_ORDER,
        1,
        2,
        0,
    )
    assert "flaky" in model.states[0]  # before c1, the next conversation in the order
    record = records_in(out, order)["c0"]
    assert (record.status, record.attempts) == (Status.SCORED, ATTEMPTS + 1)


def test_a_conversation_is_retried_once_whatever_the_number_of_sessions(out, tmp_path):
    order = order_of(conversation("c0", 1, first="boom"), conversation("c1", 1))
    clock = Clock()
    stop = T0 + timedelta(minutes=ATTEMPTS)
    run_all(out, tmp_path, order=order, model=FakeD1(clock), now=clock, stop_at=stop)
    second = FakeD1()
    summary = run_all(out, tmp_path, order=order, model=second)
    assert "boom" in second.states[0]  # retried at the start, failed again
    assert sum("boom" in s for s in second.states) == 1  # and not again at the end
    assert (summary.scored, summary.failed) == (1, 1)
    third = FakeD1()
    run_all(out, tmp_path, order=order, model=third)
    assert third.calls == 0
    records = records_in(out, order)
    assert records["c0"].attempts == ATTEMPTS + 1
    assert records["c1"].status is Status.SCORED


def test_the_clock_is_checked_between_retries_at_the_start(out, tmp_path):
    order = order_of(
        conversation("c0", 1, first="flaky 0"),
        conversation("c1", 1, first="flaky 1"),
        conversation("c2", 1),
        conversation("c3", 1),
    )
    fail_then_stop(out, tmp_path, order, n_failed=2)
    clock = Clock(T0 + timedelta(minutes=10))
    model = FakeD1(clock)
    stop = clock.t + timedelta(minutes=1)  # room for one retry call
    summary = run_all(out, tmp_path, order=order, model=model, now=clock, stop_at=stop)
    assert (summary.stop, model.calls, summary.remaining) == (StopReason.CLOCK, 1, 2)
    records = records_in(out, order)
    assert (records["c0"].status, records["c0"].attempts) == (Status.SCORED, ATTEMPTS + 1)
    assert (records["c1"].status, records["c1"].attempts) == (Status.FAILED, ATTEMPTS)  # owed


def test_retries_at_the_start_do_not_count_in_the_streak(out, tmp_path):
    n = CONSECUTIVE_FAILURES - 1
    order = order_of(conversation("c0", 1, first="boom zero"), *bad("b", n), conversation("ok", 1))
    clock = Clock()
    stop = T0 + timedelta(minutes=ATTEMPTS)  # c0 fails, then the clock stops the session
    run_all(out, tmp_path, order=order, model=FakeD1(clock), now=clock, stop_at=stop)
    model = FakeD1()
    # c0's retry fails, then n more in a row: n + 1 failures if the retry counted in the streak.
    summary = run_all(out, tmp_path, order=order, model=model)
    assert "zero" in model.states[0]
    assert (summary.stop, summary.scored, summary.failed) == (StopReason.END_OF_ORDER, 1, n + 1)


def test_cleanup_runs_after_every_attempt_failed_or_not(out, tmp_path):
    order = order_of(conversation("c0", 2), conversation("c1", 2, first="boom"))
    model = FakeD1()
    seen = []  # the model's call count each time cleanup runs
    run_all(out, tmp_path, order=order, model=model, cleanup=lambda: seen.append(model.calls))
    # c0: two prefixes, then cleanup; c1: one call per failed attempt, then its retry.
    assert seen == [2, 3, 4, 5, 6]


def test_an_error_in_cleanup_stops_the_run_instead_of_failing_a_conversation(out, tmp_path):
    def cleanup():
        raise RuntimeError("cleanup broke")

    with pytest.raises(RuntimeError, match="cleanup broke"):
        run_all(out, tmp_path, cleanup=cleanup)
    assert saved(out, ORDER, expect=expect_for()) == {}
    assert run_all(out, tmp_path).scored == 5  # the lock was released


# --- logs and reading ----------------------------------------------------------------------------


def test_logs_hold_no_id_no_text_and_no_score(out, tmp_path):
    clock = Clock()
    order = order_of(
        conversation("c0", 3),
        conversation("c1", 2, first="boom zebracorn"),
        conversation("c2", 2, first=LONG),
        conversation("c3", 2, first="flaky"),
        conversation("c4", 4),
    )
    lines: list[str] = []
    model = FakeD1(clock, flaky=ATTEMPTS)
    run_all(out, tmp_path, order=order, model=model, now=clock, log=lines.append)
    text = "\n".join(lines)
    assert lines
    assert not any(c.id in text for _, c in order)
    assert not any(word in text for word in ("zebracorn", "start", "message", "boom", "word"))
    scores = {f"{p:.3f}" for r in records_in(out, order).values() for row in r.p_yes for p in row}
    assert not any(s in text for s in scores)


def test_read_run_gives_the_scoring_provenance_and_refuses_another(out, tmp_path):
    run_all(out, tmp_path)
    expect = expect_for()
    with read_run(out, expect=expect) as (provenance, records):
        assert {k: provenance[k] for k in SCORING_KEYS} == {k: expect[k] for k in SCORING_KEYS}
        assert len(list(records)) == 5
    with (
        pytest.raises(ValueError, match="dtype"),
        read_run(out, expect=expect | {"dtype": "float16"}) as (_, records),
    ):
        list(records)
