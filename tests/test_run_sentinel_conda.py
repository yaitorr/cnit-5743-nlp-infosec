"""The CONDA run script end to end (TASK-15), on synthetic PAN-2012 and CONDA corpora.

The PAN-2012 side is ``test_run_sentinel_pan2012``'s corpus, indexed, scored and swept by that
script, so the CONDA run reads thresholds from a real sweep. The CONDA side is six matches: one
carries cooking lines like the PAN-2012 predators' among weather, the rest are weather only, so
the clipped points must flag that one match and no other. Needs Sentinel and the pinned encoder:
skipped without them (environments A and B run it).
"""

import hashlib
import json

import pytest
import sentinel_env
from synthetic_conda import Row
from synthetic_conda import write_corpus as write_conda
from synthetic_pan2012 import write_corpus as write_pan
from test_run_sentinel_pan2012 import CORPUS

from grooming_eval.data import conda
from grooming_eval.private_io import read_records
from grooming_eval.sentinel_conda import (
    FILE,
    Grouping,
    Scope,
    SlangBand,
    read_false_flags,
)
from grooming_eval.sentinel_run import read_cache
from grooming_eval.synthetic_topics import COOKING, WEATHER
from scripts import load_script

CLIPPED_5, CLIPPED_1 = "clipped-skewness@0.05", "clipped-skewness@0.01"


def match(match_id, texts, slang_per_row, *, first_id):
    """One match in the train file: three players in turn, ten labelled words a row of which
    ``slang_per_row`` are slang."""
    labels = " ".join(["S"] * slang_per_row + ["O"] * (10 - slang_per_row))
    return [
        Row("train", first_id + i, match_id, i, i % 3, text, labels, player=str(i % 3))
        for i, text in enumerate(texts)
    ]


def weather(tag, n=12):
    return [f"{WEATHER[i % 12]} (match {tag} {i})" for i in range(n)]


def cooking(tag):
    texts = weather(tag)
    for i in (3, 6, 9):
        texts[i] = f"{COOKING[i]} (match {tag} {i})"
    return texts


ROWS = [
    *match(1, cooking(1), 3, first_id=100),  # high slang (30%): the one match to flag
    *match(2, weather(2), 0, first_id=200),  # low
    *match(3, weather(3), 1, first_id=300),  # middle (exactly 10%)
    *match(4, weather(4), 2, first_id=400),  # high (exactly 20%)
    *match(5, weather(5), 0, first_id=500),  # low
    # five rows of one labelled word each: too few labels, and too short to flag
    *[
        Row("train", 600 + i, 6, i, i % 2, text, "O", player=str(i % 2))
        for i, text in enumerate(weather(6, n=5))
    ],
]
N_MATCHES = 6


@pytest.fixture(scope="module")
def scripts():
    sentinel_env.index_class()
    sentinel_env.pinned_encoder()
    return load_script("run_sentinel_pan2012"), load_script("run_sentinel_conda")


@pytest.fixture(scope="module")
def run(scripts, tmp_path_factory):
    """PAN-2012's index, score and sweep, then CONDA's score and tabulate, in a temporary
    checkout. ``conda.SHA256`` is patched to the synthetic copy's digests."""
    pan, conda_script = scripts
    root = tmp_path_factory.mktemp("checkout")
    pan_data = write_pan(root / "data" / "pan2012", CORPUS)
    (root / "data" / "conda").mkdir(parents=True)
    conda_data = write_conda(root / "data" / "conda", ROWS)
    paths = {
        "index_dir": root / "artifacts" / "sentinel" / "pan2012",
        "pan_cache": root / "results" / "private" / "pan.jsonl.gz",
        "sweep": root / "results" / "sweep.json",
        "cache": root / "results" / "private" / "conda.jsonl.gz",
        "rows": root / "results" / "private" / "conda_rows.jsonl.gz",
        "output": root / "results" / FILE,
        "conda": conda_data,
    }
    data = ["--data", str(pan_data), "--index-dir", str(paths["index_dir"])]
    for step, options in (
        ("index", data),
        ("score", [*data, "--cache", str(paths["pan_cache"])]),
        ("sweep", ["--cache", str(paths["pan_cache"]), "--output", str(paths["sweep"])]),
    ):
        assert pan.main([step, *options], root=root) == 0
    inputs = ["--data", str(pan_data), "--conda", str(conda_data), "--cache", str(paths["cache"])]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(conda, "SHA256", digests(conda_data))
        assert (
            conda_script.main(["score", *inputs, "--index-dir", str(paths["index_dir"])], root=root)
            == 0
        )
        assert (
            conda_script.main(
                [
                    "tabulate",
                    *inputs,
                    "--sweep",
                    str(paths["sweep"]),
                    "--rows",
                    str(paths["rows"]),
                    "--output",
                    str(paths["output"]),
                ],
                root=root,
            )
            == 0
        )
    return root, paths


