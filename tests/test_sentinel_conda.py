"""Sentinel's false flags on CONDA (TASK-15, decision-168), on synthetic records.

Every expected count is worked out by hand from the inputs in the test. The tests that flag with
Sentinel's skewness skip without Sentinel installed (environments A and B run them).
"""

import hashlib
import importlib.util
import json
from dataclasses import asdict, replace

import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail
from fakes import make_conversation

from grooming_eval.data import Split
from grooming_eval.data.conda import FILES, SHA256, SlangCount, source
from grooming_eval.data.leakage import LeakageCounts
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.sentinel_breakdown import (
    AuthorCount,
    LengthBand,
    Overlap,
    author_count,
    check_aggregate,
    facts,
    index_sides,
)
from grooming_eval.sentinel_conda import (
    FILE,
    FLAGGABLE_FROM,
    HIGH_FROM,
    KIND,
    LOW_BELOW,
    MIN_LABELLED,
    REQUIRED_META,
    SCHEMA,
    VALUES,
    FalseFlagsFile,
    Grouping,
    MatchFacts,
    Scope,
    SlangBand,
    check_cache,
    conda_cache_provenance,
    false_flags_document,
    false_flags_meta,
    match_facts,
    read_false_flags,
    slang_band,
    tabulate,
    texts_on_index,
    write_false_flags,
)
from grooming_eval.sentinel_run import (
    DATASET_KEY,
    REQUIRED_PROVENANCE,
    CachedConversation,
    IndexTexts,
    read_cache,
    sweep_meta,
    write_cache,
)

# Written out, not computed with point_key: a wrong key fails here instead of agreeing with itself.
CLIPPED_5, CLIPPED_1, UNCLIPPED_5 = (
    "clipped-skewness@0.05",
    "clipped-skewness@0.01",
    "unclipped-skewness@0.05",
)
POINTS = (CLIPPED_5, CLIPPED_1, UNCLIPPED_5)


# --- Constants: decision-168 fixed them before any score --------------------------------------


def test_the_bands_and_the_scope_are_decision_168s():
    assert (LOW_BELOW, HIGH_FROM, MIN_LABELLED, FLAGGABLE_FROM) == (0.10, 0.20, 10, 10)
    assert FILE == "sentinel_conda_false_flags.json"
    assert tuple(Scope) == ("all", "10+", "flagged-slice")


def test_every_grouping_lists_every_value_once_in_a_fixed_order():
    assert VALUES == {
        Grouping.TOTAL: ("all",),
        Grouping.SLANG: ("low", "middle", "high", "few-labels"),
        Grouping.AUTHOR_COUNT: ("0", "1", "2", "3+"),
        Grouping.BAND: ("0", "1-5", "6-9", "10-49", "50+"),
    }


# --- Slang bands ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("slang", "labelled", "band"),
    [
        (0, 10, SlangBand.LOW),  # exactly MIN_LABELLED words is enough to band
        (9, 100, SlangBand.LOW),
        (1, 10, SlangBand.MIDDLE),  # exactly LOW_BELOW is middle
        (3, 30, SlangBand.MIDDLE),
        (19, 100, SlangBand.MIDDLE),
        (2, 10, SlangBand.HIGH),  # exactly HIGH_FROM is high
        (7, 35, SlangBand.HIGH),
        (10, 10, SlangBand.HIGH),
        (0, 9, SlangBand.FEW_LABELS),  # one word short, however little slang
        (9, 9, SlangBand.FEW_LABELS),  # ... or however much
        (0, 0, SlangBand.FEW_LABELS),  # no labels at all (test-file-only matches)
    ],
)
def test_a_match_is_banded_by_its_share_once_it_has_ten_labelled_words(slang, labelled, band):
    assert slang_band(SlangCount(slang=slang, labelled=labelled)) is band


@pytest.mark.parametrize(("slang", "labelled"), [(11, 10), (-1, 10), (0, -1)])
def test_an_impossible_slang_count_is_refused(slang, labelled):
    with pytest.raises(ValueError):
        slang_band(SlangCount(slang=slang, labelled=labelled))


