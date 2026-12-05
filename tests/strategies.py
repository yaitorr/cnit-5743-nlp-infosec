"""Hypothesis strategies for dataset records, reusable by any loader's tests.

A *strategy* describes how to generate random values; Hypothesis then searches for an input that
breaks a stated property and shrinks it to a minimal failing example. Everything generated here is
synthetic: no real chat text is ever involved.
"""

import operator

from hypothesis import strategies as st

from grooming_eval.data import Conversation, Message, Split

# Characters an XML 1.0 document can carry (no control characters, surrogates or non-characters).
_XML_SAFE = st.characters(blacklist_categories=("Cc", "Cs", "Cn"))
_WHITESPACE = st.sampled_from([" ", "\t", "\n", " ", " ", " "])
# Things the cleaner must get right: real entities, numeric ones, and near-misses that are not.
_ENTITY_FRAGMENTS = st.sampled_from(
    ["&amp;", "&lt;", "&nbsp;", "&#65;", "&#x42;", "&notit;", "&para", "&amp", "&;", "&", ";"]
)

chat_text = st.lists(st.one_of(_XML_SAFE, _WHITESPACE, _ENTITY_FRAGMENTS), max_size=25).map("".join)
"""Arbitrary text, including blank, whitespace-heavy and entity-laden strings."""

nonblank_text = st.builds(operator.add, st.sampled_from(["a", "b", "x", "Z"]), chat_text)
"""Text that stays non-blank through cleaning, because it starts with a letter: what a valid
``Message`` needs."""

blank_text = st.lists(
    st.sampled_from(["", " ", "\t", "\u00a0", "&nbsp;", "&#32;", "&#x20;"]), max_size=3
).map("".join)
"""Text that is blank only *after* cleaning, as well as plainly blank text: the edge the
loader's blank rule exists for, which uniform random text almost never produces."""

message_text = st.one_of(blank_text, chat_text, nonblank_text)
"""What a raw corpus message might hold: a mix of blank, odd and ordinary text."""

AUTHORS = st.sampled_from(["a", "b", "c"])
_LOADER_SPLITS = st.sampled_from([Split.TRAIN, Split.TEST])  # what a loader may emit


@st.composite
def conversations(draw, split=None, max_messages=12):
    """A valid ``Conversation``: indices 1..n, increasing lines, an in-range suspicious set."""
    split = _LOADER_SPLITS if split is None else split
    n = draw(st.integers(0, max_messages))
    lines = draw(st.lists(st.integers(1, 10_000), min_size=n, max_size=n, unique=True).map(sorted))
    authors = draw(st.lists(AUTHORS, min_size=n, max_size=n))
    texts = draw(st.lists(nonblank_text, min_size=n, max_size=n))
    messages = tuple(
        Message(index=i, line=line, author=author, text=text)
        for i, (line, author, text) in enumerate(zip(lines, authors, texts, strict=True), start=1)
    )
    flagged = st.frozensets(st.integers(1, n)) if n else st.just(frozenset())
    suspicious = draw(st.none() | flagged)
    return Conversation(
        id=draw(st.text("abcdef0123456789", min_size=1, max_size=6)),
        split=draw(split),
        messages=messages,
        label=draw(st.booleans()),
        suspicious=suspicious,
    )
