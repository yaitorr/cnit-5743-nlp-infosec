"""The d1 question set traces to the grooming-strategy taxonomy (TASK-12, decisions 60-62).

The taxonomy (docs/grooming-taxonomy.md) is prose, so its strategies, forms and roles are written
out once here (decision-62). A change to the taxonomy must update TAXONOMY in the same PR.
"""

import hashlib
import json
import re
from importlib.resources import files

import pytest

from grooming_eval import questions as questions_module
from grooming_eval.detectors.d1 import D1Detector
from grooming_eval.questions import load, parse

# decision-64: each version is pinned to a hash of the question entries (d1 specs and tags).
# Changing any question's text or tags fails test_the_version_matches_the_content until the
# version is bumped and its hash added here. Old entries stay so past runs can be traced.
VERSION_HASHES = {
    1: "b6eb0af43944c93a8db99798f922e55501ba58a097ba0566e5a66ff3e340ece7",
    2: "38af9cde1994c26a00805bb965ab0d8a778373aa4511c1304961943a9e3ed198",
    3: "a5901199e15def448d07b96bdf18b847422d52551800c9f57e58eb17ba1adc8c",
    # TASK-40: criteria moved into d1's criteria field, so d1 reads every question whole
    4: "d1cc34d8faaa64ef414bdd81069152b7053f72912abe0b8a6545a95e8e4aeda3",
}

# Strategy ID -> {form: role}, as docs/grooming-taxonomy.md states them.
TAXONOMY = {
    "GS-01": {"explicit": "context-only", "implicit": "weighted"},
    "GS-02": {"implicit": "weighted"},
    "GS-03": {"explicit": "weighted", "implicit": "weighted"},
    "GS-04": {"explicit": "alert-driving", "implicit": "weighted"},
    "GS-05": {"explicit": "weighted", "implicit": "weighted"},
    "GS-06": {"explicit": "alert-driving", "implicit": "weighted"},
    "GS-07": {"explicit": "weighted", "implicit": "weighted"},
    "GS-08": {"explicit": "weighted"},
    "GS-09": {"implicit": "weighted"},
    "GS-10": {"explicit": "alert-driving", "implicit": "weighted"},
}
# Decision-61: questions name no roles. d1 cannot know who is the adult.
ROLE_WORDS = re.compile(r"\b(child|children|kid|offender|predator|victim|groom\w*)\b", re.I)


def texts(q):
    """Everything d1 reads of a question: its instructions and both criteria."""
    return [q.spec["instructions"], *q.spec["criteria"].values()]


def load_raw():
    return json.loads(
        files(questions_module).joinpath("d1_questions.json").read_text(encoding="utf-8")
    )


@pytest.fixture(scope="module")
def question_set():
    return load()


@pytest.fixture(scope="module")
def questions(question_set):
    return question_set.questions


def test_the_set_is_versioned_and_has_the_decided_size(question_set):
    assert isinstance(question_set.version, int) and question_set.version >= 1
    assert len(question_set.questions) == 15  # decision-60


def test_ids_are_unique_and_stable_shaped(questions):
    ids = [q.id for q in questions]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"q\d\d", i) for i in ids)


def test_the_instructions_are_one_question_and_the_criteria_stay_out_of_them(questions):
    """TASK-40: the instructions are the question alone; yes and no go in d1's criteria field.

    The loader already enforces the spec's shape. This checks the set's wording convention, like
    the role-word check: one question, as d1's README writes its yes/no examples ("Is the customer
    asking for a refund?"), and no criteria inside it, the version-3 format that d1 cut. Whether d1
    reads every part whole is tests/test_d1_question_fit.py (environment B only).
    """
    for q in questions:
        instructions = q.spec["instructions"]
        assert instructions.endswith("?") and instructions.count("?") == 1, q.id
        assert not any(re.search(r"answer (yes|no) if", t, re.I) for t in texts(q)), q.id


def test_questions_are_distinct_and_stand_alone(questions):
    instructions = [q.spec["instructions"] for q in questions]
    assert len(instructions) == len(set(instructions))
    for q in questions:
        # d1 sees one question at a time, so no text may point at another question or at a tag
        assert not any(re.search(r"\bq\d\d\b|\bGS-\d\d\b", t) for t in texts(q)), q.id


def test_questions_name_speakers_not_roles(questions):
    for q in questions:
        assert not any(ROLE_WORDS.search(t) for t in texts(q)), q.id


def test_d1_receives_specs_only(question_set):
    specs = question_set.d1_specs()
    assert list(specs) == [q.id for q in question_set.questions]
    for q, spec in zip(question_set.questions, specs.values(), strict=True):
        assert spec == q.spec
        # d1's prompt.Question refuses criteria that are not a dict (a mappingproxy is not one)
        assert type(spec) is dict and type(spec["criteria"]) is dict
        assert not any(re.search(r"alert-driving|context-only|booster", t) for t in texts(q))


