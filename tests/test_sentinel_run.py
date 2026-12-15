"""Index texts, the private score cache and per-configuration records (TASK-11; decisions 71, 74).

Synthetic texts only; nothing here needs Sentinel installed.
"""

import gzip
import json
import math
import os
import subprocess
import sys
from dataclasses import replace

import numpy as np
import pytest
from fakes import make_conversation

from grooming_eval import sentinel_run
from grooming_eval.data import Split
from grooming_eval.data.leakage import LeakageCounts
from grooming_eval.data.pan2012 import Pan2012
from grooming_eval.data.splits import EvaluationSplit
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import EARLY_ANCHOR, HIGHEST_SCORE, Configuration, read_sweep
from grooming_eval.harness import ScoredConversation
from grooming_eval.sentinel_run import (
    CACHE_KIND,
    CACHE_SCHEMA,
    DATASET_KEY,
    LEGACY_CACHE_SCHEMA,
    LEGACY_DATASET,
    REQUIRED_PROVENANCE,
    SETTING_NAMES,
    CachedConversation,
    IndexInputs,
    IndexTexts,
    SentinelConfiguration,
    cache_provenance,
    clipped_near_rule,
    index_inputs,
    index_texts,
    near_clipped,
    noise_floor,
    read_cache,
    scored,
    sweep_meta,
    texts_sha256,
    unclipped_near_rule,
    write_cache,
)
from scripts import load_script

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


# --- One conversation's cache record ----------------------------------------------------------


def test_a_record_keeps_the_labels_and_the_first_suspicious_message():
    chat = make_conversation(
        "c", Split.TEST, ["a", "b", "c", "d"], label=True, suspicious=frozenset({4, 2})
    )
    record = CachedConversation.from_conversation(chat, [0.5, -0.1, 0.0, 2])
    assert record == CachedConversation(
        id="c",
        split=Split.TEST,
        label=True,
        has_multiple_authors=True,
        first_suspicious=2,
        log_ratios=(0.5, -0.1, 0.0, 2.0),
    )
    assert type(record.log_ratios[3]) is float


@pytest.mark.parametrize("suspicious", [None, frozenset()], ids=["unannotated", "none-flagged"])
def test_no_suspicious_message_is_none(suspicious):
    chat = make_conversation("c", Split.VALIDATION, ["a"], authors=("a",), suspicious=suspicious)
    record = CachedConversation.from_conversation(chat, [0.1])
    assert record.first_suspicious is None
    assert record.has_multiple_authors is False


@pytest.mark.parametrize("n", [1, 3])
def test_a_log_ratio_count_unlike_the_message_count_is_refused(n):
    with pytest.raises(ValueError, match=f"{n} log ratios for 2 messages"):
        CachedConversation.from_conversation(
            make_conversation("c", Split.TEST, ["a", "b"]), [0.0] * n
        )


def test_float32_and_infinite_log_ratios_become_plain_floats():
    """Sentinel's scores can arrive as NumPy float32, and an empty negative side gives inf."""
    chat = make_conversation("c", Split.TEST, ["a", "b", "c"])
    ratios = [np.float32(0.25), np.float32(-np.inf), math.inf]
    record = CachedConversation.from_conversation(chat, ratios)
    assert record.log_ratios == (0.25, -math.inf, math.inf)
    assert all(type(x) is float for x in record.log_ratios)


# --- The cache ---------------------------------------------------------------------------------

