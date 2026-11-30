import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """No test reads the real .env or writes into the repo's downloads/."""
    for key in list(__import__("os").environ):
        if key.startswith("SHOPDY_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("PRODUCT_CLONE_ENV_FILE", str(tmp_path / "test.env"))
    monkeypatch.setenv("PRODUCT_CLONE_JOBS", str(tmp_path / "jobs"))
    return tmp_path
