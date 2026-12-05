"""The one switch that lets chat text be shown: ``GROOMING_SHOW_CHAT=1``.

Chat text is withheld by default wherever the code could otherwise show it: pytest's comparison
diff for our record types (``tests/redaction.py``) and Sentinel's DEBUG log of each text it scores
(``detectors/sentinel.py``). A person inspecting in their own terminal can turn all of them off
with this one variable; coding agents never set it (AGENTS.md, Data handling). Every reader goes
through ``show_chat()``, so the rule is the same everywhere, and a hygiene test fails if anything
reads the variable directly.
"""

import os

VARIABLE = "GROOMING_SHOW_CHAT"


def show_chat() -> bool:
    """Whether the opt-out is on: the variable is exactly ``"1"``.

    Read at call time, not import time, so a terminal session or a test can change it.
    """
    return os.environ.get(VARIABLE) == "1"
