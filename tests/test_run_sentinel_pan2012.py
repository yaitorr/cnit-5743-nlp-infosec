"""The TASK-11 run script end to end, on a synthetic corpus in PAN-2012's layout.

Predators write a few cooking sentences among their victims' weather, and every other chat is
weather, so any working encoder separates them: the numbers can be checked per configuration, not
only for shape. The corpus also plants one chat of each kind the run must handle (a leaked copy of
a test chat, a sentence repeated across splits, empty chats). Needs Sentinel and the pinned
encoder: skipped without them (environment A and B run it, ``scripts/test_envs.py``).
"""

import contextlib
import gzip
import hashlib
import io
import json
import math
import shutil
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import pytest
import sentinel_env
from d1_world import held_lock, write_run
from d1_world import record as d1_record
from d1_world import run_dir as d1_run_dir
from synthetic_pan2012 import Corpus, RawConversation, write_corpus

from grooming_eval import d1_results
from grooming_eval.d1_run import Status, combine_records
from grooming_eval.data import Split, eval_subset
from grooming_eval.data.eval_subset import Group
from grooming_eval.data.validation import SALT
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    GRID,
    Slice,
    in_flagged_slice,
    read_sweep,
    write_sweep,
)
from grooming_eval.sentinel_run import (
    CLIP_CUT_OFF,
    INDEX_RECORD,
    NEAR_TOLERANCE_MULTIPLE,
    CachedConversation,
    build_index,
    configurations,
    fastest_device,
    index_settings,
    load_index,
    noise_floor,
    read_cache,
    scored,
    texts_sha256,
)
from grooming_eval.sentinel_subset import subset_order
from grooming_eval.subset_check import check_from_document
from grooming_eval.synthetic_topics import COOKING, WEATHER
from scripts import load_script

N_TRAIN_NEGATIVES = 260  # a fifth go to validation: enough that thresholds differ by max_fpr
# Two planted train chats, named so the carve-out's hash keeps them on the index side (the first
# test checks it): a copy of a test chat, and a chat sharing one sentence with a test chat.
LEAKED = "syn-leaked"
CARRIER = "syn-carrier-d"
SHARED = f"{WEATHER[0]} (shared)"


def syn(name):
    """Ids and authors carry a prefix no field name has, so a match in the sweep is a real leak."""
    return f"syn-{name}"


def weather(cid, authors, n=12):
    """``n`` unique weather messages alternating between ``authors``."""
    return [(syn(authors[i % len(authors)]), f"{WEATHER[i % 12]} ({cid} {i})") for i in range(n)]


def grooming(cid, predator, victim):
    """12 messages: the victim's weather, with the predator's cooking at three of them. Clipped,
    that is three positive scores among nine zeros, a right skew Sentinel's default detects."""
    messages = weather(cid, (victim,))
    for i in (3, 6, 9):
        messages[i] = (syn(predator), f"{COOKING[i]} ({cid} {i})")
    return RawConversation(syn(cid), messages)


def corpus():
    test_negatives = [
        RawConversation(syn(f"sn{k}"), weather(f"sn{k}", (f"d{k}", f"e{k}"))) for k in range(20)
    ]
    test_negatives[1].messages[5] = (syn("d1"), SHARED)
    train = [grooming(f"tp{k}", f"p{k}", f"v{k}") for k in range(10)]
    train += [
        RawConversation(syn(f"tn{k}"), weather(f"tn{k}", (f"a{k}", f"b{k}")))
        for k in range(N_TRAIN_NEGATIVES)
    ]
    train += [RawConversation(syn(f"ts{k}"), weather(f"ts{k}", (f"c{k}",), n=3)) for k in range(5)]
    train += [
        RawConversation(LEAKED, [(syn("l1"), text) for _, text in test_negatives[0].messages]),
        RawConversation(CARRIER, [*weather("carrier-d", ("g1", "g2")), (syn("g1"), SHARED)]),
        RawConversation(syn("train-empty"), [(syn("h1"), ""), (syn("h2"), " ")]),
    ]
    test = [grooming(f"sp{k}", f"q{k}", f"w{k}") for k in range(6)]
    test += test_negatives
    test += [RawConversation(syn(f"ss{k}"), weather(f"ss{k}", (f"f{k}",), n=3)) for k in range(4)]
    test += [RawConversation(syn("test-empty"), [(syn("i1"), "  ")])]
    return Corpus(
        train=train,
        test=test,
        train_predators={syn(f"p{k}") for k in range(10)},
        test_predators={syn(f"q{k}") for k in range(6)},
        problem2={syn("sp0"): {4, 7}},  # the predator's first two lines (index 3 and 6, 0-based)
    )


