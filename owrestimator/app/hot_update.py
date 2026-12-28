"""Streamlit Cloud updates the files of a running app without restarting Python."""

import sys
from pathlib import Path

PACKAGE = "owrestimator"


def _last_update() -> float:
    sources = Path(__file__).parents[1].rglob("*.py")
    return max(source.stat().st_mtime for source in sources)


_loaded_version = _last_update()


def forget_outdated_modules() -> None:
    """Let the next imports read the updated files, all of them or none."""
    if _last_update() == _loaded_version:
        return
    for name in list(sys.modules):
        if name == PACKAGE or name.startswith(f"{PACKAGE}."):
            sys.modules.pop(name, None)
