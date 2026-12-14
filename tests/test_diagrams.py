"""The report's explanatory diagrams: counts read from committed results, markers from the code's
constants, SVG written repeatably and checked for freshness.

Most tests read a synthetic results root in which every number is distinct, so a field read from
the wrong key, or drawn in the wrong box, fails on its own terms rather than only against the
committed SVG. Drawing needs nothing beyond the package; rendering the PNG needs vl-convert, from
the ``notebooks`` group, and that test is skipped without it.
"""

import copy
import json
import shutil
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import pytest

import grooming_eval.diagrams as diagrams
from grooming_eval.data.eval_subset import PREFIX_CAP, SUBSET_VERSION
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.diagrams import (
    DATA_FLOW_TITLE,
    DIAGRAMS,
    EXAMPLE_FLAG,
    PROTOCOL_TITLE,
    SHOWN,
    STRUCTURE,
    SUBSET_COUNTS,
    SWEEP,
    DataFlowCounts,
    credit,
    data_flow,
    protocol,
)
from grooming_eval.evaluation import EARLY_ANCHOR
from grooming_eval.palette import GRID
from grooming_eval.private_io import is_private
from scripts import load_script

REPO = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"


def texts(svg: str) -> list[str]:
    """Every text element's full string, tspans included, in document order. Parsing it as XML
    makes a malformed SVG fail here."""
    return ["".join(element.itertext()) for element in ET.fromstring(svg).iter(f"{SVG}text")]


def after(drawn: list[str], label: str) -> str:
    """The text drawn right after ``label``: the line beneath it in the same box."""
    return drawn[drawn.index(label) + 1]


# --- A synthetic results root -----------------------------------------------------------------

STRUCTURE_JSON = {
    "train": {
        "conversations": 10_001,
        "positive_conversations": 1_002,
        "negative_conversations": 9_003,
    },
    "test": {
        "conversations": 20_004,
        "positive_conversations": 2_005,
        "negative_conversations": 17_999,
        "predator_ids_listed": 306,
    },
    "predator_ids_shared_between_train_and_test": 7,
}


def group(population: int, target: int) -> dict:
    return {
        "population": {"full": {"conversations": population}},
        "target": {"full": {"conversations": target}},
    }


SUBSET_JSON = {
    "subset_version": SUBSET_VERSION,
    "prefix_cap": PREFIX_CAP,
    "groups": {
        "test-positives": group(2_005, 1_616),
        "test-negatives": group(17_999, 1_515),
        "validation-negatives": group(2_010, 1_515),
    },
}

CARVE_OUT = {
    "share": 0.25,
    "n_index_side": [6_008, 709],
    "n_validation": [2_010, 211],
    "largest_group": [3_012, 5],
}
LEAKAGE = {
    "min_length": 7,
    "n_equal": [3, 1],
    "n_containing": [4, 0],
    "n_contained": [5, 0],
    "n_short_equal": [100, 23],
}

EXPECTED = DataFlowCounts(
    train=10_001,
    train_grooming=1_002,
    train_harmless=9_003,
    test=20_004,
    test_grooming=2_005,
    test_predators=306,
    predators_in_both=7,
    carve_out_share=0.25,
    index_side=(6_008, 709),
    validation=(2_010, 211),
    largest_harmless_group=3_012,
    min_length=7,
    dropped=13,
    short_repeats=123,
    reported_targets=(0.01, 0.05),  # the committed sweep's order, reversed
    planned_harmless=1_515,
    planned_grooming=1_616,
)


@pytest.fixture(scope="module")
def committed_sweep() -> dict:
    return json.loads((REPO / SWEEP).read_text())


def write_root(root: Path, sweep: dict, *, structure=STRUCTURE_JSON, subset=SUBSET_JSON) -> Path:
    """Write the three results files the data-flow diagram reads under ``root``. ``sweep`` is the
    committed sweep with the synthetic carve-out, leakage and reported order; the rest of it is
    left as committed, since the diagram reads only its meta."""
    sweep = copy.deepcopy(sweep)
    sweep["meta"]["carve_out"].update(CARVE_OUT)
    if sweep["meta"]["leakage"] is not None:
        sweep["meta"]["leakage"].update(LEAKAGE)
    sweep["meta"]["reported"] = list(reversed(sweep["meta"]["reported"]))
    for path, content in ((STRUCTURE, structure), (SUBSET_COUNTS, subset), (SWEEP, sweep)):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(json.dumps(content))
    return root


