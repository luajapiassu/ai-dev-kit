from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import TEMPLATE

from kit_pre_push import selected

CHECKS = [
    {"name": "lint", "run": "x"},
    {"name": "web", "run": "y", "when": "^web/"},
]


def test_check_without_when_always_runs_and_when_filters_by_changed_path():
    assert [c["name"] for c in selected(CHECKS, ["api/a.py"])] == ["lint"]
    assert [c["name"] for c in selected(CHECKS, ["api/a.py", "web/p.tsx"])] == ["lint", "web"]


def test_without_a_base_every_check_runs():
    assert [c["name"] for c in selected(CHECKS, None)] == ["lint", "web"]


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-b", "main")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "user.email", "t@t")
    subprocess.run([sys.executable, str(TEMPLATE.parent / "install.py"), str(tmp_path)],
                   check=True, capture_output=True)  # fmt: skip
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "kit")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def _push(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "scripts/kit_pre_push.py"], cwd=repo,
                          capture_output=True, text=True)  # fmt: skip


def test_runs_kit_gates_then_repo_checks_and_stops_at_the_first_failure(repo: Path):
    (repo / ".ai-kit.toml").write_text(
        '[[pre_push]]\nname = "ok"\nrun = "git --version"\n'
        '[[pre_push]]\nname = "quebra"\nrun = "git nao-existe"\n'
        '[[pre_push]]\nname = "depois"\nrun = "git --version"\n',
        encoding="utf-8",
    )
    out = _push(repo)
    assert out.returncode != 0
    order = [line for line in out.stdout.splitlines() if line.startswith("[")]
    assert [o.split("] ")[1] for o in order] == ["diff guard", "contracts", "ok", "quebra"]


def test_diff_guard_sees_the_branch_changes(repo: Path):
    (repo / "a.py").write_text('p = "C:\\\\Users\\\\fulano\\\\x"\n', encoding="utf-8")
    _git(repo, "add", "a.py")
    _git(repo, "commit", "-m", "vaza caminho")
    out = _push(repo)
    assert out.returncode != 0 and "local machine path" in out.stdout
