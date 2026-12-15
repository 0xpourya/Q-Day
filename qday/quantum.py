"""Loads the Q# project once and exposes its callables."""

from pathlib import Path

import qdk
from qdk import qsharp

PROJECT_ROOT = Path(__file__).resolve().parent.parent

_loaded = False


def init(extra_sources: list[Path] | None = None):
    """Compiles the Q# project (once) and evaluates optional extra Q# files."""
    global _loaded
    if not _loaded:
        qsharp.init(project_root=str(PROJECT_ROOT))
        _loaded = True
    for src in extra_sources or []:
        qsharp.eval(Path(src).read_text(encoding="utf-8"))
    return qdk.code


def code():
    return init()