@pytest.fixture
def synthetic(tmp_path, committed_sweep) -> Path:
    return write_root(tmp_path, committed_sweep)


# --- Reading the counts ---------------------------------------------------------------------------


def test_every_field_is_read_from_its_own_key(synthetic):
    assert DataFlowCounts.from_results(synthetic) == EXPECTED


def test_the_committed_counts_add_up_to_train_class_by_class():
    """The carve-out splits train, so its two sides hold every train chat of each class."""
    counts = DataFlowCounts.from_results(REPO)
    harmless = counts.index_side[0] + counts.validation[0]
    grooming = counts.index_side[1] + counts.validation[1]
    assert (harmless, grooming) == (counts.train_harmless, counts.train_grooming)


@pytest.mark.parametrize(("key", "value"), [("subset_version", "v0"), ("prefix_cap", 60)])
def test_a_counts_file_for_another_subset_is_refused(tmp_path, committed_sweep, key, value):
    write_root(tmp_path, committed_sweep, subset={**SUBSET_JSON, key: value})
    with pytest.raises(ValueError, match="stale counts file"):
        DataFlowCounts.from_results(tmp_path)


@pytest.mark.parametrize("name", ["test-positives", "test-negatives", "validation-negatives"])
def test_a_counts_file_whose_population_disagrees_is_refused(tmp_path, committed_sweep, name):
    """A subset counted against another carve-out or split would draw a subset nobody runs."""
    subset = copy.deepcopy(SUBSET_JSON)
    subset["groups"][name]["population"]["full"]["conversations"] += 1
    write_root(tmp_path, committed_sweep, subset=subset)
    with pytest.raises(ValueError, match=f"{name} conversations .* stale counts file"):
        DataFlowCounts.from_results(tmp_path)


def test_test_and_validation_planned_at_different_sizes_is_refused(tmp_path, committed_sweep):
    subset = copy.deepcopy(SUBSET_JSON)
    subset["groups"]["validation-negatives"]["target"]["full"]["conversations"] = 1_400
    write_root(tmp_path, committed_sweep, subset=subset)
    with pytest.raises(ValueError, match="different sizes"):
        DataFlowCounts.from_results(tmp_path)


def test_a_sweep_with_no_leakage_drop_is_refused(tmp_path, committed_sweep):
    sweep = copy.deepcopy(committed_sweep)
    sweep["meta"]["leakage"] = None
    write_root(tmp_path, sweep)
    with pytest.raises(ValueError, match="no leakage drop"):
        DataFlowCounts.from_results(tmp_path)


def test_a_file_missing_a_key_is_refused_as_a_value_error(tmp_path, committed_sweep):
    structure = {**STRUCTURE_JSON, "test": {"conversations": 20_004}}
    write_root(tmp_path, committed_sweep, structure=structure)
    with pytest.raises(ValueError, match="lacks what the diagram needs"):
        DataFlowCounts.from_results(tmp_path)


# --- Drawing the data flow ----------------------------------------------------------------------


def test_each_box_shows_its_own_counts():
    drawn = texts(data_flow(EXPECTED))
    assert "PAN-2012 train10,001 chats · 1,002 grooming" in drawn
    assert "PAN-2012 test20,004 chats · 2,005 grooming" in drawn
    assert after(drawn, "Index side") == "6,008 harmless · 709 grooming"
    assert after(drawn, "Validation") == "2,010 harmless · 211 grooming"
    assert after(drawn, "Full-split threshold") == "from all 2,010 harmless chats"
    assert after(drawn, "from all 2,010 harmless chats") == "one per reported target: 1%, 5%"
    assert after(drawn, "Comparison threshold") == "from a planned 1,515 harmless chats,"
    assert after(drawn, "Full test split") == "all 20,004 chats, read to the end"
    assert after(drawn, "Shared subset") == "planned: 1,616 grooming + 1,515 harmless,"
    assert drawn.count(f"each read up to message {PREFIX_CAP}") == 2