# --- Author counts -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("n_messages", "authors", "count"),
    [
        (0, ("a",), AuthorCount.NONE),  # cleaning left no message, so no author
        (4, ("a",), AuthorCount.ONE),
        (4, ("a", "b"), AuthorCount.TWO),
        (6, ("a", "a", "b"), AuthorCount.TWO),  # distinct authors, not messages
        (3, ("a", "b", "c"), AuthorCount.THREE_OR_MORE),
        (10, tuple("abcdefghij"), AuthorCount.THREE_OR_MORE),
        (2, ("a", "b", "c"), AuthorCount.TWO),  # only authors who wrote a message count
    ],
)
def test_authors_are_counted_as_none_one_two_or_three_or_more(n_messages, authors, count):
    conversation = make_conversation(
        "c", Split.TEST, [f"line {i}" for i in range(n_messages)], authors=authors
    )
    assert author_count(conversation) is count


# --- One match joined with its record (needs Sentinel's skewness) ------------------------------


@pytest.fixture
def with_sentinel():
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail("sentinel is not installed (environments A and B run this)", REQUIRE_SENTINEL)


SPIKE = 50.0  # one log ratio far above every other message's 0
INDEX = IndexTexts(positive=("lure", "both"), negative=("gg", "both"))
SIDES = index_sides(INDEX)
TINY = dict.fromkeys(POINTS, 1e-9)  # any positive skewness flags
HUGE = dict.fromkeys(POINTS, 1e9)  # nothing flags


def joined(
    n_messages,
    *,
    spike_at=None,
    texts=None,
    authors=("m:1", "m:2", "m:3"),
    split=Split.TEST,
    label=False,
    **changes,
):
    """A CONDA-like match and its cached record: zero log ratios but ``SPIKE`` at ``spike_at``.
    ``split`` and ``label`` apply to both, so ``facts`` accepts the pair."""
    texts = texts or [f"line {i}" for i in range(1, n_messages + 1)]
    conversation = make_conversation("20", split, texts, authors=authors, label=label)
    ratios = [0.0] * n_messages
    if spike_at is not None:
        ratios[spike_at - 1] = SPIKE
    record = CachedConversation(
        id="20",
        split=split,
        label=label,
        has_multiple_authors=len(set(authors[:n_messages])) > 1,
        first_suspicious=None,
        log_ratios=tuple(ratios),
    )
    return replace(record, **changes), conversation


MIDDLE_SLANG = SlangCount(slang=3, labelled=20)


def facts_of(record, conversation, slang=MIDDLE_SLANG, thresholds=TINY):
    return match_facts(record, conversation, slang, sides=SIDES, thresholds=thresholds)


def test_a_match_carries_its_slang_band_authors_length_and_overlap(with_sentinel):
    texts = ["gg"] * 11 + ["lure"]
    row = facts_of(*joined(12, texts=texts), slang=SlangCount(slang=3, labelled=12))
    assert row.id == "20"
    assert row.n_messages == 12
    assert row.slang is SlangBand.HIGH  # 3 / 12 = 25%
    assert row.authors is AuthorCount.THREE_OR_MORE
    assert row.band is LengthBand.MEDIUM
    assert row.overlap is Overlap.HARMFUL  # "lure" is on the harmful side only


@pytest.mark.parametrize(
    "flagged",
    [(True, False, True), (False, True, False), (True, False, False), (False, False, True)],
)
def test_a_match_is_flagged_at_each_points_own_threshold(with_sentinel, flagged):
    thresholds = {p: 1e-9 if f else 1e9 for p, f in zip(POINTS, flagged, strict=True)}
    row = facts_of(*joined(12, spike_at=12), thresholds=thresholds)
    assert row.flagged == dict(zip(POINTS, flagged, strict=True))


def test_a_ten_message_match_can_be_flagged(with_sentinel):
    """``FLAGGABLE_FROM`` is the first length skewness scores: the edge is inclusive."""
    row = facts_of(*joined(10, spike_at=10))
    assert all(row.flagged.values())


