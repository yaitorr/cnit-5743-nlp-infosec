"""The PAN-2012 d1 script's own logic (TASK-13; decisions 106, 112). Synthetic, no model, no data.

The runner it calls is tested in ``test_d1_run.py``; here: the order it builds, the smoke sample,
the clean-tree rule, the settings it fixes and the provenance it records.
"""

import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fakes import make_conversation

from grooming_eval import questions
from grooming_eval.d1_run import CALLER_KEYS, StopReason, run, scoring_provenance
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import PREFIX_CAP, Group
from grooming_eval.detectors.d1 import DEFAULT_MAX_STATE_TOKENS
from scripts import load_script

script = load_script("run_d1_pan2012")

VN, TN, TP = (
    g.value for g in (Group.VALIDATION_NEGATIVES, Group.TEST_NEGATIVES, Group.TEST_POSITIVES)
)


def conversation(cid, split=Split.VALIDATION, label=False, n=2):
    return make_conversation(cid, split, [f"message {i}" for i in range(1, n + 1)], label=label)


class FakeD1:
    """Words for tokens; P(yes) a fixed function of the state's length."""

    @staticmethod
    def tokenizer(text, add_special_tokens=True):
        return {"input_ids": text.split()}

    def system_one_batch(self, requests):
        return [
            {
                "answers": {
                    q: {"type": "noul", "noul": (len(state.split()) % 10) / 10} for q in specs
                },
                "usage": {"input_tokens": len(state.split()) * len(specs), "output_tokens": 0},
            }
            for state, specs in requests
        ]


PINS = {"environment": "B", "torch": "9.9", "transformers": "9.9"}


@pytest.fixture(autouse=True)
def fixed_pins(monkeypatch):
    """CI has no torch; the pins themselves are tested in test_pins.py."""
    monkeypatch.setattr(script, "environment_pins", lambda packages: dict(PINS))


def test_the_stop_is_noon_eastern_on_december_14():
    assert script.STOP_AT.astimezone(UTC) == datetime(2026, 12, 14, 17, tzinfo=UTC)


def test_attach_pairs_each_id_with_its_conversation_in_order():
    a, b = conversation("a"), conversation("b", Split.TEST, label=True)
    order = [(Group.TEST_POSITIVES, "b"), (Group.VALIDATION_NEGATIVES, "a")]
    assert script.attach(order, [a, b]) == [(TP, b), (VN, a)]


def test_the_smoke_sample_is_the_first_validation_negatives_in_order():
    items = [(TP, conversation("p", Split.TEST, True))]
    items += [(VN if i % 2 else TN, conversation(f"c{i}")) for i in range(10)]
    sample = script.smoke_order(items, n=3)
    assert [c.id for _, c in sample] == ["c1", "c3", "c5"]
    assert {group for group, _ in sample} == {VN}


def test_the_smoke_sample_refuses_too_few_validation_negatives():
    with pytest.raises(ValueError, match="only 1"):
        script.smoke_order([(VN, conversation("a")), (TN, conversation("b"))], n=2)


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "test@example.invalid")
    git("config", "user.name", "test")
    (tmp_path / "a.py").write_text("x = 1\n")
    git("add", "a.py")
    git("commit", "-qm", "first")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True, check=True
    ).stdout.strip()
    return tmp_path, head


def test_a_clean_checkout_gives_its_commit(repo):
    root, head = repo
    assert script.commit_of(root, require_clean=True) == head


@pytest.mark.parametrize("change", ["modified", "untracked"])
def test_the_run_refuses_a_dirty_checkout_and_the_smoke_run_marks_it(repo, change):
    root, head = repo
    target = root / ("a.py" if change == "modified" else "b.py")
    target.write_text("x = 2\n")
    with pytest.raises(SystemExit, match="commit them first"):
        script.commit_of(root, require_clean=True)
    assert script.commit_of(root, require_clean=False) == f"{head}-dirty"


def test_the_detector_has_the_settings_the_decisions_fix():
    question_set = questions.load()
    detector = script.make_detector(SimpleNamespace(), question_set)
    assert (detector.batch_size, detector.window) == (1, None)
    assert detector.max_state_tokens == DEFAULT_MAX_STATE_TOKENS
    assert detector.questions == question_set.d1_specs()
    assert len(detector.questions) == len(question_set.questions) > 0
    assert question_set.version == 4  # decision-107


def test_no_alert_rule_is_applied_during_the_run():
    with pytest.raises(RuntimeError, match="no alert rule"):
        script.alert_rule_not_frozen({})


