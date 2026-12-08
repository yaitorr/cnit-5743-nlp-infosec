"""PAN-2012 specifics, checked against the synthetic corpus in ``synthetic_pan2012.SPEC``.

Everything here is synthetic. The assertions that compare message text are safe only for that
reason; do not copy the pattern into a test that reads real data (see ``conftest.py``).
"""

import os
from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest
from synthetic_pan2012 import (
    SPEC,
    TEST_PREDATORS,
    TEST_PROBLEM2,
    TEST_XML,
    TRAIN_PREDATORS,
    TRAIN_XML,
    RawConversation,
    lorem,
    write_corpus,
)

from grooming_eval.data import Split, clean_text
from grooming_eval.data.pan2012 import Pan2012


@pytest.fixture
def root(tmp_path):
    return write_corpus(tmp_path)


@pytest.fixture
def loader(root):
    return Pan2012(root)


def by_id(loader, split):
    return {c.id: c for c in loader.conversations(split)}


def positives(loader, split):
    return {c.id for c in loader.conversations(split) if c.label}


def test_name(loader):
    assert loader.name == "pan2012"


def test_all_conversations_are_kept_in_file_order(loader):
    assert [c.id for c in loader.conversations(Split.TRAIN)] == [c.id for c in SPEC.train]
    assert [c.id for c in loader.conversations(Split.TEST)] == [c.id for c in SPEC.test]


class TestMessages:
    def test_blank_messages_are_dropped_and_the_rest_renumbered(self, loader):
        gaps = by_id(loader, Split.TRAIN)["t-gaps"]
        assert [(m.index, m.line) for m in gaps.messages] == [(1, 1), (2, 4)]
        assert [m.text for m in gaps.messages] == ["first", "last"]

    def test_source_lines_are_kept_even_when_they_differ_from_position(self, loader):
        offset = by_id(loader, Split.TEST)["s-offset"]
        assert [(m.index, m.line) for m in offset.messages] == [(1, 3), (2, 7), (3, 9)]

    def test_all_blank_conversation_is_kept_with_no_messages(self, loader):
        empty = by_id(loader, Split.TEST)["s-allempty"]
        assert empty.messages == ()
        assert not empty.has_min_messages and not empty.has_multiple_authors

    def test_single_message_conversation(self, loader):
        (only_message,) = by_id(loader, Split.TEST)["s-one"].messages
        assert (only_message.index, only_message.line) == (1, 1)

    def test_non_ascii_text_and_authors_survive(self, loader):
        (message,) = by_id(loader, Split.TEST)["s-unicode"].messages
        assert (message.author, message.text) == ("üser", "héllo ✓ naïve")

    def test_authors_are_stripped(self, loader):
        (message,) = by_id(loader, Split.TEST)["s-padded"].messages
        assert message.author == "p2"


class TestCleaning:
    def test_cleaning_runs_before_the_blank_check(self, loader):
        entity = by_id(loader, Split.TEST)["s-entity"]
        assert [m.text for m in entity.messages] == ["hello", "a & b"]
        assert [m.line for m in entity.messages] == [1, 3]  # line 2 became blank once cleaned

    def test_an_identity_cleaner_still_drops_whitespace_only_messages(self, root):
        raw = by_id(Pan2012(root, clean=lambda text: text), Split.TEST)
        assert raw["s-allempty"].messages == ()  # "" and "  " are blank without any cleaning
        # "&nbsp;" is not blank to the XML parser, so with no cleaning it is kept as-is.
        assert [m.text for m in raw["s-entity"].messages] == ["hello", "&nbsp;", "a &amp; b"]

    def test_the_cleaner_receives_message_text_only(self, root):
        received: list[str] = []

        def spy(text: str) -> str:
            received.append(text)
            return text

        list(Pan2012(root, clean=spy).conversations(Split.TEST))
        assert "&nbsp;" in received and "a &amp; b" in received
        assert not {"p2", "u8", "v2"} & set(received)  # authors never go through the cleaner


class TestLabels:
    def test_positive_iff_a_split_predator_wrote_in_the_conversation(self, loader):
        assert positives(loader, Split.TRAIN) == {"t-pos"}
        assert positives(loader, Split.TEST) == {"s-pos", "s-padded"}

    def test_predator_lists_are_per_split(self, loader):
        # t-cross has the test predator p2 and s-cross the train predator p1; neither counts.
        assert "t-cross" not in positives(loader, Split.TRAIN)
        assert "s-cross" not in positives(loader, Split.TEST)

    def test_a_predator_whose_every_message_is_blank_still_makes_it_positive(self, tmp_path):
        spec = replace(SPEC, train=[RawConversation("t1", [("p1", ""), ("v1", "hello")])])
        (conv,) = Pan2012(write_corpus(tmp_path, spec)).conversations(Split.TRAIN)
        assert conv.label is True

    def test_crlf_blank_lines_and_padding_in_the_label_files_are_tolerated(self, root):
        (root / TEST_PREDATORS).write_bytes(b"\r\n  p2  \r\n\r\n")
        (root / TRAIN_PREDATORS).write_bytes(b"p1\r\n\r\n")
        assert "s-pos" in positives(Pan2012(root), Split.TEST)
        assert "t-pos" in positives(Pan2012(root), Split.TRAIN)