PROVENANCE = {
    "carve_out_salt": "grooming-eval/validation/v2",
    "carve_out_share": 0.2,
    "leakage_min_length": 6,
    "encoder_revision": "abc",
    "sentinel_commit": "def",
    "device": "cpu",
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
    # "conda", not the legacy default, so the test shows the dataset was recorded.
    n = write_cache(records, cache_path, provenance=PROVENANCE, dataset="conda", root=tmp_path)
    assert n == 3
    with read_cache(cache_path, expect=PROVENANCE, dataset="conda") as (provenance, back):
        assert dict(provenance) == PROVENANCE | {DATASET_KEY: "conda"}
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
    write_cache([record()], cache_path, provenance=PROVENANCE, dataset="pan2012", root=tmp_path)
    differing = next(k for k in expect if PROVENANCE.get(k) != expect[k])
    with (
        pytest.raises(ValueError, match=differing),
        read_cache(cache_path, expect=expect, dataset="pan2012"),
    ):
        pass


def test_expecting_the_required_keys_is_enough(tmp_path, cache_path):
    write_cache([record()], cache_path, provenance=PROVENANCE, dataset="pan2012", root=tmp_path)
    with read_cache(cache_path, expect=REQUIRED, dataset="pan2012") as (_, records):
        assert len(list(records)) == 1


@pytest.mark.parametrize("key", sorted(REQUIRED_PROVENANCE))
def test_a_cache_without_a_required_setting_is_not_written(tmp_path, cache_path, key):
    provenance = {k: v for k, v in PROVENANCE.items() if k != key}
    with pytest.raises(ValueError, match=key):
        write_cache([record()], cache_path, provenance=provenance, dataset="pan2012", root=tmp_path)
    assert not cache_path.exists()


@pytest.mark.parametrize("key", sorted(REQUIRED_PROVENANCE))
def test_a_reader_must_check_every_required_setting(tmp_path, cache_path, key):
    write_cache([record()], cache_path, provenance=PROVENANCE, dataset="pan2012", root=tmp_path)
    expect = {k: v for k, v in REQUIRED.items() if k != key}
    with (
        pytest.raises(ValueError, match=key),
        read_cache(cache_path, expect=expect, dataset="pan2012"),
    ):
        pass


def test_a_tuple_matches_the_list_json_reads_back(tmp_path, cache_path):
    provenance = {**PROVENANCE, "max_fprs": (0.025, 0.05)}
    write_cache([record()], cache_path, provenance=provenance, dataset="pan2012", root=tmp_path)
    with read_cache(cache_path, expect=provenance, dataset="pan2012") as (_, records):
        assert len(list(records)) == 1


def test_the_file_is_gzipped_strict_json_lines_with_a_header(tmp_path, cache_path):
    write_cache(
        [record(log_ratios=(math.inf, -math.inf, 0.5))],
        cache_path,
        provenance=PROVENANCE,
        dataset="pan2012",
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
        write_cache(records, cache_path, provenance=PROVENANCE, dataset="pan2012", root=tmp_path)
    assert not cache_path.exists()


def test_the_cache_only_goes_to_a_private_directory(tmp_path):
    with pytest.raises(ValueError, match="private"):
        write_cache(
            [record()],
            tmp_path / "results" / "c.jsonl.gz",
            provenance=PROVENANCE,
            dataset="pan2012",
            root=tmp_path,
        )


def test_an_unknown_schema_is_refused(cache_path):
    cache_path.parent.mkdir(parents=True)
    with gzip.open(cache_path, "wt", encoding="utf-8") as handle:
        handle.write(json.dumps({"schema": CACHE_SCHEMA + 1, "provenance": PROVENANCE}) + "\n")
    with (
        pytest.raises(ValueError, match="schema"),
        read_cache(cache_path, expect=REQUIRED, dataset="pan2012"),
    ):
        pass


def test_a_cache_of_another_dataset_is_refused(tmp_path, cache_path):
    """TASK-15: a CONDA cache holds TEST negatives too, so only the dataset tag tells them apart."""
    write_cache([record()], cache_path, provenance=PROVENANCE, dataset="conda", root=tmp_path)
    with (
        pytest.raises(ValueError, match="conda"),
        read_cache(cache_path, expect=REQUIRED, dataset="pan2012"),
    ):
        pass


def test_the_legacy_dataset_is_the_pan2012_loaders_name():
    assert LEGACY_DATASET == Pan2012.name == "pan2012"


def test_a_cache_written_before_the_dataset_tag_reads_as_pan2012(tmp_path, cache_path):
    cache_path.parent.mkdir(parents=True)
    with gzip.open(cache_path, "wt", encoding="utf-8") as handle:
        header = {"kind": CACHE_KIND, "schema": LEGACY_CACHE_SCHEMA, "provenance": PROVENANCE}
        handle.write(json.dumps(header) + "\n")
    with read_cache(cache_path, expect=REQUIRED, dataset="pan2012") as (provenance, _):
        assert provenance[DATASET_KEY] == "pan2012"
    with (
        pytest.raises(ValueError, match="pan2012"),
        read_cache(cache_path, expect=REQUIRED, dataset="conda"),
    ):
        pass


def write_header(path, schema, provenance):
    path.parent.mkdir(parents=True)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        header = {"kind": CACHE_KIND, "schema": schema, "provenance": provenance}
        handle.write(json.dumps(header) + "\n")


@pytest.mark.parametrize(
    ("schema", "provenance"),
    [
        pytest.param(CACHE_SCHEMA, PROVENANCE, id="schema-2-without-a-dataset"),
        pytest.param(
            LEGACY_CACHE_SCHEMA, PROVENANCE | {DATASET_KEY: "pan2012"}, id="schema-1-with-a-dataset"
        ),
    ],
)
def test_a_header_that_contradicts_its_schema_is_refused(cache_path, schema, provenance):
    write_header(cache_path, schema, provenance)
    with (
        pytest.raises(ValueError, match=f"schema {schema}"),
        read_cache(cache_path, expect=REQUIRED, dataset="pan2012"),
    ):
        pass


def test_the_writer_writes_the_current_schema(tmp_path, cache_path):
    write_cache([record()], cache_path, provenance=PROVENANCE, dataset="conda", root=tmp_path)
    assert CACHE_SCHEMA == 2
    with gzip.open(cache_path, "rt", encoding="utf-8") as handle:
        assert json.loads(handle.readline())["schema"] == CACHE_SCHEMA


def test_the_dataset_is_passed_once_not_inside_the_provenance(tmp_path, cache_path):
    provenance = PROVENANCE | {DATASET_KEY: "conda"}
    with pytest.raises(ValueError, match="dataset"):
        write_cache([record()], cache_path, provenance=provenance, dataset="conda", root=tmp_path)
    assert not cache_path.exists()


def open_files() -> int:
    return len(os.listdir("/dev/fd"))  # macOS and Linux, as in test_pan2012_loader


def test_the_file_is_open_inside_the_block_and_closed_when_it_ends_early(tmp_path, cache_path):
    write_cache(
        [record("c1"), record("c2")],
        cache_path,
        provenance=PROVENANCE,
        dataset="pan2012",
        root=tmp_path,
    )
    before = open_files()
    with read_cache(cache_path, expect=REQUIRED, dataset="pan2012") as (_, records):
        next(records)
        assert open_files() == before + 1  # streamed, not read whole
    assert open_files() == before


# --- One configuration's records ---------------------------------------------------------------


def test_scored_applies_the_transform_then_the_aggregator_to_every_prefix():
    setting = SentinelConfiguration(
        configuration=Configuration(detector="sentinel", score="doubled", aggregator="sum"),
        transform=lambda ratios: [2 * r for r in ratios],
        aggregator=lambda scores: float(scores.sum()),
        near=unclipped_near_rule,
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
        near=unclipped_near_rule,
    )
    assert scored(record(log_ratios=()), setting).scores == ()


# --- The index's inputs from the split -----------------------------------------------------------


def test_index_inputs_drop_index_side_chats_that_leak_test_before_picking_texts():
    """A chat that copies a test chat is dropped and its texts never reach the index; validation's
    overlap with the kept texts is counted, not dropped. Counts written out by hand."""
    lines = [f"line {i}" for i in range(8)]
    test_chat = train("t1", lines, ("p", "v"), split=Split.TEST)
    split = EvaluationSplit(
        index_side=(
            train("copy", lines, ("x", "y")),
            train("n1", ["weather"] * 8, ("u", "w")),
            train("g1", ["cook", "hi"] * 4, ("pred", "vic"), label=True),
        ),
        validation=(train("v1", ["weather"] * 8, ("r", "s"), split=Split.VALIDATION),),
        test=(test_chat,),
        carve_out_counts=CarveOutCounts(
            share=0.2,
            salt="s",
            n_groups=(2, 1),
            n_validation_groups=(1, 0),
            n_index_side=(2, 1),
            n_validation=(1, 0),
            largest_group=(1, 1),
        ),
    )
    inputs = index_inputs(split, {"pred"})
    assert inputs == IndexInputs(
        texts=IndexTexts(positive=("cook",), negative=("weather",)),
        leakage=LeakageCounts(
            min_length=6,
            n_equal=(1, 0),  # the copy, a negative
            n_containing=(0, 0),
            n_contained=(0, 0),
            n_short_equal=(0, 0),
            n_texts_shared_validation=1,  # "weather", kept
            n_texts_shared_test=0,
        ),
    )


# --- Near the threshold under clipping (decision-97) -------------------------------------------

CUT, TOL = 0.5, 0.125  # exact in binary, so the edges below are exact


def harness_record(cid, scores=(0.0,)):
    """The near test is asked about harness records; only the id and the scores matter to it."""
    return ScoredConversation(
        id=cid, split=Split.TEST, label=False, has_multiple_authors=True, scores=tuple(scores)
    )


@pytest.fixture
def clipped_near():
    records = [
        record("at-cut", (-1.0, 0.5)),
        record("at-cut-plus-tol", (0.625,)),  # the edge counts
        record("below-cut", (-1.0, 0.25, 0.375)),  # 0.375 = CUT - TOL: the edge counts
        record("all-zero", (-1.0, 0.25)),  # clips to all zeros, and noise cannot change that
        record("moving", (1.0, 0.25)),  # above the cut by more than TOL: moves smoothly
        record("peak-and-cut", (2.0, 0.5)),  # at the cut, though its peak is not
    ]
    return near_clipped(records, TOL, cut_off=CUT, cap=None)


@pytest.mark.parametrize("threshold", [1e-300, 0.75, 100.0])
@pytest.mark.parametrize("cid", ["at-cut", "at-cut-plus-tol", "below-cut", "peak-and-cut"])
def test_a_log_ratio_within_tolerance_of_the_cut_off_is_near_at_any_threshold(
    clipped_near, cid, threshold
):
    """Noise could carry it across the cut-off, where its clipped score jumps by at least
    the cut-off, so its flag could flip wherever the threshold is."""
    assert clipped_near(harness_record(cid), threshold) is True


@pytest.mark.parametrize("threshold", [math.nextafter(0.0, 1.0), 0.0625])
def test_a_conversation_whose_scores_all_clip_to_zero_is_never_near(clipped_near, threshold):
    """The tie at 0 that made the first sweep call 147,276 test negatives near: its aggregate sits
    within tolerance of a threshold just above 0, yet no noise within tolerance can move it."""
    assert clipped_near(harness_record("all-zero", (0.0, 0.0)), threshold) is False


@pytest.mark.parametrize(
    ("threshold", "expected"),
    [
        pytest.param(1.125, True, id="highest-within-tolerance"),
        pytest.param(0.875, True, id="highest-within-tolerance-below"),
        pytest.param(1.25, False, id="highest-outside"),
    ],
)
def test_a_conversation_above_the_cut_off_is_near_by_its_highest_score(
    clipped_near, threshold, expected
):
    assert clipped_near(harness_record("moving", (1.0, 0.5)), threshold) is expected


def test_above_the_cut_off_the_aggregate_decides_not_the_largest_log_ratio(clipped_near):
    """The harness record's scores are aggregates (skewness, a top-k mean), which can sit far
    from the largest log ratio: 0.6 is near 0.7, though the log ratio 1.0 is not."""
    assert clipped_near(harness_record("moving", (0.6,)), 0.7) is True


def test_the_clipped_near_test_refuses_a_conversation_it_was_not_built_from(clipped_near):
    """An id it has no log ratios for would otherwise be judged on nothing."""
    with pytest.raises(KeyError):
        clipped_near(harness_record("unknown"), 0.5)


def test_the_clipped_near_test_refuses_a_conversation_given_twice():
    with pytest.raises(ValueError, match="twice"):
        near_clipped([record("c1"), record("c1")], TOL, cut_off=CUT, cap=None)


@pytest.mark.parametrize("tolerance", [-0.1, math.nan, math.inf])
def test_the_clipped_near_test_refuses_a_negative_or_nan_tolerance(tolerance):
    with pytest.raises(ValueError, match="tolerance"):
        near_clipped([record()], tolerance, cut_off=CUT, cap=None)


def test_unclipped_scores_are_near_by_their_highest_score_alone():
    """No jump, so the tie at 0 a clipped conversation escapes is near here."""
    rule = unclipped_near_rule([], cap=None)
    near = rule.build(TOL)
    assert rule is HIGHEST_SCORE
    assert near(harness_record("anything", (0.0, 0.0)), 0.0625) is True
    assert near(harness_record("anything", (0.0, 0.0)), 0.25) is False


def test_the_clipped_rule_is_named_and_judges_at_sentinels_cut_off():
    """Built from the cached records with the run's cut-off: a log ratio right at 0.1 is near
    at any threshold, a conversation of zeros never."""
    rule = clipped_near_rule([record("at-cut", (0.1,)), record("zeros", (-1.0,))], cap=None)
    near = rule.build(0.0)
    assert rule.name == "clipped_cut_off:0.1"  # the cut-off rides in the name
    assert near(harness_record("at-cut"), 100.0) is True
    assert near(harness_record("zeros"), math.nextafter(0.0, 1.0)) is False


@pytest.mark.parametrize("cut_off", [0.0, -0.1, math.nan])
def test_the_clipped_near_test_needs_a_positive_cut_off(cut_off):
    """At or below 0 the clipping is continuous (Sentinel's own clip at 0), so there is no jump
    for this rule to watch, and the default near test applies instead."""
    with pytest.raises(ValueError, match="cut_off"):
        near_clipped([record()], TOL, cut_off=cut_off, cap=None)


# --- The near test under a prefix cap (decision-125) ------------------------------------------


@pytest.mark.parametrize(
    "late",
    [
        pytest.param(CUT, id="at-the-cut-off"),  # uncapped: near at any threshold
        pytest.param(2.0, id="above-the-cut-off"),  # uncapped: near by its highest score
    ],
)
def test_under_a_cap_a_log_ratio_past_the_cap_does_not_make_a_conversation_near(late):
    """Message 3 is at or above the cut-off, but a sweep capped at 2 never scores it. Uncapped,
    a threshold just above its capped scores of 0 counts it near; capped at 2, every log ratio it
    reads clips to 0 and stays there, the tie at 0 decision-97 rules out."""
    records = [record("late", (-1.0, -1.0, late))]
    zeros, threshold = harness_record("late", (0.0, 0.0)), math.nextafter(0.0, 1.0)
    assert near_clipped(records, TOL, cut_off=CUT, cap=None)(zeros, threshold) is True
    assert near_clipped(records, TOL, cut_off=CUT, cap=2)(zeros, threshold) is False


@pytest.mark.parametrize("cap", [2, 50])
def test_a_cap_at_or_past_a_conversations_length_changes_nothing(cap):
    """The cap only drops messages after it: a conversation no longer than the cap is judged on
    all of them."""
    near = near_clipped([record("short-cut", (-1.0, CUT))], TOL, cut_off=CUT, cap=cap)
    assert near(harness_record("short-cut", (0.0, 0.0)), 100.0) is True


@pytest.mark.parametrize("cap", [0, -1])
def test_the_clipped_near_test_refuses_a_cap_below_one(cap):
    with pytest.raises(ValueError, match="cap"):
        near_clipped([record()], TOL, cut_off=CUT, cap=cap)


def test_the_clipped_rule_passes_its_cap_to_the_near_test():
    """The factory is where a sweep states the cap (decision-125), so it must reach the test."""
    rule = clipped_near_rule([record("late-cut", (-1.0, -1.0, 0.1))], cap=2)
    near = rule.build(0.0)
    assert rule.name == "clipped_cut_off:0.1"  # the rows carry the cap, not the name
    assert near(harness_record("late-cut", (0.0, 0.0)), math.nextafter(0.0, 1.0)) is False


def test_unclipped_scores_ignore_the_cap():
    """Highest-score nearness reads the capped scores the sweep hands it, so a cap changes
    nothing in the rule itself. Passes against the stub: a regression guard, not a red test."""
    assert unclipped_near_rule([], cap=50) is HIGHEST_SCORE


# --- Settings, tolerance and meta --------------------------------------------------------------


def test_the_fixed_settings_are_exactly_the_names_a_reader_checks(monkeypatch):
    monkeypatch.setattr(sentinel_run, "sentinel_commit", lambda: "def")
    settings = sentinel_run.fixed_settings(encoder_revision="abc", device="cpu")
    assert tuple(settings) == SETTING_NAMES
    assert settings.keys() == REQUIRED_PROVENANCE
    assert PROVENANCE.keys() == REQUIRED_PROVENANCE  # this module's example is a full record


def test_a_missing_key_never_matches_an_expected_none(tmp_path, cache_path):
    provenance = {k: v for k, v in PROVENANCE.items() if k != "neg_to_pos_ratio"}
    write_cache(
        [record()],
        cache_path,
        provenance=provenance | {"neg_to_pos_ratio": 1},
        dataset="pan2012",
        root=tmp_path,
    )
    expect = PROVENANCE | {"neg_to_pos_ratio": None}
    with (
        pytest.raises(ValueError, match="neg_to_pos_ratio"),
        read_cache(cache_path, expect=expect, dataset="pan2012"),
    ):
        pass


def test_the_texts_digest_depends_on_order_and_on_where_texts_split():
    assert texts_sha256(["a", "b"]) != texts_sha256(["b", "a"])
    assert texts_sha256(["ab", "c"]) != texts_sha256(["a", "bc"])  # no plain concatenation
    assert texts_sha256(["a", "b"]) == texts_sha256(("a", "b"))
    assert len(texts_sha256([])) == 64


def measured(*rows, revision="abc"):
    """A noise-floor file as ``scripts/measure_sentinel_noise_floor.py`` writes it, trimmed."""
    return {
        "encoder_revision": revision,
        "noise_floor": {"value": 4e-7, "device": "cpu", "dtype": "float32"},
        "measurements": [
            {"device": d, "dtype": t, "max_log_ratio_difference": v} for d, t, v in rows
        ],
    }


FLOORS = measured(("cpu", "float32", 4e-7), ("mps", "float32", 2e-7), ("mps", "float16", 1e-4))


@pytest.mark.parametrize("device, expected", [("cpu", 4e-7), ("mps", 2e-7)])
def test_the_floor_is_the_run_devices_own_float32_measurement(device, expected):
    assert noise_floor(FLOORS, PROVENANCE | {"device": device}) == expected


@pytest.mark.parametrize(
    "floors, device",
    [
        pytest.param(FLOORS, "cuda", id="device-not-measured"),
        pytest.param(measured(("mps", "float16", 1e-4)), "mps", id="only-float16"),
        pytest.param(measured(("cpu", "float32", 4e-7), revision="other"), "cpu", id="encoder"),
    ],
)
def test_a_noise_floor_measured_elsewhere_is_refused(floors, device):
    with pytest.raises(ValueError, match="noise floor"):
        noise_floor(floors, PROVENANCE | {"device": device})


CARVE_OUT = CarveOutCounts(
    share=0.2,
    salt="grooming-eval/validation/v2",
    n_groups=(8, 2),
    n_validation_groups=(2, 1),
    n_index_side=(6, 1),
    n_validation=(2, 1),
    largest_group=(1, 1),
)
LEAKAGE = LeakageCounts(
    min_length=6,
    n_equal=(1, 0),
    n_containing=(0, 0),
    n_contained=(0, 0),
    n_short_equal=(0, 0),
    n_texts_shared_validation=0,
    n_texts_shared_test=1,
)


def test_the_meta_keeps_every_cache_setting_under_its_own_name():
    provenance = cache_provenance(
        PROVENANCE | {"neg_to_pos_ratio": None},
        carve_out_counts=CARVE_OUT,
        leakage_counts=LEAKAGE,
        pins={"environment": "A", "torch": "2.15.0"},
    ) | {DATASET_KEY: "pan2012"}
    meta = sweep_meta(provenance, dataset="pan2012", extra={"noise_floor": 2e-7})
    assert meta.pins == {
        "environment": "A",
        "torch": "2.15.0",
        "encoder_revision": "abc",
        "sentinel_commit": "def",
    }
    assert meta.settings == {
        "carve_out_salt": "grooming-eval/validation/v2",
        "carve_out_share": 0.2,
        "leakage_min_length": 6,
        "device": "cpu",
        "top_k": 5,
        "neg_to_pos_ratio": "all",
        "seed": 0,
        "noise_floor": 2e-7,
    }
    assert (meta.carve_out, meta.leakage) == (CARVE_OUT, LEAKAGE)


def test_the_meta_takes_the_dataset_from_the_cache_and_refuses_another():
    provenance = cache_provenance(
        PROVENANCE, carve_out_counts=CARVE_OUT, leakage_counts=LEAKAGE, pins={"environment": "A"}
    ) | {DATASET_KEY: "conda"}
    meta = sweep_meta(provenance, dataset="conda", extra={})
    assert meta.dataset == "conda" and DATASET_KEY not in meta.settings
    with pytest.raises(ValueError, match="conda"):
        sweep_meta(provenance, dataset="pan2012", extra={})


@pytest.mark.parametrize("dataset", ["pan2012", "conda"])
def test_the_meta_refuses_a_provenance_that_names_no_dataset(dataset):
    """Only read_cache applies the legacy rule; a provenance built any other way must name one."""
    provenance = cache_provenance(
        PROVENANCE, carve_out_counts=CARVE_OUT, leakage_counts=LEAKAGE, pins={"environment": "A"}
    )
    with pytest.raises(ValueError, match="None"):
        sweep_meta(provenance, dataset=dataset, extra={})


def test_the_committed_sweep_holds_what_the_notebook_reads_it_by():
    """The results page looks rows up by these names; a sweep committed from an older grid or
    configuration list would leave it nothing to read."""
    committed = read_sweep(load_script("run_sentinel_pan2012").SWEEP)
    assert EARLY_ANCHOR in committed.grid.p_anchors
    swept = {r.configuration for r in committed.rows}
    assert {sentinel_run.CLIPPED_SKEWNESS, sentinel_run.CLIPPED_TOP3_MEAN} <= swept


def test_importing_the_run_module_loads_neither_sentinel_nor_torch():
    """The results page imports its configuration names from here, and the site is built without
    Sentinel or torch: both must stay behind the functions that need them."""
    code = (
        "import sys, grooming_eval.sentinel_run; "
        "print(sorted(m for m in ('sentinel', 'torch') if m in sys.modules))"
    )
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert run.stdout.strip() == "[]"
