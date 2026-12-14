"""Contratos que ligam texto e repo: ADRs, caminhos citados, receitas, testes coletados, catracas."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import TEMPLATE

import ci_contracts as cc
import kit_config


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-b", "main")
    return tmp_path


def _write(repo: Path, rel: str, text: str = "x\n") -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(repo, "add", rel)


def _cfg(**contracts) -> dict:
    cfg = kit_config.load(Path("/nao-existe"))
    cfg["contracts"] = {**cfg["contracts"], **contracts}
    return cfg


def test_adr_names():
    names = ["README.md", "2026-12-10-testes-de-contrato.md", "0001-antigo.md", "2026-12-10_X.md"]
    assert cc.adr_name_problems(names, legacy=["0001-antigo.md"]) == ["2026-12-10_X.md"]


def test_missing_paths_resolve_against_root_doc_folder_and_bases(repo: Path):
    _write(repo, "app/web/lib/x.ts")
    _write(repo, "docs/a.md")
    text = "veja `lib/x.ts`, `docs/a.md`, `sumiu/b.py`, `/tmp/c.py`, `~/d.md`"
    assert cc.missing_paths(repo / "AGENTS.md", text, repo, ["app/web"]) == ["sumiu/b.py"]


def test_feature_sections():
    sections = ["A", "B"]
    assert cc.feature_problems("# T\n\n## A\n\n## B\n", sections) == []
    assert cc.feature_problems("## A\n## B\n", sections) == ["first line is not an H1"]
    assert cc.feature_problems("# T\n## B\n## A\n", sections)


def test_stray_tests(repo: Path):
    _write(repo, "tests/test_ok.py")
    _write(repo, "src/x.test.ts")
    _write(repo, "pocs/test_solto.py")
    strays = cc.stray_tests(repo, ["*test_*.py", "*.test.ts"], ["tests/", "src/"])
    assert strays == ["pocs/test_solto.py"]


def test_ratchet_counts_and_tells_both_ways(repo: Path):
    _write(repo, "a.py", "print(1)  # noqa: T201\nx = 1\n")
    _write(repo, "pkg/b.py", "print(2)  # noqa: T201\n")
    _write(repo, "c.ts", "// noqa: T201\n")
    rule = {"name": "noqa print", "pattern": r"noqa:.*\bT201\b", "paths": ["*.py"], "ceiling": 2}
    assert cc.ratchet_problems(repo, [rule]) == []
    assert "limit 1" in cc.ratchet_problems(repo, [{**rule, "ceiling": 1}])[0]
    assert "Lower the ceiling to 2" in cc.ratchet_problems(repo, [{**rule, "ceiling": 3}])[0]


def test_ratchet_paths_scope_a_layer(repo: Path):
    _write(repo, "shared/x.py", "from app import y\n")
    _write(repo, "app/z.py", "from app import y\n")
    rule = {"name": "shared importa app", "pattern": r"^\s*(from|import)\s+app\b",
            "paths": ["shared/**/*.py", "shared/*.py"], "ceiling": 1}  # fmt: skip
    assert cc.ratchet_problems(repo, [rule]) == []


def test_check_repo_puts_it_together(repo: Path):
    _write(repo, "AGENTS.md", "regras em `docs/nao-existe.md`\n")
    _write(repo, "docs/adr/2026-01-01-ok.md")
    _write(repo, "docs/adr/ruim.md")
    _write(repo, "pocs/test_x.py")
    cfg = _cfg(test_globs=["*test_*.py"], test_roots=["tests/"])
    found = cc.check_repo(repo, cfg)
    assert any("docs/nao-existe.md" in f for f in found)
    assert any("ruim.md" in f for f in found)
    assert any("pocs/test_x.py" in f for f in found)


def test_cited_elsewhere_must_still_be_cited(repo: Path):
    _write(repo, "AGENTS.md", "o blob `estado/cache.json`\n")
    ok = _cfg(cited_elsewhere=["AGENTS.md::estado/cache.json"])
    assert cc.check_repo(repo, ok) == []
    stale = _cfg(cited_elsewhere=["AGENTS.md::estado/cache.json", "AGENTS.md::velho/x.py"])
    assert any("velho/x.py" in f for f in cc.check_repo(repo, stale))


def test_template_passes_its_own_contracts(tmp_path: Path):
    # O que o install copia já nasce verde: todo caminho citado nas skills e docs existe.
    _git(tmp_path, "init", "-b", "main")
    subprocess.run(
        [sys.executable, str(TEMPLATE.parent / "install.py"), str(tmp_path)],
        check=True, capture_output=True,
    )  # fmt: skip
    _git(tmp_path, "add", "-A")
    assert cc.check_repo(tmp_path, kit_config.load(tmp_path)) == []