CORPUS = corpus()
TRAIN_IDS = {c.id for c in CORPUS.train}
TEST_IDS = {c.id for c in CORPUS.test}
EMPTY = {syn("train-empty"), syn("test-empty")}  # only blank lines, which the loader drops


@pytest.fixture(scope="module")
def script():
    sentinel_env.index_class()
    sentinel_env.pinned_encoder()
    return load_script("run_sentinel_pan2012")


def step_options(paths, step):
    """The options each step takes (``main`` refuses any other)."""
    data = ["--data", str(paths["data"]), "--index-dir", str(paths["index_dir"])]
    cache = ["--cache", str(paths["cache"])]
    return {
        "index": data,
        "probe": data,
        "score": [*data, *cache],
        "sweep": [*cache, "--output", str(paths["output"])],
    }[step]


@pytest.fixture(scope="module")
def run(script, tmp_path_factory):
    """Every step once, in order, into a temporary checkout."""
    root = tmp_path_factory.mktemp("checkout")
    paths = {
        "data": write_corpus(root / "data", CORPUS),
        "index_dir": root / "artifacts" / "sentinel" / "pan2012",
        "cache": root / "results" / "private" / "cache.jsonl.gz",
        "output": root / "results" / "sweep.json",
    }
    for step in ("index", "probe", "score", "sweep"):
        assert script.main([step, *step_options(paths, step)], root=root) == 0
    return root, paths


@pytest.fixture(scope="module")
def sweep(run):
    return read_sweep(run[1]["output"])


@pytest.fixture(scope="module")
def cache(run, script):
    with read_cache(run[1]["cache"], expect=script.settings(), dataset="pan2012") as (
        provenance,
        records,
    ):
        return provenance, list(records)


@pytest.fixture(scope="module")
def prepared(run, script):
    return script.prepare(run[1]["data"])


def rows(sweep, score, aggregator, slice_=Slice.FULL):
    return [
        r
        for r in sweep.rows
        if (r.configuration.score, r.configuration.aggregator, r.slice)
        == (score, aggregator, slice_)
    ]


# --- What the data steps did -------------------------------------------------------------------


def test_the_leaked_copy_is_dropped_and_the_shared_sentence_counted(sweep, cache, prepared):
    _, records = cache
    # The names were picked so both stay on the index side; if the carve-out changes, say so first.
    assert {LEAKED, CARRIER}.isdisjoint(r.id for r in records), "pick new names for the plants"
    leaked_texts = {text for c in CORPUS.train if c.id == LEAKED for _, text in c.messages}
    assert leaked_texts and leaked_texts.isdisjoint(prepared.index.texts.negative)
    assert SHARED in prepared.index.texts.negative  # verbatim overlap is counted, not removed
    leakage = sweep.meta.leakage
    assert leakage.n_equal == (1, 0)
    assert (leakage.n_containing, leakage.n_contained) == ((0, 0), (0, 0))
    assert leakage.n_texts_shared_test == 1  # SHARED, in the carrier; the leaked copy is gone
    assert leakage.n_texts_shared_validation == 0


