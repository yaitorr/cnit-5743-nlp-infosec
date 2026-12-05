import pytest

from grooming_eval.data import clean_text


@pytest.mark.parametrize(
    ("raw", "cleaned"),
    [
        ("plain", "plain"),
        ("  padded \t\n", "padded"),
        ("a   b\n\nc", "a b c"),
        ("a &amp; b", "a & b"),  # a doubly escaped entity
        ("x&nbsp;&nbsp;y", "x y"),  # &nbsp; becomes U+00A0, which counts as whitespace
        ("Keep CASE, and punctuation!?", "Keep CASE, and punctuation!?"),
        ("&#65;&#x42;&lt;&gt;&quot;", 'AB<>"'),  # numeric, hex and named entities with ";"
        ("caf\u00e9 \u2713 \u00fcber", "caf\u00e9 \u2713 \u00fcber"),  # non-ASCII is untouched
        ("a?x=1&para=2", "a?x=1&para=2"),  # no ";": html.unescape would turn this into a pilcrow
        ("you&not me", "you&not me"),
        ("AT&T and R&B", "AT&T and R&B"),
        ("&unknownentity; stays", "&unknownentity; stays"),
        # An unknown name ending in ";" must not decode to its longest known prefix.
        ("&notit; &ampfoo; &regal; &parax; &lt3;", "&notit; &ampfoo; &regal; &parax; &lt3;"),
        ("&lt;3 &amp;&amp; &AMP; &hearts;", "<3 && & \u2665"),
        ("", ""),
        ("&nbsp;", ""),  # blank only after cleaning
    ],
)
def test_clean_text(raw, cleaned):
    assert clean_text(raw) == cleaned


def test_clean_text_unescapes_exactly_one_level():
    # The XML parser removes the first level of escaping; the cleaner removes one more and
    # stops, so text that genuinely contains "&amp;" is not silently rewritten further.
    assert clean_text("a &amp;amp; b") == "a &amp; b"
