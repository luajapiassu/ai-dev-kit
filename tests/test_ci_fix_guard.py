"""O bot de CI só pode modificar arquivos que o formatador do repo toca; o resto é recusado."""

from __future__ import annotations

import subprocess
import sys

import pytest
from conftest import TEMPLATE

import kit_config
from ci_fix_guard import violations

CFG = kit_config.load()  # fix_suffixes = [".py"], max_files = 50


def test_only_modified_files_with_the_formatter_suffix_pass():
    assert violations([("M", "app/api.py"), ("M", "tests/test_x.py")], CFG) == []


@pytest.mark.parametrize(
    "change",
    [
        ("A", "scripts/new.py"),  # formatador não cria arquivo
        ("D", "tests/test_x.py"),  # apagar teste é como um CI vermelho fica verde
        ("R100", "a.py"),
        ("M", "pyproject.toml"),
        ("M", ".github/workflows/ci.yml"),
        ("M", ".githooks/pre-push"),
        ("M", ".github/x.py"),  # caminho protegido, mesmo com o sufixo certo
        ("M", "web/page.tsx"),
    ],
)
def test_anything_else_is_refused(change):
    assert violations([change], CFG) != []


def test_too_many_files_is_refused():
    many = [("M", f"pkg/m{i}.py") for i in range(CFG["ci_bot"]["max_files"] + 1)]
    assert violations(many, CFG) != []


def test_suffixes_come_from_the_config():
    cfg = {**CFG, "ci_bot": {**CFG["ci_bot"], "fix_suffixes": [".ts", ".tsx"]}}
    assert violations([("M", "web/page.tsx")], cfg) == []
    assert violations([("M", "app/api.py")], cfg) != []


def test_cli_reads_name_status_from_stdin():
    guard = TEMPLATE / "scripts" / "ci_fix_guard.py"
    run = lambda text: subprocess.run(  # noqa: E731
        [sys.executable, str(guard)], input=text, capture_output=True, text=True
    )
    assert run("M\tapp/x.py\n").returncode == 0
    bad = run("D\ttests/test_x.py\n")
    assert bad.returncode == 1 and "tests/test_x.py" in bad.stderr
