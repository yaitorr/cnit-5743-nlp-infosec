"""CONDA specifics, checked against the synthetic corpus in ``synthetic_conda.SPEC``.

Everything here is synthetic. The assertions that compare message text are safe only for that
reason; do not copy the pattern into a test that reads real data (see ``conftest.py``).
"""

from dataclasses import replace

import pytest
from synthetic_conda import SPEC, Row, write_corpus

from grooming_eval.data import Split
from grooming_eval.data.conda import Conda, SlangCount


@pytest.fixture
def root(tmp_path):
    return write_corpus(tmp_path)


def by_id(root, **kwargs):
    return {c.id: c for c in Conda(root, **kwargs).conversations(Split.TEST)}


def with_row(rows, row_id, **changes):
    return [replace(r, **changes) if r.id == row_id else r for r in rows]


def test_name():
    assert Conda.name == "conda"


def test_one_conversation_per_match_in_ascending_match_order(root):
    # Match 20 holds two conversationIds, and "a" also appears in match 3: grouping is by match.
    assert [c.id for c in Conda(root).conversations(Split.TEST)] == ["3", "7", "20"]


def test_a_match_scattered_over_three_files_is_joined_in_id_order(root):
    match = by_id(root)["20"]
    assert [m.text for m in match.messages] == ["first", "second", "third", "fourth", "sixth"]
    assert [m.line for m in match.messages] == [101, 102, 103, 104, 106]


def test_blank_utterances_are_dropped_and_the_rest_renumbered(root):
    match = by_id(root)["20"]
    assert [m.index for m in match.messages] == [1, 2, 3, 4, 5]
    assert 105 not in {m.line for m in match.messages}


def test_author_is_match_and_player_slot_whatever_the_player_id(root):
    match = by_id(root)["20"]
    assert [m.author for m in match.messages] == ["20:0", "20:1", "20:1", "20:2", "20:2"]


def test_the_same_slot_in_two_matches_is_two_authors(root):
    convs = by_id(root)  # slot 0 speaks in matches 3, 7 and 20
    authors = [{m.author for m in convs[cid].messages} for cid in ("3", "7", "20")]
    assert authors[0].isdisjoint(authors[1]) and authors[1].isdisjoint(authors[2])


def test_every_conversation_is_a_negative_test_conversation_without_suspicious_marks(root):
    convs = list(Conda(root).conversations(Split.TEST))
    assert all(c.split is Split.TEST and c.label is False and c.suspicious is None for c in convs)


def test_the_conversation_id_is_the_decimal_match_id(tmp_path):
    root = write_corpus(tmp_path, [replace(r, match="020") if r.match == 20 else r for r in SPEC])
    assert "20" in by_id(root)
    assert Conda(root).slang().keys() == {"3", "7", "20"}


def test_a_match_with_only_blank_utterances_is_kept_with_no_messages(tmp_path):
    root = write_corpus(tmp_path, [*SPEC, Row("test", 900, 99, 0, 0, " ")])
    assert by_id(root)["99"].messages == ()


def test_the_injected_cleaner_is_applied(root):
    match = by_id(root, clean=str.upper)["3"]
    assert [m.text for m in match.messages] == ["PRE-GAME", "GO"]


def test_the_cleaner_sees_only_utterances(root):
    seen = []
    list(Conda(root, clean=lambda text: seen.append(text) or text).conversations(Split.TEST))
    assert sorted(seen) == sorted(r.text for r in SPEC)


def test_a_cleaner_that_blanks_text_drops_the_message(root):
    match = by_id(root, clean=lambda text: "" if text == "go" else text)["3"]
    assert [m.line for m in match.messages] == [10]


@pytest.mark.parametrize("call", ["test", "train", "slang"])
@pytest.mark.parametrize("missing", ["train", "valid", "test"])
def test_a_missing_file_fails_at_the_call(root, missing, call):
    (root / f"CONDA_{missing}.csv").unlink()
    loader = Conda(root)
    with pytest.raises(FileNotFoundError):
        loader.slang() if call == "slang" else loader.conversations(Split(call))


@pytest.mark.parametrize(
    "clash",
    [Row("test", 101, 21, 0, 0, "across files"), Row("train", 101, 20, 6, 0, "same file")],
)
def test_a_duplicate_id_fails_at_the_call(tmp_path, clash):
    with pytest.raises(ValueError, match=r"\b101\b"):
        Conda(write_corpus(tmp_path, [*SPEC, clash])).conversations(Split.TEST)


@pytest.mark.parametrize(
    ("row_id", "time", "match"),
    [
        (11, 50, "3"),  # within the train file: Id 11 said before Id 10
        (103, 4, "20"),  # across files: valid's Id 103 said before train's Ids 101 and 102
        (105, 1, "20"),  # a blank row is checked too, though it is then dropped
    ],
)
def test_id_order_that_contradicts_chat_time_fails_at_the_call(tmp_path, row_id, time, match):
    rows = with_row(SPEC, row_id, time=time)
    with pytest.raises(ValueError, match=rf"match {match}\b"):
        Conda(write_corpus(tmp_path, rows)).conversations(Split.TEST)


@pytest.mark.parametrize(
    ("field", "column"),
    [("id", "Id"), ("match", "matchId"), ("time", "chatTime"), ("slot", "playerSlot")],
)
@pytest.mark.parametrize("row_id", [103, 50])  # a labelled valid row and an unlabelled test row
def test_a_non_integer_key_fails_at_the_call(tmp_path, field, column, row_id):
    rows = with_row(SPEC, row_id, **{field: "x"})
    with pytest.raises(ValueError, match=column):
        Conda(write_corpus(tmp_path, rows)).conversations(Split.TEST)


def test_an_empty_player_slot_fails_at_the_call(tmp_path):
    rows = with_row(SPEC, 103, slot="")
    with pytest.raises(ValueError, match="playerSlot"):
        Conda(write_corpus(tmp_path, rows)).conversations(Split.TEST)


def test_slang_counts_s_among_labelled_tokens_without_separators(root):
    slang = Conda(root).slang()
    # Match 20: "S SEPA O", "O", "S O", "O" (blank row), "" -> 2 slang of 6 labelled tokens.
    assert slang["20"] == SlangCount(slang=2, labelled=6)
    assert slang["3"] == SlangCount(slang=0, labelled=3)


def test_a_match_with_only_test_rows_has_no_labelled_tokens(root):
    count = Conda(root).slang()["7"]
    assert count == SlangCount(slang=0, labelled=0)
    assert count.share is None


def test_whitespace_only_slot_classes_add_no_tokens(tmp_path):
    rows = with_row(SPEC, 11, labels="   ")
    assert Conda(write_corpus(tmp_path, rows)).slang()["3"] == SlangCount(slang=0, labelled=2)


def test_slang_has_an_entry_for_every_conversation(root):
    ids = {c.id for c in Conda(root).conversations(Split.TEST)}
    assert Conda(root).slang().keys() == ids


@pytest.mark.parametrize(
    ("count", "share"),
    [(SlangCount(slang=2, labelled=8), 0.25), (SlangCount(slang=0, labelled=3), 0.0)],
)
def test_share_is_slang_over_labelled(count, share):
    assert count.share == share


@pytest.mark.parametrize("row_id", [103, 101])  # a valid-file row and a train-file row
def test_an_unknown_slot_label_fails(tmp_path, row_id):
    rows = with_row(SPEC, row_id, labels="S X")
    with pytest.raises(ValueError, match=r"\bX\b"):
        Conda(write_corpus(tmp_path, rows)).slang()
