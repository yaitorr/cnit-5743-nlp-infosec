"""The record types, the VTPAN-style flags, the split guard and the hygiene rules."""

import dataclasses
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import redaction
from fakes import make_conversation

from grooming_eval.data import Conversation, Message, Split, only

SECRET_TEXT = "zq-secret-text"
SECRET_AUTHOR = "zq-secret-author"


def msg(index: int, line: int | None = None, author: str = "a", text: str = "t") -> Message:
    return Message(index=index, line=line or index, author=author, text=text)


def conv(messages: tuple[Message, ...], **kwargs) -> Conversation:
    return Conversation(id="c1", split=Split.TRAIN, messages=messages, label=False, **kwargs)


class TestInvariants:
    def test_blank_text_is_rejected(self):
        with pytest.raises(ValueError, match="no text"):
            msg(1, text=" \t\n ")

    def test_indices_must_run_one_to_n(self):
        with pytest.raises(ValueError, match="c1.*indices"):
            conv((msg(1), msg(3, line=3)))

    def test_lines_must_increase_but_may_have_gaps(self):
        conv((msg(1, line=1), msg(2, line=5)))  # gap = a dropped empty message: fine

    @pytest.mark.parametrize("second", [4, 3], ids=["repeated", "decreasing"])
    def test_lines_must_strictly_increase(self, second):
        with pytest.raises(ValueError, match="lines"):
            conv((msg(1, line=4), msg(2, line=second)))

    @pytest.mark.parametrize("bad", [0, 3, -1])
    def test_suspicious_must_point_at_a_message(self, bad):
        with pytest.raises(ValueError, match="suspicious"):
            conv((msg(1), msg(2)), suspicious=frozenset({bad}))

    @pytest.mark.parametrize("ok", [{1}, {2}, {1, 2}, set()])
    def test_suspicious_accepts_every_valid_index_including_both_ends(self, ok):
        assert conv((msg(1), msg(2)), suspicious=frozenset(ok)).suspicious == frozenset(ok)

    def test_suspicious_on_an_empty_conversation_is_invalid(self):
        with pytest.raises(ValueError, match="suspicious"):
            conv((), suspicious=frozenset({1}))

    def test_empty_conversation_is_allowed(self):
        assert conv(()).messages == ()

    def test_records_are_keyword_only(self):
        with pytest.raises(TypeError):
            Message(1, 1, "a", "t")  # type: ignore[misc]
        with pytest.raises(TypeError):
            Conversation("c", Split.TRAIN, (), False)  # type: ignore[misc]

    def test_records_are_frozen(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            msg(1).text = "changed"  # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            conv(()).label = True  # type: ignore[misc]


class TestFlags:
    @pytest.mark.parametrize(("n", "expected"), [(0, False), (5, False), (6, True), (7, True)])
    def test_min_messages_boundary(self, n, expected):
        c = make_conversation("c", Split.TRAIN, ["x"] * n)
        assert c.has_min_messages is expected

    @pytest.mark.parametrize(
        ("authors", "expected"), [(("a",), False), (("a", "b"), True), (("a", "a", "b"), True)]
    )
    def test_multiple_authors_boundary(self, authors, expected):
        c = make_conversation("c", Split.TRAIN, ["x"] * 6, authors=authors)
        assert c.has_multiple_authors is expected


class TestOnlyGuard:
    def test_passes_matching_conversations_through_in_order(self):
        convs = [make_conversation(f"c{i}", Split.TRAIN, ["x"]) for i in range(3)]
        assert [c.id for c in only(Split.TRAIN, convs)] == ["c0", "c1", "c2"]

    def test_validation_is_a_split_the_guard_can_enforce(self):
        carved = [make_conversation("v", Split.VALIDATION, ["x"])]
        assert [c.id for c in only(Split.VALIDATION, carved)] == ["v"]
        with pytest.raises(ValueError):
            list(only(Split.TRAIN, carved))

    @pytest.mark.parametrize("stray", [Split.TEST, Split.VALIDATION])
    def test_raises_when_another_split_appears(self, stray):
        convs = [make_conversation("a", Split.TRAIN, ["x"]), make_conversation("b", stray, ["x"])]
        with pytest.raises(ValueError, match=f"got {stray.value}"):
            list(only(Split.TRAIN, convs))

    def test_checks_lazily_so_nothing_is_buffered(self):
        seen = []

        def stream():
            for split in (Split.TRAIN, Split.TEST):
                seen.append(split)
                yield make_conversation("x", split, ["x"])

        guarded = only(Split.TRAIN, stream())
        assert next(guarded).split is Split.TRAIN
        assert seen == [Split.TRAIN]  # the stray test conversation has not even been produced


class TestHygiene:
    def test_repr_hides_text_and_author(self):
        m = Message(index=1, line=1, author=SECRET_AUTHOR, text=SECRET_TEXT)
        c = conv((m,))
        for obj in (m, c):
            assert SECRET_TEXT not in repr(obj)
            assert SECRET_AUTHOR not in repr(obj)

    @pytest.mark.parametrize("op", ["==", "!="])
    def test_comparison_explanation_is_redacted(self, op, monkeypatch):
        monkeypatch.delenv("GROOMING_SHOW_CHAT", raising=False)
        a = Message(index=1, line=1, author=SECRET_AUTHOR, text=SECRET_TEXT)
        b = Message(index=1, line=1, author=SECRET_AUTHOR, text="other")
        explanation = redaction.explain(op, a, b)
        if op == "==":
            assert explanation is not None
            assert SECRET_TEXT not in "".join(explanation)
        else:
            assert explanation is None  # pytest's default for != never drills into fields

    def test_records_holding_chat_are_redacted_too(self, monkeypatch):
        """Index texts and the carve-out hold text, so their comparisons are redacted as well."""
        from grooming_eval.data.validation import carve_out
        from grooming_eval.sentinel_run import IndexTexts

        monkeypatch.delenv("GROOMING_SHOW_CHAT", raising=False)
        texts = IndexTexts(positive=(SECRET_TEXT,), negative=())
        split = carve_out(
            [conv((Message(index=1, line=1, author="a", text=SECRET_TEXT),))], share=0.5
        )
        for a, b in ((texts, IndexTexts(positive=(), negative=())), (split, split)):
            explanation = redaction.explain("==", a, b)
            assert explanation is not None
            assert SECRET_TEXT not in "".join(explanation)

    def test_explicit_opt_out_restores_default_diff(self, monkeypatch):
        monkeypatch.setenv("GROOMING_SHOW_CHAT", "1")
        a = Message(index=1, line=1, author="a", text="x")
        assert redaction.explain("==", a, a) is None

    @pytest.mark.parametrize("opt_out", ["0", "true", ""])
    def test_only_the_exact_opt_in_value_disables_redaction(self, opt_out, monkeypatch):
        monkeypatch.setenv("GROOMING_SHOW_CHAT", opt_out)
        a = Message(index=1, line=1, author="a", text="x")
        assert redaction.explain("==", a, a) is not None

    def test_pytest_really_applies_the_hook_to_both_record_types(self, tmp_path):
        """End to end: a failing assertion's real pytest output must not contain the text.

        The secret is built at run time, so it appears in the output only if pytest prints a
        field value (pytest echoes source lines, which show variable names, not values).
        """
        for module in ("conftest.py", "redaction.py"):
            (tmp_path / module).write_text((Path(redaction.__file__).parent / module).read_text())
        (tmp_path / "test_fail.py").write_text(
            textwrap.dedent(
                """
                from grooming_eval.data import Conversation, Message, Split

                SECRET = "zq" + "-secret-" + "value"

                def msg(text):
                    return Message(index=1, line=1, author="a", text=text)

                def test_message():
                    assert msg(SECRET) == msg("other")

                def test_conversation():
                    def conv(text):
                        return Conversation(
                            id="c", split=Split.TRAIN, messages=(msg(text),), label=True
                        )

                    assert conv(SECRET) == conv("other")
                """
            )
        )
        env = {k: v for k, v in os.environ.items() if k != "GROOMING_SHOW_CHAT"}
        run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(tmp_path)],
            capture_output=True,
            text=True,
            env=env,
            cwd=tmp_path,
        )
        assert "2 failed" in run.stdout  # the assertions really did fail, so the output is real
        assert "zq-secret-value" not in run.stdout + run.stderr
        assert "Message == Message: records differ" in run.stdout
        assert "Conversation == Conversation: records differ" in run.stdout
