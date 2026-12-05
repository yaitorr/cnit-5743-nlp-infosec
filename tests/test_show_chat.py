"""The chat opt-out is one switch, read one way, everywhere (grooming_eval.show_chat)."""

import re
from pathlib import Path

import pytest

from grooming_eval.show_chat import VARIABLE, show_chat

REPO = Path(__file__).resolve().parents[1]
# A direct read of the variable: os.environ.get("GROOMING_SHOW_CHAT"), os.environ["..."], getenv.
EXEMPT = {"show_chat.py", "test_show_chat.py"}  # the reader itself, and this file's examples
DIRECT_READ = re.compile(r"""(environ(\.get)?|getenv)\s*[\[(]\s*["']""" + VARIABLE)


def test_only_the_exact_value_one_turns_it_on(monkeypatch):
    monkeypatch.delenv(VARIABLE, raising=False)
    assert not show_chat()
    for value in ["", "0", "true", "yes", " 1"]:
        monkeypatch.setenv(VARIABLE, value)
        assert not show_chat(), value
    monkeypatch.setenv(VARIABLE, "1")
    assert show_chat()


@pytest.mark.parametrize("folder", ["src", "tests", "scripts", "notebooks"])
def test_nothing_reads_the_variable_except_show_chat(folder):
    """Readers go through show_chat(), so a new one cannot quietly use another rule."""
    readers = [
        str(path.relative_to(REPO))
        for path in (REPO / folder).rglob("*.py")
        if path.name not in EXEMPT and DIRECT_READ.search(path.read_text(encoding="utf-8"))
    ]
    assert readers == []


def test_the_pattern_finds_a_direct_read():
    """The check above is only as good as its pattern."""
    assert DIRECT_READ.search(f'os.environ.get("{VARIABLE}") == "1"')
    assert DIRECT_READ.search(f"os.getenv('{VARIABLE}')")
    assert not DIRECT_READ.search(f'monkeypatch.setenv("{VARIABLE}", "1")')