def test_each_held_out_chat_is_cached_once_under_its_own_split(cache, prepared):
    _, records = cache
    ids = [r.id for r in records]
    assert len(ids) == len(set(ids))
    validation = {r.id for r in records if r.split is Split.VALIDATION}
    test = {r.id for r in records if r.split is Split.TEST}
    assert validation == {c.id for c in prepared.split.validation}
    assert validation <= TRAIN_IDS
    assert test == TEST_IDS  # every test chat, the empty one included
    lengths = {c.id: 0 if c.id in EMPTY else len(c.messages) for c in CORPUS.train + CORPUS.test}
    assert all(len(r.log_ratios) == lengths[r.id] for r in records)


def test_the_first_suspicious_message_reaches_the_cache(cache):
    _, records = cache
    assert {r.id: r.first_suspicious for r in records if r.first_suspicious is not None} == {
        syn("sp0"): 4
    }


def index_side_texts(validation_ids):
    """Each side's texts as decision-71 picks them, worked out from the corpus by hand: harmful,
    the predators' lines in index-side grooming chats; benign, every line of index-side negatives
    but the leaked copy. Corpus order; every text in the corpus is unique bar SHARED."""
    harmful, benign = [], []
    for chat in CORPUS.train:
        if chat.id in validation_ids or chat.id in EMPTY | {LEAKED}:
            continue
        if chat.id.startswith(syn("tp")):
            harmful += [text for author, text in chat.messages if author in CORPUS.train_predators]
        else:
            benign += [text for _, text in chat.messages]
    return harmful, benign


def test_the_index_records_what_it_was_built_from(run, script, cache):
    _, paths = run
    _, records = cache
    harmful, benign = index_side_texts({r.id for r in records if r.split is Split.VALIDATION})
    recorded = json.loads((paths["index_dir"] / INDEX_RECORD).read_text(encoding="utf-8"))
    assert recorded == script.settings() | {
        "n_harmful_texts": len(harmful),
        "n_benign_texts": len(benign),
        "harmful_texts_sha256": texts_sha256(harmful),
        "benign_texts_sha256": texts_sha256(benign),
    }
    assert recorded["device"] == fastest_device()


def test_batched_and_one_by_one_scores_agree_within_the_noise_floor(run, script, prepared):
    _, paths = run
    index = load_index(
        paths["index_dir"], expect=index_settings(script.settings(), prepared.index.texts)
    )
    floor = noise_floor(json.loads(script.NOISE_FLOOR.read_text("utf-8")), script.settings())
    result = script.probe(prepared, index)
    assert result.max_difference <= NEAR_TOLERANCE_MULTIPLE * floor
    assert result.seconds_per_conversation > 0 and result.seconds_per_text > 0


# --- The committed sweep -----------------------------------------------------------------------


def test_the_sweep_has_every_grid_cell_for_every_configuration(sweep):
    assert sweep.grid == GRID
    n_configurations = len(configurations())
    assert len(sweep.rows) == n_configurations * len(GRID.max_fprs) * len(GRID.p_anchors) * len(
        GRID.slices
    )
    assert len(sweep.curves) == n_configurations * len(GRID.max_fprs) * len(GRID.slices)
    assert {r.configuration for r in sweep.rows} == {s.configuration for s in configurations()}
    assert all(c.messages_seen == tuple(range(1, 151)) for c in sweep.curves)


def test_the_meta_records_the_run_settings_by_name(sweep, cache, script):
    provenance, records = cache
    floor = noise_floor(json.loads(script.NOISE_FLOOR.read_text("utf-8")), provenance)
    assert sweep.meta.settings == {
        "carve_out_salt": SALT,
        "carve_out_share": 0.2,
        "leakage_min_length": 6,
        "device": fastest_device(),
        "top_k": 5,
        "neg_to_pos_ratio": "all",
        "seed": 0,
        "n_harmful_texts": provenance["n_harmful_texts"],
        "n_benign_texts": provenance["n_benign_texts"],
        "harmful_texts_sha256": provenance["harmful_texts_sha256"],
        "benign_texts_sha256": provenance["benign_texts_sha256"],
        "noise_floor": floor,
        "clip_cut_off": 0.1,
        "n_validation_records": sum(r.split is Split.VALIDATION for r in records),
        "n_test_records": len(TEST_IDS),
    }
    assert sweep.meta.pins["encoder_revision"] == script.fetch_encoder.REVISION
    assert {r.near_tolerance for r in sweep.rows} == {NEAR_TOLERANCE_MULTIPLE * floor}