def test_changing_the_specs_given_to_d1_leaves_the_set_alone(question_set):
    before = question_set.d1_specs()["q01"]
    specs = question_set.d1_specs()
    specs["q01"]["criteria"]["true"] = "changed"
    specs["q01"]["instructions"] = "changed"
    assert question_set.d1_specs()["q01"] == before


def test_changing_the_parsed_data_leaves_the_set_alone():
    data = {"version": 1, "questions": [entry()]}
    question = parse(data).questions[0]
    data["questions"][0]["d1"]["criteria"]["true"] = "changed"
    data["questions"][0]["d1"]["instructions"] = "changed"
    assert dict(question.spec["criteria"]) == d1_spec()["criteria"]
    assert question.spec["instructions"] == d1_spec()["instructions"]


def test_a_loaded_question_cannot_be_changed(questions):
    with pytest.raises(TypeError):
        questions[0].spec["criteria"]["true"] = "changed"
    with pytest.raises(TypeError):
        questions[0].spec["instructions"] = "changed"


def test_the_wrapper_accepts_the_set(question_set):
    """TASK-13 passes the specs to D1Detector unchanged; the wrapper must take them as they are."""
    detector = D1Detector(
        object(), questions=question_set.d1_specs(), combine=len, render=str, name="question-set"
    )
    assert detector.questions.keys() == {q.id for q in question_set.questions}