def test_a_flat_match_is_not_flagged_even_at_a_tiny_threshold(with_sentinel):
    """Skewness of all-zero log ratios is 0, below any positive threshold: the spike is what
    flags in the test above, not the threshold alone."""
    row = facts_of(*joined(12))
    assert not any(row.flagged.values())


def test_a_nine_message_match_cannot_be_flagged(with_sentinel):
    row = facts_of(*joined(9, spike_at=9))
    assert row.band is LengthBand.UNDER_FLOOR
    assert not any(row.flagged.values())


@pytest.mark.parametrize(
    ("n_messages", "authors"),
    [(6, ("m:1", "m:2", "m:3")), (5, ("m:1", "m:2", "m:3")), (12, ("m:1",)), (12, ("m:1", "m:2"))],
)
def test_the_flagged_slice_is_the_one_pan2012_reports(with_sentinel, n_messages, authors):
    """The derived slice agrees with ``facts``' (``evaluation.in_flagged_slice``) on its edges:
    six messages, and two authors."""
    record, conversation = joined(n_messages, authors=authors)
    row = facts_of(record, conversation)
    expected = facts(
        record, conversation, sides=SIDES, index_authors=frozenset(), thresholds=TINY
    ).in_flagged_slice
    assert row.in_flagged_slice is expected
    assert expected is (n_messages >= 6 and len(set(authors)) > 1)


def test_a_match_cleaning_left_empty_is_kept(with_sentinel):
    row = facts_of(*joined(0), slang=SlangCount(slang=0, labelled=0))
    assert (row.n_messages, row.band, row.authors) == (0, LengthBand.EMPTY, AuthorCount.NONE)
    assert row.slang is SlangBand.FEW_LABELS
    assert not any(row.flagged.values())


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param({"label": True}, id="positive"),
        pytest.param({"split": Split.VALIDATION}, id="validation"),
    ],
)
def test_only_a_harmless_test_match_is_accepted(with_sentinel, kind):
    """Record and conversation agree, so ``facts`` would take them: the refusal is
    ``match_facts``'s own."""
    with pytest.raises(ValueError, match="harmless test"):
        facts_of(*joined(12, **kind))


def test_a_record_that_does_not_match_its_match_is_refused(with_sentinel):
    record, conversation = joined(12)
    with pytest.raises(ValueError):
        facts_of(replace(record, log_ratios=record.log_ratios[:-1]), conversation)


# --- Counting ------------------------------------------------------------------------------------


def row(cid, n_messages, slang, authors, flagged=(False, False, False)):
    return MatchFacts(
        id=cid,
        n_messages=n_messages,
        slang=slang,
        authors=authors,
        overlap=Overlap.NONE,
        flagged=dict(zip(POINTS, flagged, strict=True)),
    )


ROWS = (
    # flagged at both 5% points, not at 1%: medium length, high slang, three or more authors
    row("1", 30, SlangBand.HIGH, AuthorCount.THREE_OR_MORE, (True, False, True)),
    # flagged at every point, long, low slang, two authors
    row("2", 60, SlangBand.LOW, AuthorCount.TWO, (True, True, True)),
    # exactly FLAGGABLE_FROM messages, unflagged, one author: outside the flagged slice
    row("3", 10, SlangBand.HIGH, AuthorCount.ONE),
    # one short of FLAGGABLE_FROM: not in 10+, but in the flagged slice (6+ messages, 3 authors)
    row("4", 9, SlangBand.HIGH, AuthorCount.THREE_OR_MORE),
    # empty after cleaning
    row("5", 0, SlangBand.FEW_LABELS, AuthorCount.NONE),
)


def cell(cells, point, scope, grouping, value="all"):
    (found,) = [
        c
        for c in cells
        if (c.point, c.scope, c.grouping, c.value) == (point, scope, grouping, value)
    ]
    return found.n, found.flagged