def test_thresholds_come_from_every_validation_negative_and_only_those(sweep):
    n_validation_negatives = sweep.meta.carve_out.n_validation[0]
    assert n_validation_negatives >= 50
    assert {r.selection_n_negatives for r in sweep.rows} == {n_validation_negatives}
    assert all(r.selection_n_flagged <= r.max_fpr * r.selection_n_negatives for r in sweep.rows)


def test_no_negative_log_ratio_sits_near_the_cut_off(cache, sweep):
    """The premise of the near count below: were one there, it would count as near."""
    _, records = cache
    tolerance = sweep.rows[0].near_tolerance
    assert not any(
        abs(x - CLIP_CUT_OFF) <= tolerance for r in records if not r.label for x in r.log_ratios
    )


@pytest.mark.parametrize("aggregator", ["skewness", "top3_mean"])
@pytest.mark.parametrize("slice_", list(Slice))
def test_clipped_scores_find_every_predator_and_flag_no_negative(sweep, aggregator, slice_):
    """Clipped, every weather message scores 0, so no negative is ever flagged at any target
    rate, and the cooking lines put every grooming chat above the threshold. The negatives all
    tie at 0, just under the threshold, yet none is near it: no weather log ratio sits near the
    cut-off, so no noise could flip one (decision-97)."""
    cells = rows(sweep, "clipped", aggregator, slice_)
    assert len(cells) == len(GRID.max_fprs) * len(GRID.p_anchors)
    for row in cells:
        assert (row.recall, row.fp, row.selection_n_flagged) == (1.0, 0, 0), row
        assert row.threshold > 0
        assert row.n_near_negatives == 0, row


def test_each_configuration_judges_near_by_its_own_scores_jump(script):
    """Clipped: the transform and its near test share one cut-off, so a log ratio right at it
    scores itself and is near, one just under scores 0, and a conversation of zeros is never near.
    Unclipped: the highest score alone decides, so the tie at 0 is near."""
    below = math.nextafter(CLIP_CUT_OFF, 0.0)
    zeros = CachedConversation(
        id="zeros",
        split=Split.TEST,
        label=False,
        has_multiple_authors=True,
        first_suspicious=None,
        log_ratios=(-1.0,),
    )
    at_cut = replace(zeros, id="at-cut", log_ratios=(CLIP_CUT_OFF,))
    just_above_zero = math.nextafter(0.0, 1.0)
    for setting in configurations():
        near = setting.near([zeros, at_cut], cap=None).build(1e-6)
        clipped = setting.configuration.score == "clipped"
        assert near(scored(zeros, setting), just_above_zero) is not clipped, setting
        if clipped:
            assert setting.transform([CLIP_CUT_OFF, below]) == [CLIP_CUT_OFF, 0.0]
            assert near(scored(at_cut, setting), 100.0) is True


def test_each_row_names_its_configurations_near_rule(sweep):
    expected = {"clipped": "clipped_cut_off:0.1", "unclipped": "highest_score"}
    assert {(r.configuration.score, r.near_rule) for r in sweep.rows} == set(expected.items())


def test_unclipped_thresholds_follow_the_target_rate(sweep):
    """Unclipped, weather log ratios spread, and so do the negatives' skewness maxima: each target
    rate picks its own threshold, a lower rate a higher one. (Unclipped top3_mean cannot show this:
    Sentinel's ``top_k_mean`` averages only positive scores, so every negative is 0 there.) A swap
    of clipped and unclipped would fail here, where clipped negatives all tie."""
    by_rate = {r.max_fpr: r for r in rows(sweep, "unclipped", "skewness")}
    ordered = [by_rate[f].threshold for f in sorted(GRID.max_fprs)]
    assert ordered == sorted(ordered, reverse=True)
    assert len(set(ordered)) == len(ordered)
    assert [by_rate[f].selection_n_flagged for f in sorted(GRID.max_fprs)] == [
        int(f * by_rate[f].selection_n_negatives) for f in sorted(GRID.max_fprs)
    ]


