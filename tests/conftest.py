import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def qs():
    from qday.quantum import init

    return init([ROOT / "tests" / "Harness.qs"])