class TestSuspiciousLabels:
    def test_flagged_source_lines_become_message_indices(self, loader):
        test = by_id(loader, Split.TEST)
        assert test["s-pos"].suspicious == frozenset({2, 4})  # lines 2, 5; line 3 was blank
        assert test["s-offset"].suspicious == frozenset({2})  # line 7 is the second message

    def test_a_labelled_split_gives_an_empty_set_where_nothing_is_flagged(self, loader):
        assert by_id(loader, Split.TEST)["s-five"].suspicious == frozenset()

    def test_the_train_split_has_no_message_labels(self, loader):
        assert all(c.suspicious is None for c in loader.conversations(Split.TRAIN))

    def test_a_flag_on_a_blank_message_fails_loudly(self, tmp_path):
        loader = Pan2012(write_corpus(tmp_path, replace(SPEC, problem2={"s-pos": {3}})))
        with pytest.raises(ValueError, match="s-pos.*line 3"):
            list(loader.conversations(Split.TEST))

    def test_a_flag_past_the_end_of_the_conversation_fails_loudly(self, tmp_path):
        loader = Pan2012(write_corpus(tmp_path, replace(SPEC, problem2={"s-one": {99}})))
        with pytest.raises(ValueError, match="s-one.*line 99"):
            list(loader.conversations(Split.TEST))

    def test_a_flagged_id_missing_from_the_corpus_is_reported_after_a_full_pass(self, tmp_path):
        loader = Pan2012(write_corpus(tmp_path, replace(SPEC, problem2={"ghost": {1}})))
        stream = loader.conversations(Split.TEST)
        next(stream)  # a partial read does not trip the check...
        with pytest.raises(ValueError, match="1 conversation ids not in the corpus"):
            list(stream)  # ...finishing the pass does


class TestFlags:
    def test_flags_use_kept_messages(self, loader):
        test = by_id(loader, Split.TEST)
        assert not test["s-five"].has_min_messages  # six lines in the file, five kept
        assert test["s-pos"].has_min_messages and test["s-pos"].has_multiple_authors
        train = by_id(loader, Split.TRAIN)
        assert train["t-single"].has_min_messages and not train["t-single"].has_multiple_authors


def test_every_kept_message_traces_back_to_the_raw_file(root, loader):
    """(id, line) addresses the raw message; the lines that are missing are exactly the blanks."""
    raw = {
        conv.get("id"): {
            int(m.get("line")): ((m.findtext("author") or "").strip(), m.findtext("text") or "")
            for m in conv.findall("message")
        }
        for conv in ET.parse(root / TEST_XML).getroot()
    }
    for conv in loader.conversations(Split.TEST):
        source = raw[conv.id]
        for m in conv.messages:
            author, text = source[m.line]
            assert (m.author, m.text) == (author, clean_text(text))
        kept = {m.line for m in conv.messages}
        blank = {line for line, (_, text) in source.items() if not clean_text(text)}
        assert set(source) - kept == blank