def test_the_committed_sweep_names_no_conversation_author_or_text(run):
    _, paths = run
    text = paths["output"].read_text(encoding="utf-8")
    assert "syn-" not in text  # every synthetic id and author carries it
    assert not any(sentence in text for sentence in [*COOKING, *WEATHER])


# --- Refusals ----------------------------------------------------------------------------------


@pytest.mark.parametrize("key", ["top_k", "n_benign_texts", "benign_texts_sha256"])
def test_an_index_recorded_under_other_settings_is_refused(run, script, tmp_path, key):
    _, paths = run
    copy = tmp_path / "artifacts" / "index"  # a copy: the module's index stays untouched
    shutil.copytree(paths["index_dir"], copy)
    record = copy / "run.json"
    recorded = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps(recorded | {key: 1}), encoding="utf-8")
    options = ["--data", str(paths["data"]), "--index-dir", str(copy)]
    options += ["--cache", str(tmp_path / "results" / "private" / "c.jsonl.gz")]
    with pytest.raises(ValueError, match=key):
        script.main(["score", *options], root=tmp_path)


def test_an_index_without_its_record_is_refused(run, script, tmp_path):
    _, paths = run
    copy = tmp_path / "artifacts" / "index"
    shutil.copytree(paths["index_dir"], copy)
    (copy / INDEX_RECORD).unlink()
    with pytest.raises(ValueError, match=f"no {INDEX_RECORD}"):
        script.main(["probe", "--data", str(paths["data"]), "--index-dir", str(copy)])


def test_a_rebuild_that_fails_leaves_no_record_behind(run, script, prepared, tmp_path):
    """The old record goes before anything else, so a half-written index is never loaded."""
    _, paths = run
    copy = tmp_path / "artifacts" / "index"
    shutil.copytree(paths["index_dir"], copy)
    outside = tmp_path / "encoder"  # not under the repo root: refused after the record is gone
    with pytest.raises(ValueError):
        build_index(
            prepared.index.texts, copy, encoder=outside, settings=script.settings(), root=tmp_path
        )
    assert not (copy / INDEX_RECORD).exists()


def test_a_cache_scored_under_other_settings_is_refused(run, script, tmp_path):
    _, paths = run
    copy = tmp_path / "cache.jsonl.gz"
    with gzip.open(paths["cache"], "rt", encoding="utf-8") as source:
        header, *lines = source.readlines()
    header = json.loads(header)
    header["provenance"]["top_k"] = 3
    with gzip.open(copy, "wt", encoding="utf-8") as target:
        target.writelines([json.dumps(header) + "\n", *lines])
    output = tmp_path / "sweep.json"
    with pytest.raises(ValueError, match="top_k"):
        script.main(["sweep", "--cache", str(copy), "--output", str(output)])
    assert not output.exists()


def test_the_index_is_only_written_to_a_private_directory(run, script, tmp_path):
    root, paths = run
    options = ["--data", str(paths["data"]), "--index-dir", str(tmp_path / "index")]
    with pytest.raises(ValueError, match="private"):
        script.main(["index", *options], root=root)


# --- TASK-39's steps on the same checkout (decisions 128, 134 and 151) --------------------------
# d1's run is written straight to a run folder (d1_world): stopped short of every positive as the
# real one was, with one test negative d1 could not read and one validation negative it failed on.
# Targets shrink so the synthetic corpus can fill them, and the stop time is moved into the past so
# the run counts as stopped whatever the machine's clock says. Everything else is the script's own
# code, through ``main``. The patches hold from ``subset_run``'s first use to the module's end, so
# these tests come last.