def test_the_totals_count_every_match_and_the_flaggable_ones_apart():
    cells = tabulate(ROWS)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.TOTAL) == (5, 2)
    assert cell(cells, CLIPPED_5, Scope.FLAGGABLE, Grouping.TOTAL) == (3, 2)  # 1, 2, 3
    assert cell(cells, CLIPPED_1, Scope.ALL, Grouping.TOTAL) == (5, 1)  # 2
    assert cell(cells, CLIPPED_1, Scope.FLAGGABLE, Grouping.TOTAL) == (3, 1)
    assert cell(cells, UNCLIPPED_5, Scope.ALL, Grouping.TOTAL) == (5, 2)  # 1, 2
    assert cell(cells, UNCLIPPED_5, Scope.FLAGGABLE, Grouping.TOTAL) == (3, 2)
    assert cell(cells, CLIPPED_5, Scope.FLAGGED_SLICE, Grouping.TOTAL) == (3, 2)  # 1, 2, 4
    assert cell(cells, CLIPPED_1, Scope.FLAGGED_SLICE, Grouping.TOTAL) == (3, 1)


def test_each_grouping_counts_its_own_values():
    cells = tabulate(ROWS)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.SLANG, "high") == (3, 1)  # 1, 3, 4
    assert cell(cells, CLIPPED_5, Scope.FLAGGABLE, Grouping.SLANG, "high") == (2, 1)  # 1, 3
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.SLANG, "low") == (1, 1)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.SLANG, "few-labels") == (1, 0)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.AUTHOR_COUNT, "3+") == (2, 1)  # 1, 4
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.AUTHOR_COUNT, "1") == (1, 0)
    assert cell(cells, CLIPPED_5, Scope.FLAGGED_SLICE, Grouping.AUTHOR_COUNT, "1") == (0, 0)
    assert cell(cells, CLIPPED_5, Scope.FLAGGED_SLICE, Grouping.BAND, "6-9") == (1, 0)
    assert cell(cells, CLIPPED_1, Scope.ALL, Grouping.AUTHOR_COUNT, "2") == (1, 1)
    assert cell(cells, CLIPPED_1, Scope.ALL, Grouping.AUTHOR_COUNT, "3+") == (2, 0)
    assert cell(cells, UNCLIPPED_5, Scope.ALL, Grouping.AUTHOR_COUNT, "3+") == (2, 1)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.BAND, "6-9") == (1, 0)
    assert cell(cells, CLIPPED_5, Scope.FLAGGABLE, Grouping.BAND, "6-9") == (0, 0)


def test_an_empty_group_is_still_a_cell():
    cells = tabulate(ROWS)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.SLANG, "middle") == (0, 0)
    assert cell(cells, CLIPPED_5, Scope.ALL, Grouping.BAND, "1-5") == (0, 0)


def test_there_is_one_cell_per_point_scope_grouping_and_value():
    cells = tabulate(ROWS)
    keys = [(c.point, c.scope, c.grouping, c.value) for c in cells]
    expected = {(p, s, g, v) for p in POINTS for s in Scope for g in Grouping for v in VALUES[g]}
    assert len(keys) == len(set(keys)) == len(expected)
    assert set(keys) == expected


def test_every_grouping_adds_up_to_its_scopes_total():
    cells = tabulate(ROWS)
    for point in POINTS:
        for scope in Scope:
            total = cell(cells, point, scope, Grouping.TOTAL)
            for grouping in (Grouping.SLANG, Grouping.AUTHOR_COUNT, Grouping.BAND):
                parts = [cell(cells, point, scope, grouping, v) for v in VALUES[grouping]]
                assert tuple(map(sum, zip(*parts, strict=True))) == total


def test_the_cells_do_not_depend_on_the_rows_order():
    assert tabulate(ROWS) == tabulate(ROWS[::-1])


