"""Load a file from ``scripts/`` as a module. ``scripts/`` is not a package."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load_script(name: str) -> ModuleType:
    """Import ``scripts/<name>.py`` fresh. The scripts defer heavy imports, so this is cheap.

    Python puts a script's own directory on ``sys.path`` when it runs one, which is how the fetch
    scripts find their sibling ``_hf_pin``. Loading by path does not, so do the same here.
    """
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