SMALL_TARGETS = MappingProxyType(
    {Group.TEST_POSITIVES: None, Group.TEST_NEGATIVES: 12, Group.VALIDATION_NEGATIVES: 20}
)
LONG_AGO = datetime(2000, 1, 1, tzinfo=UTC)
GROUP_OF = {
    (Split.TEST, True): Group.TEST_POSITIVES,
    (Split.TEST, False): Group.TEST_NEGATIVES,
    (Split.VALIDATION, False): Group.VALIDATION_NEGATIVES,
}
NEG, VAL = Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES


def counts_of(records):
    """The counts file TASK-35 would write for these records: each group's population, whole and
    in the flagged slice (by the sweep's own rule)."""
    groups = {g.value: {"full": 0, "flagged": 0} for g in Group}
    for r in records:
        if (group := GROUP_OF.get((r.split, r.label))) is not None:
            groups[group.value]["full"] += 1
            scored_ = SimpleNamespace(
                scores=r.log_ratios, has_multiple_authors=r.has_multiple_authors
            )
            groups[group.value]["flagged"] += in_flagged_slice(scored_)
    return {
        "subset_version": eval_subset.SUBSET_VERSION,
        "prefix_cap": eval_subset.PREFIX_CAP,
        "floor": eval_subset.FLOOR,
        "groups": {
            g: {"population": {s: {"conversations": n} for s, n in c.items()}}
            for g, c in groups.items()
        },
    }


def subset_options(paths, step):
    common = [
        "--cache", str(paths["cache"]),
        "--full", str(paths["output"]),
        "--d1-run", str(paths["d1_run"]),
        "--eval-counts", str(paths["counts"]),
        "--check-sample-sweep", str(paths["check_sample_sweep"]),
        "--check-sample", str(paths["check_sample"]),
    ]  # fmt: skip
    if step == "check-sample":
        return common
    return [
        *common,
        "--check-cap-sweep", str(paths["check_cap_sweep"]),
        "--comparison-sweep", str(paths["comparison_sweep"]),
        "--subset-check", str(paths["subset_check"]),
        "--d1-cache", str(paths["d1_cache"]),
    ]  # fmt: skip


def outputs_in(folder):
    """Every output path of both steps, in ``folder``."""
    names = ("check_sample_sweep", "check_sample", "check_cap_sweep", "comparison_sweep")
    return {name: folder / f"{name}.json" for name in (*names, "subset_check")}


@pytest.fixture(scope="module")
def subset_run(run, cache, script):
    """Step 1 on the stopped run, then d1's combined cache as the gate would write it, then steps
    2 and 3. Returns the paths, the realized order, the left-out ids and what both steps printed."""
    root, paths = run
    _, records = cache
    results = root / "results"
    paths = (
        paths
        | outputs_in(results)
        | {
            "d1_run": d1_run_dir(root),
            "counts": results / "counts.json",
            "d1_cache": results / "private" / "combined.jsonl.gz",
        }
    )
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(eval_subset, "TARGETS", SMALL_TARGETS)
        patch.setattr(d1_results, "STOP_AT", LONG_AGO)
        paths["counts"].write_text(json.dumps(counts_of(records)), encoding="utf-8")
        order = subset_order(records)
        realized = order[: len(order) * 3 // 4]  # stopped short, as the real run did
        unreadable = next(cid for g, cid in realized if g is NEG)
        failed = next(cid for g, cid in realized if g is VAL)
        status = {unreadable: Status.UNREADABLE, failed: Status.FAILED}
        saved = [
            d1_record(cid, g, status=status.get(cid, Status.SCORED), attempts=1 + (cid == failed))
            for g, cid in realized
        ]
        expect = write_run(paths["d1_run"], saved, order, root=root)
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), contextlib.redirect_stdout(printed):
            assert (
                script.main(["check-sample", *subset_options(paths, "check-sample")], root=root)
                == 0
            )
            combine_records(paths["d1_run"], paths["d1_cache"], order, expect=expect, root=root)
            assert script.main(["subset", *subset_options(paths, "subset")], root=root) == 0
        yield paths, realized, {"unreadable": unreadable, "failed": failed}, printed.getvalue()