def test_a_cells_rate_is_its_flagged_share():
    (high,) = [
        c
        for c in tabulate(ROWS)
        if (c.point, c.scope, c.grouping, c.value) == (CLIPPED_5, Scope.ALL, Grouping.SLANG, "high")
    ]
    assert (high.rate.k, high.rate.n) == (1, 3)


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param((), id="no-rows"),
        pytest.param((ROWS[0], replace(ROWS[1], id="1")), id="duplicate-id"),
        pytest.param((replace(ROWS[0], flagged={CLIPPED_5: True}),), id="missing-point"),
    ],
)
def test_counting_refuses_rows_it_cannot_count_honestly(rows):
    with pytest.raises(ValueError):
        tabulate(rows)


# --- Overlap with the index, counted for the cache's provenance --------------------------------


def test_distinct_texts_are_counted_once_by_side():
    matches = [
        make_conversation("1", Split.TEST, ["lure", "gg", "hello"]),
        make_conversation("2", Split.TEST, ["gg", "both", "lure"]),
    ]
    # Distinct: lure, gg, hello, both. Harmful only: lure. Benign side: gg, both.
    assert texts_on_index(matches, SIDES) == {
        "n_texts": 4,
        "n_texts_harmful_only": 1,
        "n_texts_benign": 2,
    }


def test_no_match_gives_zero_counts():
    assert texts_on_index([], SIDES) == {
        "n_texts": 0,
        "n_texts_harmful_only": 0,
        "n_texts_benign": 0,
    }


# --- The cache's provenance -----------------------------------------------------------------------

INDEX_RECORD = {
    "carve_out_salt": "grooming-eval/validation/v2",
    "carve_out_share": 0.2,
    "leakage_min_length": 6,
    "encoder_revision": "abc",
    "sentinel_commit": "def",
    "device": "cpu",
    "top_k": 5,
    "neg_to_pos_ratio": 10,
    "seed": 0,
    "n_harmful_texts": 2,
    "n_benign_texts": 2,
}
CARVE_OUT = CarveOutCounts(
    share=0.2,
    salt="grooming-eval/validation/v2",
    n_groups=(5, 2),
    n_validation_groups=(1, 1),
    n_index_side=(8, 2),
    n_validation=(2, 1),
    largest_group=(3, 1),
)
SOURCE = {"repository": "usydnlp/CONDA", "commit": "c0ffee", "sha256": {"CONDA_test.csv": "ab"}}
ON_INDEX = {"n_texts": 4, "n_texts_harmful_only": 1, "n_texts_benign": 2}


def provenance():
    return conda_cache_provenance(
        INDEX_RECORD,
        carve_out_counts=CARVE_OUT,
        source=SOURCE,
        on_index=ON_INDEX,
        pins={"torch": "2.0"},
    )


def test_the_provenance_names_the_index_and_conda_but_not_pan2012s_leakage():
    found = provenance()
    assert set(found) == set(INDEX_RECORD) | {"carve_out", "source", "on_index", "pins"}
    assert {k: found[k] for k in INDEX_RECORD} == INDEX_RECORD
    assert found["carve_out"] == asdict(CARVE_OUT)
    assert found["source"] == SOURCE
    assert found["on_index"] == ON_INDEX
    assert found["pins"] == {"torch": "2.0"}
    assert "leakage" not in found


@pytest.mark.parametrize("key", ["leakage", "dataset", "carve_out", "pins", "source"])
def test_an_index_record_carrying_a_cache_part_is_refused(key):
    """A PAN-2012 cache's whole provenance passed as the index record would carry its leakage
    counts and dataset tag into the CONDA cache."""
    with pytest.raises(ValueError, match=key):
        conda_cache_provenance(
            INDEX_RECORD | {key: {}},
            carve_out_counts=CARVE_OUT,
            source=SOURCE,
            on_index=ON_INDEX,
            pins={"torch": "2.0"},
        )


LEAKAGE = LeakageCounts(
    min_length=6,
    n_equal=(0, 0),
    n_containing=(0, 0),
    n_contained=(0, 0),
    n_short_equal=(0, 0),
    n_texts_shared_validation=0,
    n_texts_shared_test=0,
)


