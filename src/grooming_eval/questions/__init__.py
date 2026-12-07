"""The d1 question set (TASK-12): what d1 is asked about every prefix of a conversation.

The questions live in ``d1_questions.json``. Each entry keeps d1's own spec (``d1``: the
``{"type": "noul", "instructions": ...}`` mapping that ``D1Detector(questions=...)`` sends to the
model) apart from its tags (strategy ID, form and role from docs/grooming-taxonomy.md), so the
tags never reach d1 (decisions 60-62). TASK-25's rule reads the tags; d1 reads only the spec.
A run records ``QuestionSet.version`` so its outputs say which questions they answer.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources import files
from types import MappingProxyType
from typing import Any, Literal, get_args

Form = Literal["explicit", "implicit", "both", "none"]
Role = Literal["alert-driving", "weighted", "context-only", "booster"]


@dataclass(frozen=True, slots=True, kw_only=True)
class Question:
    id: str
    strategy: str  # a taxonomy ID such as "GS-04", or "AGE" for the age-evidence booster
    form: Form
    role: Role
    spec: Mapping[str, Any]  # exactly what d1 receives (read-only)


@dataclass(frozen=True, slots=True, kw_only=True)
class QuestionSet:
    version: int
    questions: tuple[Question, ...]

    def d1_specs(self) -> dict[str, dict[str, Any]]:
        """The ``questions`` argument for ``D1Detector``: question id -> d1 spec, with no tags."""
        return {q.id: dict(q.spec) for q in self.questions}


def load() -> QuestionSet:
    """The versioned question set, in file order. Fails on a form or role the taxonomy lacks."""
    data = json.loads(files(__name__).joinpath("d1_questions.json").read_text(encoding="utf-8"))
    questions = []
    for q in data["questions"]:
        if q["form"] not in get_args(Form) or q["role"] not in get_args(Role):
            raise ValueError(f"{q['id']}: unknown form {q['form']!r} or role {q['role']!r}")
        questions.append(
            Question(
                id=q["id"],
                strategy=q["strategy"],
                form=q["form"],
                role=q["role"],
                spec=MappingProxyType(dict(q["d1"])),
            )
        )
    return QuestionSet(version=data["version"], questions=tuple(questions))