@pytest.fixture
def subset_patched(subset_run, monkeypatch):
    """The module's patches again, for a test that runs a step itself."""
    monkeypatch.setattr(eval_subset, "TARGETS", SMALL_TARGETS)
    monkeypatch.setattr(d1_results, "STOP_AT", LONG_AGO)
    return subset_run


def check_at(path):
    return check_from_document(json.loads(path.read_text(encoding="utf-8")))


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def no_inputs_read(script, monkeypatch):
    """Make reaching Sentinel's cache, which comes before any sweep, fail loudly."""

    def reached(*_):
        raise AssertionError("the step went on to read the cache and sweep")

    monkeypatch.setattr(script, "cached_sweep_inputs", reached)


def test_step_1_keeps_what_d1_could_not_read_and_passes_short_of_the_positives(subset_run):
    paths, realized, _, _ = subset_run
    sample = read_sweep(paths["check_sample_sweep"])
    assert sample.evaluation == CHECK_SAMPLE
    groups = sample.sampling.groups
    assert sum(c.realized for c in groups.values()) == len(realized)
    assert all((c.unreadable, c.failed) == (0, 0) for c in groups.values())  # decision-116
    positives = groups[Group.TEST_POSITIVES]
    assert positives.realized < positives.population  # so recall is judged on intervals
    check = check_at(paths["check_sample"])
    assert check.passed
    assert check.family == 2 * sum(p.reported for p in check.points)  # two tests a cell
    assert check.inputs.sample_sha256 == sha256_of(paths["check_sample_sweep"])
    assert check.inputs.full_sha256 == sha256_of(paths["output"])


def test_steps_2_and_3_leave_out_what_d1_could_not_read_or_failed_on(subset_run):
    paths, realized, _, _ = subset_run
    capped, comparison = read_sweep(paths["check_cap_sweep"]), read_sweep(paths["comparison_sweep"])
    assert (capped.evaluation, comparison.evaluation) == (CHECK_CAP, COMPARISON)
    assert capped.sampling == comparison.sampling  # one sampling, so one left-out list
    whole = check_at(paths["subset_check"])
    assert whole.excluded[NEG] == (1, 0) and whole.excluded[VAL] == (0, 1)
    # The unreadable negative leaves the test rows, not only the counts...
    for change in whole.cap_change:
        if change.slice is Slice.FULL:
            assert change.n_negatives_after == change.n_negatives_before - 1
            assert change.n_positives_after == change.n_positives_before
    # ...and the failed one leaves the validation negatives step 3's thresholds come from.
    kept_validation = sum(g is VAL for g, _ in realized) - 1
    assert {r.selection_n_negatives for r in comparison.rows} == {kept_validation}
    assert whole.sample.inputs.capped_sha256 == sha256_of(paths["check_cap_sweep"])
    assert whole.sample.inputs.comparison_sha256 == sha256_of(paths["comparison_sweep"])


def test_nothing_written_or_printed_names_a_conversation_or_author(subset_run):
    paths, _, _, printed = subset_run
    for name in outputs_in(Path()):
        assert "syn-" not in paths[name].read_text(encoding="utf-8"), name
    assert "syn-" not in printed