def a_sweep_meta(**changes):
    """The PAN-2012 sweep's meta, as ``sweep_meta`` builds it from a cache scored under
    ``INDEX_RECORD``, ``CARVE_OUT`` and the same pins."""
    pan = INDEX_RECORD | {
        "carve_out": asdict(CARVE_OUT),
        "leakage": asdict(LEAKAGE),
        "pins": {"torch": "2.0"},
        DATASET_KEY: "pan2012",
    }
    return sweep_meta(pan | changes, dataset="pan2012", extra={"environment": "envs/spike-b"})


def test_a_cache_scored_under_the_sweeps_index_and_scorer_is_accepted():
    check_cache(provenance(), sweep=a_sweep_meta(), source=SOURCE)


OTHER_CARVE_OUT = asdict(replace(CARVE_OUT, n_validation=(3, 1)))


def test_the_provenance_read_cache_yields_is_accepted(tmp_path):
    """``read_cache`` adds the dataset tag; ``check_cache`` must not count it as a setting."""
    path = tmp_path / "results" / "private" / "conda.jsonl.gz"
    write_cache([], path, provenance=provenance(), dataset="conda", root=tmp_path)
    expect = {k: INDEX_RECORD[k] for k in REQUIRED_PROVENANCE}
    with read_cache(path, expect=expect, dataset="conda") as (found, _records):
        check_cache(found, sweep=a_sweep_meta(), source=SOURCE)


def test_an_index_of_every_benign_text_is_accepted():
    """``neg_to_pos_ratio`` ``None`` is filed as ``"all"`` on both sides."""
    every = {"neg_to_pos_ratio": None}
    found = conda_cache_provenance(
        INDEX_RECORD | every,
        carve_out_counts=CARVE_OUT,
        source=SOURCE,
        on_index=ON_INDEX,
        pins={"torch": "2.0"},
    )
    check_cache(found, sweep=a_sweep_meta(**every), source=SOURCE)


@pytest.mark.parametrize(
    ("extra", "named"),
    [
        pytest.param({"new_option": 1}, "new_option", id="setting"),
        pytest.param({"pins": {"torch": "2.0", "numpy": "1"}}, "numpy", id="pin"),
    ],
)
def test_a_cache_recording_what_the_sweep_does_not_is_refused(extra, named):
    """A cache scored with an option the sweep never had is not the sweep's scorer."""
    with pytest.raises(ValueError, match=named):
        check_cache(provenance() | extra, sweep=a_sweep_meta(), source=SOURCE)


@pytest.mark.parametrize(
    ("found", "sweep", "source_now", "named"),
    [
        pytest.param({"top_k": 9}, {}, SOURCE, "top_k", id="setting"),
        pytest.param({"encoder_revision": "x"}, {}, SOURCE, "encoder_revision", id="pinned"),
        pytest.param({"pins": {"torch": "2.1"}}, {}, SOURCE, "torch", id="library-version"),
        pytest.param({}, {"carve_out": OTHER_CARVE_OUT}, SOURCE, "carve_out", id="carve-out"),
        pytest.param({}, {}, SOURCE | {"commit": "other"}, "source", id="conda-copy"),
    ],
)
def test_a_cache_from_another_index_scorer_or_copy_is_refused(found, sweep, source_now, named):
    with pytest.raises(ValueError, match=named):
        check_cache(provenance() | found, sweep=a_sweep_meta(**sweep), source=source_now)


def test_a_conda_cache_round_trips_and_is_refused_as_pan2012(tmp_path):
    path = tmp_path / "results" / "private" / "conda.jsonl.gz"
    record = CachedConversation(
        id="20",
        split=Split.TEST,
        label=False,
        has_multiple_authors=True,
        first_suspicious=None,
        log_ratios=(0.5, -0.2),
    )
    write_cache([record], path, provenance=provenance(), dataset="conda", root=tmp_path)
    expect = {k: INDEX_RECORD[k] for k in REQUIRED_PROVENANCE}
    with read_cache(path, expect=expect, dataset="conda") as (found, records):
        assert found["source"] == SOURCE
        assert list(records) == [record]
    with (
        pytest.raises(ValueError, match="conda"),
        read_cache(path, expect=expect, dataset="pan2012"),
    ):
        pass


