"""The d1 question set traces to the grooming-strategy taxonomy (TASK-12, decisions 60-62).

The taxonomy (docs/grooming-taxonomy.md) is prose, so its strategies, forms and roles are written
out once here (decision-62). A change to the taxonomy must update TAXONOMY in the same PR.
"""

import re

import pytest

from grooming_eval.detectors.d1 import D1Detector
from grooming_eval.questions import load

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
QUESTION_ROOM_CHARS = (
    2_000  # smoke bound only: characters, well under the 1,024-token question room
)
# Decision-61: questions name no roles. d1 cannot know who is the adult.
CRITERIA = re.compile(r"(.+?) Answer yes if: (.+) Answer no if: (.+)")
ROLE_WORDS = re.compile(r"\b(child|children|kid|offender|predator|victim|groom\w*)\b", re.I)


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


def test_every_spec_is_a_bare_yes_no_question(questions):
    for q in questions:
        assert dict(q.spec).keys() == {"type", "instructions"}, q.id
        assert q.spec["type"] == "noul", q.id
        # decision-62: the question, then its yes criteria, then its no criteria, none empty
        parts = CRITERIA.fullmatch(q.spec["instructions"])
        assert parts, q.id
        assert all(p.strip() for p in parts.groups()), q.id
        assert len(q.spec["instructions"]) < QUESTION_ROOM_CHARS, q.id


def test_instructions_are_distinct_and_stand_alone(questions):
    texts = [q.spec["instructions"] for q in questions]
    assert len(texts) == len(set(texts))
    for q in questions:
        # d1 sees one question at a time, so no question may point at another or at a tag
        assert not re.search(r"\bq\d\d\b|\bGS-\d\d\b", q.spec["instructions"]), q.id


def test_questions_name_speakers_not_roles(questions):
    for q in questions:
        assert not ROLE_WORDS.search(q.spec["instructions"]), q.id


def test_d1_receives_specs_only(question_set):
    specs = question_set.d1_specs()
    assert list(specs) == [q.id for q in question_set.questions]
    for spec in specs.values():
        assert spec.keys() == {"type", "instructions"}
        assert not re.search(r"alert-driving|context-only|booster", spec["instructions"])


def test_the_wrapper_accepts_the_set(question_set):
    """TASK-13 passes the specs to D1Detector unchanged; the wrapper must take them as they are."""
    detector = D1Detector(
        object(), questions=question_set.d1_specs(), combine=len, render=str, name="question-set"
    )
    assert detector.questions.keys() == {q.id for q in question_set.questions}


def test_every_question_traces_to_a_taxonomy_form_and_its_role(questions):
    for q in questions:
        if q.strategy == "AGE":
            continue
        forms = TAXONOMY[q.strategy]
        if q.form == "both":
            assert forms.keys() == {"explicit", "implicit"}, q.id
            assert len(set(forms.values())) == 1, f"{q.id}: forms with different roles merged"
            assert q.role == forms["explicit"], q.id
        else:
            assert q.role == forms[q.form], q.id


def test_every_taxonomy_form_is_asked_exactly_once(questions):
    asked = {}
    for q in questions:
        if q.strategy == "AGE":
            continue
        covered = ["explicit", "implicit"] if q.form == "both" else [q.form]
        for form in covered:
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
    assert [(q.strategy, q.form) for q in questions if q.role == "context-only"] == [
        ("GS-01", "explicit")
    ]


def test_age_is_one_booster_and_only_age_boosts(questions):
    age = [q for q in questions if q.strategy == "AGE"]
    assert [(q.form, q.role) for q in age] == [("none", "booster")]
    assert all(q.role != "booster" for q in questions if q.strategy != "AGE")