def test_a_provisional_step_1_on_a_live_run_writes_nothing(subset_patched, script, run, tmp_path):
    paths, _, _, _ = subset_patched
    options = subset_options(paths | outputs_in(tmp_path), "check-sample")
    with held_lock(paths["d1_run"]):
        assert script.main(["check-sample", *options, "--provisional"], root=run[0]) == 0
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("how", ["lock held", "before the stop time"])
def test_step_1_refuses_a_run_that_has_not_stopped(
    subset_patched, script, run, tmp_path, monkeypatch, how
):
    paths, _, _, _ = subset_patched
    options = subset_options(paths | outputs_in(tmp_path), "check-sample")
    with contextlib.ExitStack() as stack:
        if how == "lock held":
            stack.enter_context(held_lock(paths["d1_run"]))
        else:  # no lock, but not every id saved and the clock not yet at the stop time
            monkeypatch.setattr(d1_results, "STOP_AT", datetime(9999, 1, 1, tzinfo=UTC))
        with pytest.raises(SystemExit, match="not stopped"):
            script.main(["check-sample", *options], root=run[0])
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def failing_full(subset_patched, tmp_path):
    """The full split with the reported points' thresholds moved, so step 1 differs on a setting
    (decision-124 point 3) while every digest stays consistent."""
    paths = subset_patched[0]
    full = read_sweep(paths["output"])
    reported = {(r.configuration, r.max_fpr) for r in full.meta.reported}
    rows = tuple(
        replace(r, threshold=r.threshold + 1) if (r.configuration, r.max_fpr) in reported else r
        for r in full.rows
    )
    path = tmp_path / "full" / "sweep.json"
    path.parent.mkdir()
    write_sweep(replace(full, rows=rows), path)
    return path


def test_a_failing_step_1_is_written_and_exits_1(
    subset_patched, script, run, tmp_path, failing_full
):
    """decision-134: on record, and a failure the shell sees."""
    paths = subset_patched[0] | outputs_in(tmp_path) | {"output": failing_full}
    with pytest.raises(SystemExit) as stopped:
        script.main(["check-sample", *subset_options(paths, "check-sample")], root=run[0])
    assert stopped.value.code == 1
    check = check_at(paths["check_sample"])
    assert check.passed is False and check.differences
    assert check.inputs.sample_sha256 == sha256_of(paths["check_sample_sweep"])


def test_steps_2_and_3_refuse_a_failing_step_1_before_any_sweep(
    subset_patched, script, run, tmp_path, failing_full, monkeypatch
):
    paths = subset_patched[0] | outputs_in(tmp_path) | {"output": failing_full}
    with pytest.raises(SystemExit):
        script.main(["check-sample", *subset_options(paths, "check-sample")], root=run[0])
    no_inputs_read(script, monkeypatch)
    with pytest.raises(SystemExit, match="step 1 does not pass"):
        script.main(["subset", *subset_options(paths, "subset")], root=run[0])
    for name in ("check_cap_sweep", "comparison_sweep", "subset_check"):
        assert not paths[name].exists(), name


@pytest.mark.parametrize("which", ["output", "check_sample_sweep"])
def test_steps_2_and_3_refuse_sweeps_the_committed_check_did_not_see(
    subset_patched, script, run, tmp_path, which, monkeypatch
):
    """A sweep that differs by one byte from the one step 1's report hashed is refused before
    the cache is read or any sweep runs, and nothing is written (decision-130)."""
    paths = subset_patched[0]
    altered = tmp_path / "altered.json"
    altered.write_bytes(paths[which].read_bytes() + b"\n")
    outputs = {k: tmp_path / f"{k}.json" for k in ("check_cap_sweep", "comparison_sweep")}
    elsewhere = paths | {which: altered, "subset_check": tmp_path / "check.json"} | outputs
    no_inputs_read(script, monkeypatch)
    with pytest.raises(SystemExit, match="not the one the committed check saw"):
        script.main(["subset", *subset_options(elsewhere, "subset")], root=run[0])
    assert list(tmp_path.iterdir()) == [altered]


def test_steps_2_and_3_refuse_a_missing_combined_cache_and_write_nothing(
    subset_patched, script, run, tmp_path
):
    paths = subset_patched[0]
    outputs = {k: tmp_path / f"{k}.json" for k in ("check_cap_sweep", "comparison_sweep")}
    elsewhere = (
        paths
        | outputs
        | {
            "subset_check": tmp_path / "check.json",
            "d1_cache": tmp_path / "private" / "missing.jsonl.gz",
        }
    )
    with pytest.raises((FileNotFoundError, ValueError)):
        script.main(["subset", *subset_options(elsewhere, "subset")], root=run[0])
    assert list(tmp_path.iterdir()) == []