# --- CONDA's source -------------------------------------------------------------------------------


def test_the_recorded_digests_cover_exactly_the_files_the_loader_reads():
    assert set(SHA256) == set(FILES)


@pytest.fixture
def copy(tmp_path, monkeypatch):
    """Three small files, with ``SHA256`` patched to their digests."""
    digests = {}
    for name in FILES:
        content = f"{name} content\n".encode()
        (tmp_path / name).write_bytes(content)
        digests[name] = hashlib.sha256(content).hexdigest()
    monkeypatch.setattr("grooming_eval.data.conda.SHA256", digests)
    return tmp_path, digests


def test_the_source_records_the_commit_and_each_files_digest(copy):
    root, digests = copy
    found = source(root)
    assert found["repository"] == "usydnlp/CONDA"
    assert found["commit"] == "3fb90675f881079c85c1de1f25df1bf8d521194f"
    assert found["sha256"] == digests


def test_a_copy_that_differs_from_the_recorded_one_is_refused_by_name(copy):
    root, _ = copy
    (root / "CONDA_valid.csv").write_bytes(b"changed\n")
    (root / "CONDA_test.csv").write_bytes(b"changed\n")
    with pytest.raises(ValueError, match="CONDA_valid.csv") as refused:
        source(root)
    assert "CONDA_test.csv" in str(refused.value)
    assert "CONDA_train.csv" not in str(refused.value)


def test_a_missing_file_is_refused(copy):
    root, _ = copy
    (root / "CONDA_test.csv").unlink()
    with pytest.raises(FileNotFoundError):
        source(root)


# --- The committed file ---------------------------------------------------------------------------

THRESHOLDS = {CLIPPED_5: 0.4, CLIPPED_1: 0.9, UNCLIPPED_5: 0.5}


def meta(thresholds=THRESHOLDS):
    return false_flags_meta(
        source=SOURCE,
        sweep_sha256="01",
        cache_sha256="02",
        thresholds=thresholds,
        environment="envs/spike-b/.venv",
    )


def test_the_meta_records_every_required_key_and_each_points_threshold():
    assert set(meta()) >= REQUIRED_META
    assert (meta()["source"], meta()["sweep_sha256"], meta()["cache_sha256"]) == (
        SOURCE,
        "01",
        "02",
    )
    assert meta()["points"][CLIPPED_1] == {
        "configuration": {"detector": "sentinel", "score": "clipped", "aggregator": "skewness"},
        "max_fpr": 0.01,
        "threshold": 0.9,
    }
    assert meta()["points"][UNCLIPPED_5]["threshold"] == 0.5
    assert meta()["slang_bands"] == {"low_below": 0.1, "high_from": 0.2, "min_labelled": 10}
    assert meta()["flaggable_from"] == 10


@pytest.mark.parametrize(
    "thresholds",
    [
        pytest.param({CLIPPED_5: 0.4, CLIPPED_1: 0.9}, id="missing"),
        pytest.param(THRESHOLDS | {"clipped-top3_mean@0.05": 0.1}, id="extra"),
    ],
)
def test_the_meta_refuses_thresholds_that_do_not_name_exactly_the_points(thresholds):
    with pytest.raises(ValueError):
        meta(thresholds)


@pytest.mark.parametrize("key", sorted(REQUIRED_META))
def test_a_document_without_a_required_meta_key_is_refused(key):
    partial = {k: v for k, v in meta().items() if k != key}
    with pytest.raises(ValueError, match=key):
        false_flags_document(meta=partial, cells=tabulate(ROWS))


def test_a_cell_with_a_value_outside_its_grouping_is_refused():
    cells = list(tabulate(ROWS))
    cells[1] = replace(cells[1], value="a-conversation-id")
    with pytest.raises(ValueError):
        false_flags_document(meta=meta(), cells=cells)


