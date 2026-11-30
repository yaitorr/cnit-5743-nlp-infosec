"""Property-based tests: statements that must hold for *every* input, checked on generated ones.

An example-based test says "for this input, expect that output". A property says "for any input
of this shape, this is always true", and Hypothesis hunts for a counterexample. Use properties
where the rule is general (invariants, round trips, comparison with a simple model) and keep
examples for the specific cases that motivated a rule (see ``test_cleaning.py``).
"""

import dataclasses
import html
import operator
import tempfile
from html.entities import html5
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from strategies import chat_text, conversations, message_text
from synthetic_pan2012 import Corpus, RawConversation, write_corpus

from grooming_eval.data import Conversation, Message, Split, clean_text, only
from grooming_eval.data.pan2012 import Pan2012

# --- clean_text -----------------------------------------------------------------------------


@given(chat_text)
def test_cleaned_text_is_normalised_whitespace(text):
    cleaned = clean_text(text)
    assert cleaned == cleaned.strip()
    assert "  " not in cleaned
    assert all(not c.isspace() or c == " " for c in cleaned)  # tabs, NBSP etc. all became " "


@given(chat_text.filter(lambda t: "&" not in t))
def test_without_ampersands_cleaning_is_just_whitespace_normalisation(text):
    # A model of the cleaner for the entity-free case, written the obvious way.
    assert clean_text(text) == " ".join(text.split())


@given(chat_text.filter(lambda t: "&" not in t))
def test_cleaning_is_idempotent_where_there_is_nothing_to_decode(text):
    once = clean_text(text)
    assert clean_text(once) == once


def test_cleaning_is_not_idempotent_in_general():
    # Not a property: this is the documented limit. One call decodes exactly one level, so
    # applying it twice to doubly escaped text goes further. Loaders must clean once.
    assert clean_text(clean_text("&amp;amp;")) != clean_text("&amp;amp;")


_REAL_ENTITIES = sorted(name for name in html5 if name.endswith(";"))


@given(st.sampled_from(_REAL_ENTITIES))
def test_every_real_entity_decodes_exactly_as_the_standard_library_does(name):
    decoded = html.unescape(f"&{name}")
    assert clean_text(f"&{name}") == " ".join(decoded.split())


# Real names that html.unescape also accepts *without* a semicolon ("&not", "&para", "&amp" ...).
_LEGACY_PREFIXES = sorted(name for name in html5 if not name.endswith(";"))
# Bias towards the hazard: an unknown name that starts with one of them, such as "notit".
_UNKNOWN_NAMES = st.builds(
    operator.add,
    st.sampled_from(_LEGACY_PREFIXES),
    st.text("abcdefghijklmnopqrstuvwxyz0123456789", min_size=1, max_size=6),
).filter(lambda name: f"{name};" not in html5)


@given(_UNKNOWN_NAMES)
def test_an_unknown_entity_name_is_left_exactly_as_written(name):
    # html.unescape would turn "&notit;" into "\u00acit;": the cleaner must not.
    assert clean_text(f"&{name};") == f"&{name};"


@given(st.text())
def test_cleaning_never_raises_and_never_returns_non_text(text):
    assert isinstance(clean_text(text), str)


# --- records --------------------------------------------------------------------------------


@given(st.text())
def test_a_message_is_valid_exactly_when_its_text_is_not_blank(text):
    if text.strip():
        assert Message(index=1, line=1, author="a", text=text).text == text
    else:
        with pytest.raises(ValueError):
            Message(index=1, line=1, author="a", text=text)


@given(conversations())
def test_flags_follow_their_definitions(conversation):
    messages = conversation.messages
    assert conversation.has_min_messages == (len(messages) >= 6)
    assert conversation.has_multiple_authors == (len({m.author for m in messages}) >= 2)


@given(conversations(max_messages=12).filter(lambda c: c.messages), st.data())
def test_breaking_the_numbering_always_fails_construction(conversation, data):
    position = data.draw(st.integers(0, len(conversation.messages) - 1))
    broken = list(conversation.messages)
    broken[position] = dataclasses.replace(broken[position], index=broken[position].index + 1)
    with pytest.raises(ValueError, match="indices"):
        dataclasses.replace(conversation, messages=tuple(broken))


@given(conversations().filter(lambda c: len(c.messages) >= 2), st.data())
def test_a_non_increasing_line_always_fails_construction(conversation, data):
    position = data.draw(st.integers(1, len(conversation.messages) - 1))
    broken = list(conversation.messages)
    broken[position] = dataclasses.replace(broken[position], line=broken[position - 1].line)
    with pytest.raises(ValueError, match="lines"):
        dataclasses.replace(conversation, messages=tuple(broken))


# --- the split guard ------------------------------------------------------------------------


@given(
    st.lists(conversations(split=st.sampled_from(list(Split))), max_size=8), st.sampled_from(Split)
)
def test_only_passes_everything_or_stops_at_the_first_stray(stream, wanted):
    seen: list[Conversation] = []
    first_stray = next((i for i, c in enumerate(stream) if c.split is not wanted), None)
    guarded = only(wanted, stream)
    if first_stray is None:
        assert list(guarded) == stream
    else:
        with pytest.raises(ValueError):
            for conversation in guarded:
                seen.append(conversation)
        assert seen == stream[:first_stray]  # lazy: nothing after the stray was consumed


# --- the loader against a plain restatement of its rules -----------------------------------

_PREDATORS = {"p1"}


@st.composite
def corpora(draw):
    """Random PAN-format corpora: blank and entity-laden messages, offset lines, flagged lines."""
    count = draw(st.integers(0, 5))
    raw, flagged = [], {}
    for number in range(count):
        size = draw(st.integers(0, 8))
        messages = draw(
            st.lists(
                st.tuples(st.sampled_from(["a", "b", "p1", " p1 "]), message_text),
                min_size=size,
                max_size=size,
            )
        )
        lines = draw(st.lists(st.integers(1, 500), min_size=size, max_size=size, unique=True))
        raw.append(RawConversation(f"c{number}", messages, sorted(lines)))
        kept = [ln for ln, (_, t) in zip(sorted(lines), messages, strict=True) if clean_text(t)]
        picked = draw(st.frozensets(st.sampled_from(kept))) if kept else frozenset()
        if picked:
            flagged[f"c{number}"] = set(picked)
    return Corpus(
        train=[],
        test=raw,
        train_predators={"p1"},
        test_predators=_PREDATORS,
        problem2=flagged,
    )


@settings(max_examples=60, deadline=None)  # each example writes five small files
@given(corpora())
def test_loader_agrees_with_a_plain_restatement_of_the_rules(corpus):
    with tempfile.TemporaryDirectory() as directory:
        loaded = list(Pan2012(write_corpus(Path(directory), corpus)).conversations(Split.TEST))

    assert [c.id for c in loaded] == [c.id for c in corpus.test]
    for conversation, source in zip(loaded, corpus.test, strict=True):
        lines = source.lines
        kept = [
            (line, author.strip(), clean_text(text))
            for line, (author, text) in zip(lines, source.messages, strict=True)
            if clean_text(text)
        ]
        assert [(m.index, m.line, m.author, m.text) for m in conversation.messages] == [
            (i, line, author, text) for i, (line, author, text) in enumerate(kept, start=1)
        ]
        assert conversation.label == any(a.strip() in _PREDATORS for a, _ in source.messages)
        flagged_lines = corpus.problem2.get(source.id, set())
        assert conversation.suspicious == frozenset(
            i for i, (line, _, _) in enumerate(kept, start=1) if line in flagged_lines
        )
        assert conversation.split is Split.TEST
