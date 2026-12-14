"""Os testes rodam contra template/ (o que o install copia para o repo alvo)."""

import os
import sys
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
sys.path.insert(0, str(TEMPLATE / "scripts"))


@pytest.fixture(autouse=True)
def _no_git_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Num pre-push o git exporta GIT_DIR: sem isso o `git` dos repos temporários age no repo real.
    for key in [k for k in os.environ if k.startswith("GIT_")]:
        monkeypatch.delenv(key)