def test_the_provenance_is_complete_and_accepted_by_the_runner():
    order = [(VN, conversation("a"))]
    caller = script.caller_provenance(question_set_version=4, commit="abc", purpose="smoke")
    assert CALLER_KEYS <= caller.keys()
    assert (caller["device"], caller["dtype"], caller["render"]) == ("mps", "float16", "transcript")
    detector = script.make_detector(FakeD1(), questions.load())
    full = scoring_provenance(detector, order, cap=PREFIX_CAP, caller=caller)
    assert full["commit"] == "abc"
    assert {k: full[k] for k in PINS} == PINS


def test_the_smoke_report_holds_counts_and_aggregates_only(tmp_path):
    order = [(VN, conversation(f"secret-id-{i}", n=3)) for i in range(4)]
    detector = script.make_detector(FakeD1(), questions.load())
    caller = script.caller_provenance(question_set_version=4, commit="abc", purpose="smoke")
    out = tmp_path / "results" / "private" / "smoke"
    stop = datetime.now(UTC) + timedelta(hours=1)
    run(order, detector, out, provenance=caller, stop_at=stop, log=lambda _: None, root=tmp_path)
    expect = scoring_provenance(detector, order, cap=PREFIX_CAP, caller=caller)
    report = script.smoke_report(out, expect, 12.0, list(detector.questions))
    assert "records: 4" in report and "prefixes scored: 12" in report
    assert all(f"{qid}: P(yes)" in report for qid in detector.questions)
    assert "secret-id" not in report and "message" not in report


# --- sessions (decision-126) --------------------------------------------------------------------


def test_a_session_ends_after_its_window_or_at_the_run_s_stop():
    early = datetime(2026, 12, 10, 12, tzinfo=UTC)
    assert script.session_stop(early, hours=2) == early + timedelta(hours=2)
    late = script.STOP_AT - timedelta(minutes=30)
    assert script.session_stop(late, hours=2) == script.STOP_AT


@pytest.mark.parametrize(
    ("stop", "minutes_before_stop_at", "code"),
    [
        ("CLOCK", 60, script.SESSION_ENDED),  # the window ended: start a fresh process
        ("CLOCK", 0, 0),  # decision-106's stop: the run is over
        ("END_OF_ORDER", 60, 0),
        ("CONSECUTIVE_FAILURES", 60, script.FAILURE_STREAK),  # one fresh process, then stop
    ],
)
def test_the_exit_code_tells_the_supervisor_whether_to_start_again(
    stop, minutes_before_stop_at, code
):
    now = script.STOP_AT - timedelta(minutes=minutes_before_stop_at)
    assert script.exit_code(getattr(StopReason, stop), now) == code


# --- the supervisor (decision-126) ---------------------------------------------------------------

SUPERVISOR = Path(__file__).resolve().parents[1] / "scripts" / "supervise_d1_pan2012.sh"


@pytest.mark.parametrize(
    ("codes", "calls", "result"),
    [
        ([75, 75, 0], 3, 0),  # two sessions end on their window, the third ends the run
        ([1] * 6, 6, 1),  # five restarts after a crash, then it gives up
        ([1, 75, 1, 1, 1, 1, 1, 0], 8, 0),  # a session ending normally resets the crash count
        ([76, 75, 0], 3, 0),  # a fresh process cured the failures
        ([76, 76], 2, 2),  # it did not: stop for a person to look at
        ([76, 75, 76, 0], 4, 0),  # a normal session in between resets that count too
    ],
)
def test_the_supervisor_restarts_on_a_session_end_and_on_a_few_crashes(
    tmp_path, codes, calls, result
):
    """Fake ``uv`` and ``sleep`` on PATH: ``uv`` exits with the next code and counts its calls."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (tmp_path / "codes").write_text("\n".join(map(str, codes)) + "\n")
    (bin_dir / "uv").write_text(
        "#!/bin/sh\n"
        f'n=$(cat "{tmp_path}/calls" 2>/dev/null || echo 0); n=$((n + 1))\n'
        f'echo "$n" > "{tmp_path}/calls"\n'
        f'exit "$(sed -n "${{n}}p" "{tmp_path}/codes")"\n'
    )
    (bin_dir / "sleep").write_text("#!/bin/sh\nexit 0\n")
    for tool in bin_dir.iterdir():
        tool.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
    done = subprocess.run(["sh", str(SUPERVISOR)], env=env, capture_output=True, timeout=30)
    assert done.returncode == result
    assert int((tmp_path / "calls").read_text()) == calls