def test_the_document_passes_the_aggregate_check_and_names_its_kind():
    document = false_flags_document(meta=meta(), cells=tabulate(ROWS))
    check_aggregate(document)
    assert (document["kind"], document["schema"]) == (KIND, SCHEMA)


def test_the_file_round_trips(tmp_path):
    path = tmp_path / "results" / FILE
    cells = tabulate(ROWS)
    write_false_flags(false_flags_document(meta=meta(), cells=cells), path, root=tmp_path)
    found = read_false_flags(path)
    assert found.meta == meta()
    assert found.cells == cells
    first = found.cells[0]
    assert (type(first.scope), type(first.grouping)) == (Scope, Grouping)
    rate = found.rate(CLIPPED_5, Scope.FLAGGABLE, Grouping.SLANG, SlangBand.HIGH)
    assert (rate.k, rate.n) == (1, 2)
    total = found.rate(CLIPPED_5, Scope.ALL, Grouping.TOTAL)
    assert (total.k, total.n) == (2, 5)


def test_a_cell_the_file_does_not_hold_is_a_lookup_error(tmp_path):
    path = tmp_path / "results" / FILE
    write_false_flags(false_flags_document(meta=meta(), cells=tabulate(ROWS)), path, root=tmp_path)
    with pytest.raises(LookupError):
        read_false_flags(path).rate(CLIPPED_5, Scope.ALL, Grouping.SLANG, "unknown")


def written(tmp_path, change=lambda document: None):
    """The file as written, then changed by hand in its JSON."""
    path = tmp_path / "results" / FILE
    write_false_flags(false_flags_document(meta=meta(), cells=tabulate(ROWS)), path, root=tmp_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_a_file_edited_to_hold_a_value_outside_its_grouping_is_refused(tmp_path):
    def edit(document):
        document["cells"][1]["value"] = "a-conversation-id"

    with pytest.raises(ValueError):
        read_false_flags(written(tmp_path, edit))


def test_a_file_whose_meta_lost_a_required_key_is_refused(tmp_path):
    with pytest.raises(ValueError, match="sweep_sha256"):
        read_false_flags(written(tmp_path, lambda d: d["meta"].pop("sweep_sha256")))


def test_a_cell_held_twice_is_a_lookup_error(tmp_path):
    found = read_false_flags(written(tmp_path))
    twice = FalseFlagsFile(meta=found.meta, cells=(*found.cells, found.cells[0]))
    first = found.cells[0]
    with pytest.raises(LookupError):
        twice.rate(first.point, first.scope, first.grouping, first.value)


@pytest.mark.parametrize(
    "header", [{"kind": "sentinel-breakdown"}, {"schema": SCHEMA + 1}, {"kind": None}]
)
def test_another_kind_or_schema_is_refused(tmp_path, header):
    path = tmp_path / FILE
    document = false_flags_document(meta=meta(), cells=tabulate(ROWS)) | header
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError):
        read_false_flags(path)


@pytest.mark.parametrize("private", ["results/private", "artifacts"])
def test_the_file_refuses_a_private_path_and_writes_nothing(tmp_path, private):
    path = tmp_path / private / FILE
    with pytest.raises(ValueError, match="false-flag"):
        write_false_flags(false_flags_document(meta=meta(), cells=()), path, root=tmp_path)
    assert not path.exists()


def test_the_file_refuses_a_conversation_id_in_its_meta(tmp_path):
    path = tmp_path / "results" / FILE
    bad = meta() | {"conversation_id": "20"}
    with pytest.raises(ValueError):
        write_false_flags(false_flags_document(meta=bad, cells=()), path, root=tmp_path)
    assert not path.exists()


def test_importing_the_module_loads_neither_sentinel_nor_torch():
    """The page and the report read the committed file in the root environment."""
    import subprocess
    import sys

    code = (
        "import sys, grooming_eval.sentinel_conda; "
        "print(any(m in sys.modules for m in ('sentinel', 'torch')))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
