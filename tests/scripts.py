"""Load a file from ``scripts/`` as a module. ``scripts/`` is not a package."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load_script(name: str) -> ModuleType:
    """Import ``scripts/<name>.py`` fresh. The scripts defer heavy imports, so this is cheap.

    Python puts a script's own directory on ``sys.path`` when it runs one, which is how the fetch
    scripts find their sibling ``_hf_pin``. Loading by path does not, so do the same here, but
    only while the script loads, so nothing in ``scripts/`` can shadow a library afterwards. The
    module is registered in ``sys.modules`` while it executes, because ``@dataclass`` looks its
    module up there.
    """
    sys.path.insert(0, str(SCRIPTS))
    previous = sys.modules.get(name)
    before = set(sys.modules)
    try:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(SCRIPTS))
        # Siblings the script imported at load time (``import fetch_encoder``) go too.
        for sibling in set(sys.modules) - before - {name}:
            if Path(getattr(sys.modules[sibling], "__file__", None) or "").parent == SCRIPTS:
                del sys.modules[sibling]
        if previous is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous
    return module