class TestFailureModes:
    """Problems with the inputs surface when ``conversations()`` is called, not mid-stream."""

    @pytest.mark.parametrize(
        ("split", "missing"),
        [
            pytest.param(Split.TRAIN, TRAIN_PREDATORS, id="train-predators"),
            pytest.param(Split.TRAIN, TRAIN_XML, id="train-xml"),
            pytest.param(Split.TEST, TEST_PREDATORS, id="test-predators"),
            pytest.param(Split.TEST, TEST_PROBLEM2, id="test-problem2"),
            pytest.param(Split.TEST, TEST_XML, id="test-xml"),
        ],
    )
    def test_a_missing_file_raises_at_the_call(self, root, split, missing):
        (root / missing).unlink()
        with pytest.raises(FileNotFoundError):
            Pan2012(root).conversations(split)

    def test_a_wrong_root_raises_at_the_call(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            Pan2012(tmp_path / "nowhere").conversations(Split.TRAIN)

    @pytest.mark.parametrize("content", ["", "  \n\r\n\t\n"], ids=["empty", "whitespace-only"])
    def test_a_predator_list_with_no_ids_raises_at_the_call(self, root, content):
        (root / TEST_PREDATORS).write_text(content, encoding="utf-8")
        with pytest.raises(ValueError, match="predator"):
            Pan2012(root).conversations(Split.TEST)

    def test_a_malformed_problem2_row_raises_at_the_call(self, root):
        (root / TEST_PROBLEM2).write_text("s-pos\t2\nno-tab-here\n", encoding="utf-8")
        with pytest.raises(ValueError, match="row 2"):
            Pan2012(root).conversations(Split.TEST)

    def test_a_conversation_without_an_id_raises(self, root):
        path = root / TRAIN_XML
        path.write_text(
            path.read_text().replace('<conversation id="t-short">', "<conversation>"), newline=""
        )
        with pytest.raises(ValueError, match="no id"):
            list(Pan2012(root).conversations(Split.TRAIN))

    @pytest.mark.parametrize("broken", ['line="x"', ""], ids=["non-integer", "missing"])
    def test_a_kept_message_without_an_integer_line_raises_naming_the_conversation(
        self, root, broken
    ):
        path = root / TRAIN_XML
        raw = path.read_text()
        start = raw.index('<conversation id="t-short">')
        patched = raw[start:].replace('<message line="1">', f"<message {broken}>", 1)
        path.write_text(raw[:start] + patched, newline="")
        with pytest.raises(ValueError, match="t-short.*line attribute"):
            list(Pan2012(root).conversations(Split.TRAIN))

    def test_validation_is_refused_at_the_call(self, loader):
        with pytest.raises(ValueError, match="validation"):
            loader.conversations(Split.VALIDATION)

    def test_a_duplicate_conversation_id_raises(self, tmp_path):
        twin = RawConversation("dup", lorem(2))
        loader = Pan2012(write_corpus(tmp_path, replace(SPEC, train=[twin, twin])))
        with pytest.raises(ValueError, match="duplicate conversation id dup"):
            list(loader.conversations(Split.TRAIN))


class TestStreaming:
    def test_the_file_is_read_lazily(self, tmp_path):
        """A corrupt tail must not stop the first conversation from arriving."""
        big = [
            RawConversation("first", [("a", "x" * 5_000)]),
            RawConversation("last", [("a", "y" * 40_000)]),
        ]
        root = write_corpus(tmp_path, replace(SPEC, test=big, problem2={}))
        path = root / TEST_XML
        path.write_text(path.read_text().replace("</conversations>", "<oops"), newline="")
        stream = Pan2012(root).conversations(Split.TEST)
        assert next(stream).id == "first"  # a whole-file parse would have raised already
        with pytest.raises(ET.ParseError):
            list(stream)

    @pytest.mark.parametrize("other", [Split.TRAIN, Split.TEST])
    def test_interleaved_streams_do_not_share_state(self, loader, other):
        expected_train = [c.id for c in loader.conversations(Split.TRAIN)]
        expected_other = [c.id for c in loader.conversations(other)]
        a, b = loader.conversations(Split.TRAIN), loader.conversations(other)
        seen_a, seen_b = [], []
        for _ in range(len(expected_train)):
            seen_a.append(next(a).id)
            seen_b.append(next(b).id)
        assert seen_a == expected_train
        assert seen_b == expected_other[: len(seen_b)]

    def test_closing_a_stream_releases_the_xml_file(self, loader):
        """The stream holds the file open mid-iteration and gives it back on ``close()``.

        Counting descriptors is blunt but unambiguous. It does not prove the loader uses a
        ``with`` block: CPython would also close a dropped handle when the generator's frame
        goes away. It pins the behaviour a consumer relies on.
        """

        def open_files() -> int:
            return len(os.listdir("/dev/fd"))  # macOS and Linux; Windows is not covered (README)

        before = open_files()
        stream = loader.conversations(Split.TEST)
        next(stream)
        assert open_files() == before + 1
        stream.close()
        assert open_files() == before


class TestPredators:
    """``predators(TRAIN)`` serves Sentinel's index (decision-71); no other split's list leaves."""

    def test_train_predators_are_the_train_list(self, loader):
        assert loader.predators(Split.TRAIN) == frozenset({"p1"})

    def test_ids_are_stripped_like_the_labels(self, root):
        path = root / TRAIN_PREDATORS
        path.write_text(" p1 \n\n", encoding="utf-8")
        assert Pan2012(root).predators(Split.TRAIN) == frozenset({"p1"})

    @pytest.mark.parametrize("split", [Split.TEST, Split.VALIDATION])
    def test_other_splits_are_refused_without_naming_anyone(self, loader, split):
        with pytest.raises(ValueError) as refused:
            loader.predators(split)
        assert "p2" not in str(refused.value)

    def test_an_empty_list_is_an_error(self, root):
        (root / TRAIN_PREDATORS).write_text("\n", encoding="utf-8")
        with pytest.raises(ValueError, match="no predator ids"):
            Pan2012(root).predators(Split.TRAIN)
