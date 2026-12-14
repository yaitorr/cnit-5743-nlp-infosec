"""Where a run happened, for the sweep's ``meta.pins``: short tokens only, never a path."""

import platform
import sys
from collections.abc import Iterable
from importlib.metadata import version
from pathlib import Path

# TODO(TASK-26, TASK-27): rename once A and B are retired and the environments are consolidated.
ENVIRONMENTS = {".venv-sentinel": "A", ".venv-d1": "d1"}
"""Virtual environments named by their directory. Environment B is ``envs/spike-b``
(decision-32)."""

FIXED_KEYS = frozenset({"environment", "python", "platform", "torch_threads"})


def environment_pins(packages: Iterable[str]) -> dict[str, str | int]:
    """The environment (``A``, ``B``, ``d1`` or ``other``), Python, platform, and each of
    ``packages`` at its installed version (by distribution name). With ``torch`` among them, also
    torch's thread count, which changes the order of float sums and so the last bits of a score.

    The environment is read from ``sys.prefix``, which is never recorded: it names the user. Only
    installed distributions can be pinned here; a model's commit (d1's, the encoder's) is a pin
    the run adds itself. Raises ``ValueError`` for a package named like a fixed key.
    """
    packages = tuple(packages)
    if clash := FIXED_KEYS.intersection(packages):
        raise ValueError(f"package names {sorted(clash)} would overwrite fixed pins")
    prefix = Path(sys.prefix)
    environment = ENVIRONMENTS.get(prefix.name) or ("B" if "spike-b" in prefix.parts else "other")
    pins: dict[str, str | int] = {
        "environment": environment,
        "python": platform.python_version(),
        "platform": f"{platform.system()}-{platform.release()}-{platform.machine()}",
    }
    if "torch" in packages:
        import torch

        pins["torch_threads"] = torch.get_num_threads()
    return pins | {name: version(name) for name in packages}
