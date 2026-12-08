"""Index texts, the private score cache and per-configuration records (TASK-11; decisions 71, 74).

Synthetic texts only; nothing here needs Sentinel installed.
"""

import gzip
import json
import math
import os
from dataclasses import replace

import pytest
from fakes import make_conversation

from grooming_eval.data import Split
from grooming_eval.evaluation import Configuration
from grooming_eval.harness import ScoredConversation
from grooming_eval.sentinel_run import (
    CACHE_SCHEMA,
    REQUIRED_PROVENANCE,
    CachedConversation,
    SentinelConfiguration,
    index_texts,
    read_cache,
    scored,
    write_cache,
)

# --- Index texts (decision-71) -----------------------------------------------------------------


def train(cid, texts, authors, *, label=False, split=Split.TRAIN):
    return make_conversation(cid, split, texts, label=label, authors=authors)


def test_the_harmful_side_is_the_predators_messages_in_positive_chats():
    texts_in_turn = ["grooming 1", "decoy 1", "grooming 2", "decoy 2"]
    chat = train("p", texts_in_turn, ("pred", "decoy"), label=True)
    texts = index_texts([chat], harmful_authors={"pred"})
    assert texts.positive == ("grooming 1", "grooming 2")
    assert texts.negative == ()  # the decoy's lines go to neither side


def test_the_benign_side_is_every_message_of_negative_chats():
    chat = train("n", ["one", "two", "three"], ("a", "b"))
    texts = index_texts([chat], harmful_authors={"pred"})
    assert texts.negative == ("one", "two", "three")
    assert texts.positive == ()


def test_each_side_holds_each_text_once_in_first_occurrence_order():
    chats = [
        train("n1", ["lol", "hi", "lol"], ("a", "b")),
        train("n2", ["hi", "ok"], ("c", "d")),
        train("p", ["hey", "x", "hey"], ("pred", "decoy"), label=True),
    ]
    texts = index_texts(chats, harmful_authors={"pred"})
    assert texts.negative == ("lol", "hi", "ok")
    assert texts.positive == ("hey",)


def test_a_text_on_both_sides_stays_on_both():
    """A generic line then scores near 0 (neutral), which is what it should score."""
    chats = [
        train("n", ["hi", "bye"], ("a", "b")),
        train("p", ["hi", "reply"], ("pred", "decoy"), label=True),
    ]
    texts = index_texts(chats, harmful_authors={"pred"})
    assert "hi" in texts.positive and "hi" in texts.negative


@pytest.mark.parametrize("split", [Split.VALIDATION, Split.TEST])
def test_held_out_conversations_are_refused(split):
    chats = [train("ok", ["a"], ("a",)), train("bad", ["b"], ("b",), split=split)]
    with pytest.raises(ValueError, match=split.value):
        index_texts(chats, harmful_authors=set())


def test_repr_shows_counts_not_texts():
    texts = index_texts([train("n", ["private words"], ("a",))], harmful_authors=set())
    assert "private words" not in repr(texts)
    assert "1" in repr(texts)


# --- The cache ---------------------------------------------------------------------------------

PROVENANCE = {
    "carve_out_salt": "grooming-eval/validation/v2",
    "carve_out_share": 0.2,
    "encoder_revision": "abc",
    "top_k": 5,
    "neg_to_pos_ratio": 10,
    "seed": 0,
}
REQUIRED = {k: PROVENANCE[k] for k in REQUIRED_PROVENANCE}


def record(cid="c1", log_ratios=(0.5, -0.2, 0.0), **changes):
    base = CachedConversation(
        id=cid,
        split=Split.TEST,
        label=True,
        has_multiple_authors=True,
        first_suspicious=2,
        log_ratios=tuple(log_ratios),
    )
    return replace(base, **changes)


@pytest.fixture
def cache_path(tmp_path):
    return tmp_path / "results" / "private" / "cache.jsonl.gz"


def test_records_and_provenance_round_trip(tmp_path, cache_path):
    records = [
        record("c1"),
        record("c2", (), split=Split.VALIDATION, label=False, first_suspicious=None),
        record("c3", (math.inf, -math.inf, 1e-300), has_multiple_authors=False),
    ]
    assert write_cache(records, cache_path, provenance=PROVENANCE, root=tmp_path) == 3
    with read_cache(cache_path, expect=PROVENANCE) as (provenance, back):
        assert dict(provenance) == PROVENANCE
        back = list(back)
    assert back == records
    # Split is a StrEnum, so "test" == Split.TEST: equality alone would let plain strings through.
    assert all(type(r.split) is Split for r in back)


def strict_json(line):
    """Python's json reads Infinity and NaN, which are not JSON; refuse them here."""

    def refuse(constant):
        raise ValueError(f"{constant} is not JSON")

    return json.loads(line, parse_constant=refuse)