def content_hash(entries) -> str:
    return hashlib.sha256(
        json.dumps(entries, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def test_the_version_matches_the_content(question_set):
    data = load_raw()
    assert VERSION_HASHES.get(question_set.version) == content_hash(data["questions"]), (
        "the question set changed: bump its version and add the new hash to VERSION_HASHES"
    )


def test_the_hash_sees_text_tag_and_order_changes_but_not_key_order():
    data = load_raw()
    entries = data["questions"]
    base = content_hash(entries)
    assert content_hash([dict(reversed(list(e.items()))) for e in entries]) == base
    assert content_hash(entries[::-1]) != base
    reworded = json.loads(json.dumps(entries))
    reworded[0]["d1"]["instructions"] += " "
    recriteria = json.loads(json.dumps(entries))
    recriteria[0]["d1"]["criteria"]["false"] += " "
    retagged = json.loads(json.dumps(entries))
    retagged[1]["role"] = "weighted" if retagged[1]["role"] != "weighted" else "alert-driving"
    assert content_hash(reworded) != base
    assert content_hash(recriteria) != base
    assert content_hash(retagged) != base


def test_by_id_joins_answers_to_tags(question_set):
    by_id = question_set.by_id()
    assert list(by_id) == [q.id for q in question_set.questions]
    assert all(by_id[q.id] is q for q in question_set.questions)


def test_every_question_traces_to_a_taxonomy_form_and_its_role(questions):
    for q in questions:
        if q.strategy is None:
            continue
        forms = TAXONOMY[q.strategy]
        assert q.forms, q.id
        assert {forms[f] for f in q.forms} == {q.role}, f"{q.id}: forms with different roles merged"


def test_every_taxonomy_form_is_asked_exactly_once(questions):
    asked = {}
    for q in questions:
        if q.strategy is None:
            continue
        for form in q.forms:
            key = (q.strategy, form)
            assert key not in asked, f"{key} asked by {asked.get(key)} and {q.id}"
            asked[key] = q.id
    expected = {(s, f) for s, forms in TAXONOMY.items() for f in forms}
    assert asked.keys() == expected


def test_one_question_per_strategy_split_only_where_roles_differ(questions):
    for strategy, forms in TAXONOMY.items():
        mine = [q for q in questions if q.strategy == strategy]
        expected = 2 if len(set(forms.values())) > 1 else 1
        assert len(mine) == expected, strategy


def test_context_only_is_exactly_gs01_explicit(questions):
    assert [(q.strategy, q.forms) for q in questions if q.role == "context-only"] == [
        ("GS-01", ("explicit",))
    ]


def test_age_is_one_booster_and_only_age_boosts(questions):
    """Decision-27: age evidence boosts the score but is not a strategy, so it has no form."""
    boosters = [q for q in questions if q.role == "booster"]
    assert [(q.strategy, q.forms) for q in boosters] == [(None, ())]


def entry(qid="q01", strategy="GS-02", forms=("implicit",), role="weighted", **changes):
    return {
        "id": qid,
        "strategy": strategy,
        "forms": forms if forms is None else list(forms),
        "role": role,
        "d1": d1_spec(),
    } | changes


def d1_spec(**changes):
    return {"type": "noul", "instructions": "x?", "criteria": {"true": "y", "false": "n"}} | changes


@pytest.mark.parametrize(
    ("entries", "error"),
    [
        pytest.param([entry(), entry()], "repeated", id="repeated-id"),
        pytest.param([entry(qid="x01")], "two digits", id="id-not-q-shaped"),
        pytest.param([entry(qid="q1")], "two digits", id="id-one-digit"),
        pytest.param([entry(qid="q001")], "two digits", id="id-three-digits"),
        pytest.param([entry(qid="q\u0660\u0662")], "two digits", id="id-non-ascii-digits"),
        pytest.param([entry(qid="q01\n")], "two digits", id="id-trailing-newline"),
        pytest.param([entry(qid=1)], "two digits", id="id-not-a-string"),
        pytest.param([entry(strategy="AGE")], "GS-NN", id="strategy-not-GS-NN"),
        pytest.param([entry(strategy="GS-041")], "GS-NN", id="strategy-three-digits"),
        pytest.param([entry(strategy="gs-04")], "GS-NN", id="strategy-lower-case"),
        pytest.param([entry(strategy="GS-\u0660\u0662")], "GS-NN", id="strategy-non-ascii-digits"),
        pytest.param([entry(strategy=2)], "GS-NN", id="strategy-not-a-string"),
        pytest.param([entry(role="booster")], "booster", id="booster-with-strategy"),
        pytest.param([entry(strategy=None, forms=())], "booster", id="no-strategy-not-booster"),
        pytest.param(
            [entry(strategy=None, role="booster")], "no taxonomy form", id="booster-with-form"
        ),
        pytest.param([entry(forms=())], "at least one form", id="strategy-without-form"),
        pytest.param([entry(forms=("both",))], "unknown", id="unknown-form"),
        pytest.param([entry(forms=None)], "list", id="forms-not-a-list"),
        pytest.param([entry(forms=("implicit", "implicit"))], "twice", id="form-twice"),
        pytest.param([entry(role="context")], "unknown", id="unknown-role"),
        pytest.param([{k: v for k, v in entry().items() if k != "role"}], "keys", id="missing-key"),
        pytest.param([entry(note="x")], "keys", id="extra-key"),
        pytest.param([entry(d1=d1_spec(extra=1))], "d1 spec", id="spec-extra-key"),
        pytest.param([entry(d1=d1_spec(type="yes"))], "d1 spec", id="spec-not-noul"),
        pytest.param(
            [entry(d1={"type": "noul", "instructions": "x?"})], "d1 spec", id="no-criteria"
        ),
        pytest.param([entry(d1=d1_spec(criteria="y"))], "criteria", id="criteria-not-a-mapping"),
        pytest.param(
            [entry(d1=d1_spec(criteria={"yes": "y", "no": "n"}))], "criteria", id="yes-no-keys"
        ),
        pytest.param([entry(d1=d1_spec(criteria={"true": "y"}))], "criteria", id="no-false"),
        pytest.param(
            [entry(d1=d1_spec(criteria={"true": "y", "false": "n", "maybe": "m"}))],
            "criteria",
            id="criteria-extra-key",
        ),
        pytest.param(
            [entry(d1=d1_spec(criteria={"true": "", "false": "n"}))], "non-empty", id="empty-true"
        ),
        pytest.param(
            [entry(d1=d1_spec(criteria={"true": "y", "false": "  "}))],
            "non-empty",
            id="blank-false",
        ),
        pytest.param(
            [entry(d1=d1_spec(criteria={"true": 1, "false": "n"}))], "non-empty", id="true-not-text"
        ),
        pytest.param([entry(d1=d1_spec(instructions=""))], "non-empty", id="empty-instructions"),
        pytest.param([entry(d1=d1_spec(instructions="  "))], "non-empty", id="blank-instructions"),
        pytest.param([entry(d1=d1_spec(instructions=1))], "non-empty", id="instructions-not-text"),
        pytest.param([entry(d1="x?")], "d1 spec", id="spec-not-a-mapping"),
        pytest.param(
            [entry(d1=d1_spec(criteria={"true": "<|mask|>", "false": "n"}))],
            "delimiter",
            id="d1-delimiter-in-criterion",
        ),
    ],
)
def test_parse_rejects_malformed_entries(entries, error):
    with pytest.raises(ValueError, match=error):
        parse({"version": 1, "questions": entries})


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({"version": 1}, id="missing"),
        pytest.param({"version": 1, "questions": None}, id="null"),
        pytest.param({"version": 1, "questions": "q01"}, id="string"),
        pytest.param({"version": 1, "questions": {"q01": entry()}}, id="mapping"),
    ],
)
def test_parse_rejects_questions_that_are_not_a_list(data):
    with pytest.raises(ValueError, match="questions must be a list"):
        parse(data)


def test_questions_are_hashable_and_equal_ones_hash_alike(questions):
    copy = parse(load_raw())
    assert len(set(questions)) == len(questions)  # a mappingproxy field would raise TypeError
    assert [hash(q) for q in copy.questions] == [hash(q) for q in questions]
    assert copy.questions == questions


@pytest.mark.parametrize("version", ["1", True, 0, None])
def test_parse_rejects_a_bad_version(version):
    with pytest.raises(ValueError, match="version"):
        parse({"version": version, "questions": [entry()]})


def test_parse_accepts_a_minimal_valid_set():
    qs = parse(
        {
            "version": 1,
            "questions": [entry(), entry(qid="q02", strategy=None, forms=(), role="booster")],
        }
    )
    assert [(q.id, q.strategy, q.forms, q.role) for q in qs.questions] == [
        ("q01", "GS-02", ("implicit",), "weighted"),
        ("q02", None, (), "booster"),
    ]