def test_each_side_of_train_is_labelled_with_its_own_share():
    drawn = texts(data_flow(EXPECTED))
    index_label, validation_label = (t for t in drawn if t.endswith("of author groups"))
    assert (index_label, validation_label) == ("75% of author groups", "25% of author groups")


def test_the_leakage_drop_names_its_length_floor_and_the_repeats_it_keeps():
    drawn = texts(data_flow(EXPECTED))
    assert "drop 13 chats of 7+ messages that" in drawn
    assert "chat; 123 shorter repeats kept" in drawn


def test_the_notes_compute_their_rates_from_the_counts():
    drawn = " | ".join(texts(data_flow(EXPECTED)))
    assert "10.0% of test chats are grooming." in drawn  # 2,005 / 20,004
    assert "Test is PAN-2012's own split: 7 of its 306" in drawn
    assert "Validation holds 22.3% of train's harmless chats, not 25%" in drawn  # 2,010 / 9,003


def test_the_largest_group_is_said_to_stay_on_the_index_side_only_when_it_must_have():
    """A group larger than validation cannot be in it; a smaller one could be on either side."""
    must = " ".join(texts(data_flow(EXPECTED)))
    assert "one harmless group of 3,012 chats stayed whole on the index side" in must
    could = " ".join(texts(data_flow(replace(EXPECTED, largest_harmless_group=2_000))))
    assert "not 25%: the split is by author group." in could
    assert "stayed whole" not in could


def test_each_diagram_is_titled_for_screen_readers():
    for svg, title in ((data_flow(EXPECTED), DATA_FLOW_TITLE), (protocol(), PROTOCOL_TITLE)):
        root = ET.fromstring(svg)
        assert root.get("aria-label") == title
        assert root.find(f"{SVG}title").text == title


# --- Drawing the protocol -------------------------------------------------------------------------


def test_credit_is_full_at_the_first_message_and_half_at_the_anchor():
    assert credit(1, EARLY_ANCHOR) == 1
    assert credit(EARLY_ANCHOR, EARLY_ANCHOR) == pytest.approx(0.5)
    assert credit(20, 20) == pytest.approx(0.5)
    assert credit(EARLY_ANCHOR + 1, EARLY_ANCHOR) < 0.5 < credit(EARLY_ANCHOR - 1, EARLY_ANCHOR)


def lanes(svg: str) -> dict[str, list[str]]:
    """Each detector's cell fills, by message number."""
    root = ET.fromstring(svg)
    return {
        lane.get("data-detector"): [
            cell.get("fill")
            for cell in sorted(lane.iter(f"{SVG}rect"), key=lambda c: int(c.get("data-k")))
            if cell.get("class") == "cell"
        ]
        for lane in root.iter(f"{SVG}g")
        if lane.get("class") == "lane"
    }


def test_each_lane_greys_exactly_the_messages_its_detector_does_not_score():
    cells = lanes(protocol())
    first = DEFAULT_MIN_SIZE_OF_SCORES
    assert len(cells["Sentinel"]) == len(cells["d1"]) == SHOWN
    assert set(cells["Sentinel"][: first - 1]) == {GRID}
    assert GRID not in cells["Sentinel"][first - 1 :]
    assert GRID not in cells["d1"][:PREFIX_CAP]
    assert set(cells["d1"][PREFIX_CAP:]) == {GRID}


def test_the_curve_passes_half_height_at_the_early_anchor():
    root = ET.fromstring(protocol())
    curve = next(p for p in root.iter(f"{SVG}polyline") if p.get("class") == "credit")
    ys = [float(point.split(",")[1]) for point in curve.get("points").split()]
    top, bottom = ys[0], 300  # credit 1 at message 1; the 0% baseline
    assert ys[EARLY_ANCHOR - 1] == pytest.approx((top + bottom) / 2, abs=0.1)