@pytest.mark.parametrize(
    "expect",
    [
        pytest.param({**REQUIRED, "encoder_revision": "other"}, id="another-encoder"),
        pytest.param({**REQUIRED, "carve_out_salt": "grooming-eval/validation/v1"}, id="old-salt"),
        pytest.param({**PROVENANCE, "index_digest": "f00"}, id="key-not-recorded"),
        pytest.param({**PROVENANCE, "top_k": 3}, id="one-key-of-several-differs"),
    ],
)
def test_a_cache_from_other_settings_is_refused(tmp_path, cache_path, expect):
    """decision-81: a cache scored under another carve-out or encoder is never read silently."""
    write_cache([record()], cache_path, provenance=PROVENANCE, root=tmp_path)
    differing = next(k for k in expect if PROVENANCE.get(k) != expect[k])
    with pytest.raises(ValueError, match=differing), read_cache(cache_path, expect=expect):
        pass


def test_expecting_the_required_keys_is_enough(tmp_path, cache_path):
    write_cache([record()], cache_path, provenance=PROVENANCE, root=tmp_path)
    with read_cache(cache_path, expect=REQUIRED) as (_, records):
        assert len(list(records)) == 1


@pytest.mark.parametrize("key", sorted(REQUIRED_PROVENANCE))
def test_a_cache_without_a_required_setting_is_not_written(tmp_path, cache_path, key):
    provenance = {k: v for k, v in PROVENANCE.items() if k != key}
    with pytest.raises(ValueError, match=key):
        write_cache([record()], cache_path, provenance=provenance, root=tmp_path)
    assert not cache_path.exists()


@pytest.mark.parametrize("key", sorted(REQUIRED_PROVENANCE))
def test_a_reader_must_check_every_required_setting(tmp_path, cache_path, key):
    write_cache([record()], cache_path, provenance=PROVENANCE, root=tmp_path)
    expect = {k: v for k, v in REQUIRED.items() if k != key}
    with pytest.raises(ValueError, match=key), read_cache(cache_path, expect=expect):
        pass


def test_a_tuple_matches_the_list_json_reads_back(tmp_path, cache_path):
    provenance = {**PROVENANCE, "max_fprs": (0.025, 0.05)}
    write_cache([record()], cache_path, provenance=provenance, root=tmp_path)
    with read_cache(cache_path, expect=provenance) as (_, records):
        assert len(list(records)) == 1


def test_the_file_is_gzipped_strict_json_lines_with_a_header(tmp_path, cache_path):
    write_cache(
        [record(log_ratios=(math.inf, -math.inf, 0.5))],
        cache_path,
        provenance=PROVENANCE,
        root=tmp_path,
    )
    with gzip.open(cache_path, "rt", encoding="utf-8") as handle:
        lines = [strict_json(line) for line in handle]
    assert lines[0]["schema"] == CACHE_SCHEMA
    assert len(lines) == 2
    assert ["inf", "-inf", 0.5] in lines[1].values()


def test_a_nan_is_refused_and_leaves_no_file(tmp_path, cache_path):
    records = [record("c1"), record("c2", log_ratios=(math.nan,))]  # fails after a good line
    with pytest.raises(ValueError):
        write_cache(records, cache_path, provenance=PROVENANCE, root=tmp_path)
    assert not cache_path.exists()


def test_the_cache_only_goes_to_a_private_directory(tmp_path):
    with pytest.raises(ValueError, match="private"):
        write_cache(
            [record()], tmp_path / "results" / "c.jsonl.gz", provenance=PROVENANCE, root=tmp_path
        )


def test_an_unknown_schema_is_refused(cache_path):
    cache_path.parent.mkdir(parents=True)
    with gzip.open(cache_path, "wt", encoding="utf-8") as handle:
        handle.write(json.dumps({"schema": CACHE_SCHEMA + 1, "provenance": PROVENANCE}) + "\n")
    with pytest.raises(ValueError, match="schema"), read_cache(cache_path, expect=REQUIRED):
        pass


def open_files() -> int:
    return len(os.listdir("/dev/fd"))  # macOS and Linux, as in test_pan2012_loader


def test_the_file_is_open_inside_the_block_and_closed_when_it_ends_early(tmp_path, cache_path):
    write_cache([record("c1"), record("c2")], cache_path, provenance=PROVENANCE, root=tmp_path)
    before = open_files()
    with read_cache(cache_path, expect=REQUIRED) as (_, records):
        next(records)
        assert open_files() == before + 1  # streamed, not read whole
    assert open_files() == before


# --- One configuration's records ---------------------------------------------------------------


def test_scored_applies_the_transform_then_the_aggregator_to_every_prefix():
    setting = SentinelConfiguration(
        configuration=Configuration(detector="sentinel", score="doubled", aggregator="sum"),
        transform=lambda ratios: [2 * r for r in ratios],
        aggregator=lambda scores: float(scores.sum()),
    )
    result = scored(record(log_ratios=(0.5, -0.25, 1.0)), setting)
    assert result == ScoredConversation(
        id="c1", split=Split.TEST, label=True, has_multiple_authors=True, scores=(1.0, 0.5, 2.5)
    )


def test_scored_keeps_an_empty_conversation_empty():
    setting = SentinelConfiguration(
        configuration=Configuration(detector="sentinel", score="raw", aggregator="sum"),
        transform=list,
        aggregator=lambda scores: float(scores.sum()),
    )
    assert scored(record(log_ratios=()), setting).scores == ()
