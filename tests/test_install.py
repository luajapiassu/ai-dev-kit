from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import TEMPLATE

INSTALL = TEMPLATE.parent / "install.py"


def _install(target: Path) -> str:
    out = subprocess.run(
        [sys.executable, str(INSTALL), str(target)], capture_output=True, text=True, encoding="utf-8",
        check=True,
    )
    return out.stdout


def test_copies_the_template(tmp_path: Path):
    _install(tmp_path)
    assert (tmp_path / ".ai-kit.toml").is_file()
    assert (tmp_path / ".claude" / "hooks" / "pr_review_gate.py").is_file()
    assert (tmp_path / "scripts" / "ci_contracts.py").is_file()


def test_never_overwrites_and_says_what_to_merge(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text("regras do time\n", encoding="utf-8")
    out = _install(tmp_path)
    assert (tmp_path / "AGENTS.md").read_text(encoding="utf-8") == "regras do time\n"
    assert "AGENTS.md" in out and "juntar à mão" in out


def test_gitignore_gets_the_kit_lines_once(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    _install(tmp_path)
    _install(tmp_path)
    lines = (tmp_path / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert lines.count(".cpcheck/") == 1 and lines[0] == "node_modules/"