def test_the_labels_follow_the_code_constants(monkeypatch):
    """Patching the constants moves the drawing: no 10, 15 or 50 is typed in."""
    monkeypatch.setattr(diagrams, "DEFAULT_MIN_SIZE_OF_SCORES", 8)
    monkeypatch.setattr(diagrams, "EARLY_ANCHOR", 16)
    monkeypatch.setattr(diagrams, "PREFIX_CAP", 45)
    svg = protocol()
    drawn = texts(svg)
    assert "skewness, from message 8" in drawn
    assert "scores messages 1 to 45" in drawn
    assert "half credit at message 16: the project’s “early”" in drawn
    assert f"{credit(45, 16):.0%} at message 45" in drawn
    assert (
        f"example: first flag at message {EXAMPLE_FLAG} earns {credit(EXAMPLE_FLAG, 16):.0%} credit"
        in drawn
    )
    assert {"8", "16", "45"} <= set(drawn)  # each is a labelled tick
    cells = lanes(svg)
    assert cells["Sentinel"].index(next(c for c in cells["Sentinel"] if c != GRID)) == 7
    assert set(cells["d1"][45:]) == {GRID}


def test_constants_that_no_longer_fit_the_layout_are_refused(monkeypatch):
    monkeypatch.setattr(diagrams, "EARLY_ANCHOR", EXAMPLE_FLAG)
    with pytest.raises(ValueError, match="needs Sentinel's minimum"):
        protocol()


# --- The registry and the build -------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(DIAGRAMS))
def test_every_diagram_is_drawn_from_its_declared_committed_sources_alone(tmp_path, name):
    """Copying only the declared sources must give the same drawing, so ``sources`` names every
    file read, and each is committed, not private."""
    for source in DIAGRAMS[name].sources:
        path = (REPO / source).resolve()
        assert path.is_relative_to((REPO / "results").resolve())
        assert not is_private(path, root=REPO)
        (tmp_path / source).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, tmp_path / source)
    assert DIAGRAMS[name].svg(tmp_path) == DIAGRAMS[name].svg(REPO)


@pytest.fixture(scope="module")
def build_script():
    return load_script("build_diagrams")


def test_the_committed_diagrams_are_up_to_date_with_the_code_and_results(build_script):
    """CI's freshness check: rebuild and commit report/diagrams/ when this fails."""
    assert build_script.check(REPO, REPO / "report" / "diagrams") == []


def test_the_check_names_a_missing_a_stale_and_an_unregistered_svg(tmp_path, build_script):
    for name, text in build_script.drawings(REPO).items():
        (tmp_path / name).write_text(text, "utf-8")
    (tmp_path / "data-flow.png").write_bytes(b"not checked")
    assert build_script.check(REPO, tmp_path) == []
    first, second = sorted(f"{name}.svg" for name in DIAGRAMS)
    (tmp_path / first).unlink()
    (tmp_path / second).write_text("<svg/>\n", "utf-8")
    (tmp_path / "old-diagram.svg").write_text("<svg/>\n", "utf-8")
    assert build_script.check(REPO, tmp_path) == [
        f"missing: {first}",
        "not a registered diagram: old-diagram.svg",
        f"stale: {second}",
    ]


def test_the_build_writes_the_committed_svg_and_a_png_three_times_its_size(tmp_path, build_script):
    pytest.importorskip("vl_convert")
    written = build_script.build(REPO, tmp_path)
    assert [p.name for p in written] == [
        f"{name}.{kind}" for name in sorted(DIAGRAMS) for kind in ("svg", "png")
    ]
    for svg, png in zip(written[::2], written[1::2], strict=True):
        assert svg.read_bytes() == (REPO / "report" / "diagrams" / svg.name).read_bytes()
        data = png.read_bytes()
        assert data.startswith(b"\x89PNG")
        width = int(ET.fromstring(svg.read_text()).get("width"))
        assert int.from_bytes(data[16:20], "big") == build_script.PNG_SCALE * width


def test_the_report_readme_links_every_diagram():
    readme = (REPO / "report" / "README.md").read_text()
    for name in DIAGRAMS:
        for link in (f"diagrams/{name}.svg)", f"diagrams/{name}.png)"):
            assert link in readme, f"report/README.md: no {link[:-1]} link"