def digests(root):
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in conda.FILES}


@pytest.fixture(scope="module")
def flags(run):
    return read_false_flags(run[1]["output"])


def test_the_cache_holds_every_match_once_tagged_conda(run, scripts):
    pan, _ = scripts
    with read_cache(run[1]["cache"], expect=pan.settings(), dataset="conda") as (found, records):
        ids = [r.id for r in records]
    assert sorted(ids) == [str(m) for m in range(1, N_MATCHES + 1)]
    assert found["source"]["sha256"] == digests(run[1]["conda"])
    assert "leakage" not in found


def test_the_cooking_lines_are_counted_near_the_index_but_not_on_it(run, scripts):
    """The CONDA lines copy no index text exactly: Sentinel scores them by
    meaning, so the exact-overlap counts are zero while the flag below still fires."""
    pan, _ = scripts
    with read_cache(run[1]["cache"], expect=pan.settings(), dataset="conda") as (found, _r):
        assert found["on_index"]["n_texts_harmful_only"] == 0
        assert found["on_index"]["n_texts"] == len({r.text for r in ROWS})


def test_the_clipped_points_flag_the_cooking_match_and_no_other(flags):
    for point in (CLIPPED_5, CLIPPED_1):
        total = flags.rate(point, Scope.ALL, Grouping.TOTAL)
        assert (total.k, total.n) == (1, N_MATCHES)
        high = flags.rate(point, Scope.ALL, Grouping.SLANG, SlangBand.HIGH)
        assert (high.k, high.n) == (1, 2)  # matches 1 and 4


def test_scopes_count_the_short_match_only_over_all_matches(flags):
    assert flags.rate(CLIPPED_5, Scope.FLAGGABLE, Grouping.TOTAL).n == N_MATCHES - 1
    assert flags.rate(CLIPPED_5, Scope.FLAGGED_SLICE, Grouping.TOTAL).n == N_MATCHES - 1
    few = flags.rate(CLIPPED_5, Scope.ALL, Grouping.SLANG, SlangBand.FEW_LABELS)
    assert (few.k, few.n) == (0, 1)
    authors = flags.rate(CLIPPED_5, Scope.ALL, Grouping.AUTHOR_COUNT, "3+")
    assert authors.n == N_MATCHES - 1


def test_the_committed_file_records_its_inputs(run, flags):
    meta = flags.meta
    assert meta["sweep_sha256"] == hashlib.sha256(run[1]["sweep"].read_bytes()).hexdigest()
    assert meta["cache_sha256"] == hashlib.sha256(run[1]["cache"].read_bytes()).hexdigest()
    assert meta["source"]["sha256"] == digests(run[1]["conda"])
    sweep = json.loads(run[1]["sweep"].read_text(encoding="utf-8"))
    by_point = {
        f"{r['configuration']['score']}-{r['configuration']['aggregator']}@{r['max_fpr']}": r[
            "threshold"
        ]
        for r in sweep["rows"]
    }
    assert {k: p["threshold"] for k, p in meta["points"].items()} == {
        k: by_point[k] for k in meta["points"]
    }


def test_the_committed_file_names_no_match_text_or_author(run):
    text = run[1]["output"].read_text(encoding="utf-8")
    assert "match 1 " not in text and "(match" not in text
    assert all(r.text not in text for r in ROWS)


def test_the_private_rows_hold_one_row_per_match(run):
    with read_records(run[1]["rows"], kind="sentinel-conda-rows", schema=1) as (_p, rows):
        rows = list(rows)
    assert len(rows) == N_MATCHES
    assert {r["id"]: r["in_flagged_slice"] for r in rows}["6"] is False


def test_another_copy_of_conda_is_refused_before_scoring(run, scripts, tmp_path):
    """Without the patch, the synthetic copy is not the recorded one: nothing is written."""
    _, conda_script = scripts
    root, paths = run
    cache = root / "results" / "private" / "refused.jsonl.gz"
    with pytest.raises(ValueError, match="differs from the recorded copy"):
        conda_script.main(
            [
                "score",
                "--data",
                str(root / "data" / "pan2012"),
                "--conda",
                str(paths["conda"]),
                "--cache",
                str(cache),
                "--index-dir",
                str(paths["index_dir"]),
            ],
            root=root,
        )
    assert not cache.exists()
