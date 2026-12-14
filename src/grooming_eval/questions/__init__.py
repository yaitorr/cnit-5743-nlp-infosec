"""The d1 question set (TASK-12): what d1 is asked about every prefix of a conversation.

The questions live in ``d1_questions.json``. Each entry keeps d1's own spec (``d1``: the
``{"type": "noul", "instructions": ..., "criteria": {"true": ..., "false": ...}}`` mapping that
``D1Detector(questions=...)`` sends to the model) apart from its tags (strategy ID, forms and role
from docs/grooming-taxonomy.md), so the tags never reach d1 (decisions 60-61). The instructions
are the question alone; what counts as yes and as no goes in d1's documented ``criteria`` field,
which d1 renders as the two answer options (TASK-40, decision-107). d1 cuts a yes/no question's
instructions to 95 tokens and each option, its " true: " or " false: " prefix included, to 45,
so a test checks every question against d1's own encoder.

Joining answers back to tags: d1 answers each question under its id, and for a yes/no (``noul``)
question the answer's ``"noul"`` field is P(yes). TASK-25's rule looks each id up with
``QuestionSet.by_id()``. Tags (decision-63): ``strategy`` is a taxonomy ID, or ``None`` for the
age-evidence booster, which is not a strategy (decision-27); ``forms`` lists the taxonomy forms a
question covers, both of them where a strategy's two forms share a role, none for the booster.
A run records ``QuestionSet.version``; a test pins each version to a hash of its content, so a
changed question or tag cannot keep an old version (decision-64).
"""

import json
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib.resources import files
from types import MappingProxyType
from typing import Any, Literal, get_args

Form = Literal["explicit", "implicit"]
Role = Literal["alert-driving", "weighted", "context-only", "booster"]
QUESTION_ID = re.compile(r"q[0-9]{2}")
STRATEGY_ID = re.compile(r"GS-[0-9]{2}")
ENTRY_KEYS = {"id", "strategy", "forms", "role", "d1"}
SPEC_KEYS = {"type", "instructions", "criteria"}
CRITERIA_KEYS = {"true", "false"}


@dataclass(frozen=True, slots=True, kw_only=True)
class Question:
    id: str
    strategy: str | None  # a taxonomy ID such as "GS-04"; None for the age-evidence booster
    forms: tuple[Form, ...]
    role: Role
    # exactly what d1 receives (read-only, criteria too); a mappingproxy cannot be hashed
    spec: Mapping[str, Any] = field(hash=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class QuestionSet:
    version: int
    questions: tuple[Question, ...]

    def by_id(self) -> dict[str, Question]:
        """Question id -> question, to join d1's answers (keyed by id) back to their tags."""
        return {q.id: q for q in self.questions}

    def d1_specs(self) -> dict[str, dict[str, Any]]:
        """The ``questions`` argument for ``D1Detector``: question id -> d1 spec, with no tags.

        Plain dicts all the way down: d1 refuses criteria that are not a ``dict``, and a copy
        keeps a caller's changes out of the loaded set.
        """
        return {q.id: {**q.spec, "criteria": dict(q.spec["criteria"])} for q in self.questions}


def _question(entry: Mapping[str, Any]) -> Question:
    if not isinstance(entry, Mapping) or entry.keys() != ENTRY_KEYS:
        raise ValueError(f"an entry needs exactly the keys {sorted(ENTRY_KEYS)}: {entry!r:.80}")
    qid, strategy, forms, role, spec = (entry[k] for k in ("id", "strategy", "forms", "role", "d1"))
    if not isinstance(qid, str) or not QUESTION_ID.fullmatch(qid):
        raise ValueError(f"id {qid!r} must be q and two digits, such as q01")
    if not isinstance(forms, list):
        raise ValueError(f"{qid}: forms must be a list")
    if role not in get_args(Role) or any(f not in get_args(Form) for f in forms):
        raise ValueError(f"{qid}: unknown role {role!r} or form in {forms!r}")
    if len(set(forms)) != len(forms):
        raise ValueError(f"{qid}: a form is listed twice")
    if (strategy is None) != (role == "booster"):
        raise ValueError(f"{qid}: only the age-evidence booster has no strategy")
    if strategy is None and forms:
        raise ValueError(f"{qid}: the booster has no taxonomy form")
    if strategy is not None and (
        not isinstance(strategy, str) or not STRATEGY_ID.fullmatch(strategy) or not forms
    ):
        raise ValueError(f"{qid}: strategy {strategy!r} needs a GS-NN id and at least one form")
    if not isinstance(spec, Mapping) or spec.keys() != SPEC_KEYS or spec["type"] != "noul":
        raise ValueError(f"{qid}: the d1 spec must be a noul type, instructions and criteria")
    criteria = spec["criteria"]
    if not isinstance(criteria, Mapping) or criteria.keys() != CRITERIA_KEYS:
        raise ValueError(f"{qid}: criteria must be exactly {{'true': ..., 'false': ...}}")
    # d1 silently replaces an empty criterion with its default text, so refuse one here
    texts = (spec["instructions"], *criteria.values())
    if not all(isinstance(t, str) and t.strip() for t in texts):
        raise ValueError(f"{qid}: the instructions and both criteria must be non-empty text")
    if any("<|" in t for t in texts):  # d1 rewrites <|name|> silently, so it would not read it
        raise ValueError(f"{qid}: '<|' is d1's delimiter syntax and cannot appear in a question")
    frozen = {**spec, "criteria": MappingProxyType(dict(criteria))}
    return Question(
        id=qid, strategy=strategy, forms=tuple(forms), role=role, spec=MappingProxyType(frozen)
    )


def parse(data: Mapping[str, Any]) -> QuestionSet:
    """The question set from the file's parsed JSON. Fails on a malformed entry or repeated id."""
    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError(f"version must be a positive integer, not {version!r}")
    entries = data.get("questions")
    if not isinstance(entries, list):
        raise ValueError(f"questions must be a list (missing or {type(entries).__name__})")
    questions = tuple(_question(entry) for entry in entries)
    repeated = sorted(qid for qid, n in Counter(q.id for q in questions).items() if n > 1)
    if repeated:
        raise ValueError(f"repeated question ids: {repeated}")
    return QuestionSet(version=version, questions=questions)


def load() -> QuestionSet:
    """The versioned question set shipped with the package, in file order."""
    return parse(
        json.loads(files(__name__).joinpath("d1_questions.json").read_text(encoding="utf-8"))
    )
