"""CI: contratos entre texto e repo que ninguém mais confere.

- ADRs nomeados AAAA-MM-DD-titulo.md (os antigos ficam em [contracts].legacy_adrs);
- todo caminho citado entre crases num doc de agente (AGENTS.md, CLAUDE.md, skills,
  ONBOARDING.md, template de PR) existe: um rename deixa o caminho velho na instrução;
- receitas da skill verify-web (se [contracts].features_dir) com H1 + as seções fixas;
- arquivo de teste fora de [contracts].test_roots, que o CI nunca rodaria;
- catracas ([[ratchet]]): a contagem de um padrão só desce.

Why: docs/adr/2026-12-14-testes-de-contrato.md e docs/adr/2026-12-14-regras-viram-lint.md.

    python3 scripts/ci_contracts.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import kit_config

ADR_DATED = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.md$")
AGENT_DOC_GLOBS = [
    "*AGENTS.md",  # pathspec do git: * também casa "/" e vazio (a raiz entra)
    "*CLAUDE.md",
    ".claude/skills/*.md",
    ".cursor/skills/*.md",
    "ONBOARDING.md",
    ".github/pull_request_template.md",
]
SKIP_DIRS = {"node_modules", ".venv", ".git", ".next", ".worktrees"}
PATH_TOKEN = re.compile(
    r"`([\w.\-/]+/[\w.\-]+\.(?:py|md|ts|tsx|js|yml|yaml|toml|sh|sql|txt|json|mjs|ini))`"
)


def ls_files(root: Path, *pathspecs: str) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", *pathspecs],
        cwd=root, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout  # fmt: skip
    return [p for p in out.split("\0") if p and (root / p).is_file()]


def adr_name_problems(names: list[str], legacy: list[str]) -> list[str]:
    return [n for n in names if n != "README.md" and not ADR_DATED.match(n) and n not in legacy]


def missing_paths(doc: Path, text: str, root: Path, bases: list[str]) -> list[str]:
    """Caminhos citados entre crases que não existem em nenhuma das bases."""
    dirs = [root, doc.parent, doc.parent.parent, *(root / b for b in bases)]
    return sorted(
        {
            cited
            for cited in PATH_TOKEN.findall(text)
            # /tmp/..., ~/...: caminho na máquina de quem roda, não arquivo do repo
            if not cited.startswith(("/", "~")) and not any((d / cited).exists() for d in dirs)
        }
    )


def feature_problems(text: str, sections: list[str]) -> list[str]:
    lines = text.splitlines()
    problems = []
    if not lines or not lines[0].startswith("# "):
        problems.append("first line is not an H1")
    h2 = [ln[3:].strip() for ln in lines if ln.startswith("## ")]
    if h2 != sections:
        problems.append(f"H2 sections are {h2}, expected {sections}")
    return problems


def stray_tests(root: Path, globs: list[str], roots: list[str]) -> list[str]:
    if not globs:
        return []
    return sorted(f for f in ls_files(root, *globs) if not f.startswith(tuple(roots)))


def ratchet_problems(root: Path, rules: list[dict]) -> list[str]:
    problems = []
    for rule in rules:
        pattern = re.compile(rule["pattern"])
        n = sum(
            1
            for f in ls_files(root, *rule["paths"])
            for line in (root / f).read_text(encoding="utf-8", errors="replace").splitlines()
            if pattern.search(line)
        )
        name, ceiling = rule["name"], rule["ceiling"]
        if n > ceiling:
            problems.append(f"ratchet '{name}': {n} lines (limit {ceiling}). Fix the code instead.")
        elif n < ceiling:
            problems.append(f"ratchet '{name}': {ceiling - n} fixed, nice. Lower the ceiling to {n}.")
    return problems


def check_repo(root: Path, cfg: dict) -> list[str]:
    c = cfg["contracts"]
    found = []

    adr_dir = root / c["adr_dir"]
    if adr_dir.is_dir():
        names = sorted(p.name for p in adr_dir.glob("*.md"))
        found += [
            f"{c['adr_dir']}/{n}: name new ADRs AAAA-MM-DD-short-title.md"
            for n in adr_name_problems(names, c["legacy_adrs"])
        ]

    elsewhere = {tuple(e.split("::", 1)) for e in c["cited_elsewhere"]}
    for rel in ls_files(root, *AGENT_DOC_GLOBS):
        if SKIP_DIRS.intersection(Path(rel).parts):
            continue
        for path in missing_paths(root / rel, (root / rel).read_text(encoding="utf-8"), root, c["path_bases"]):
            if (rel, path) not in elsewhere:
                found.append(f"{rel}: cites `{path}`, which does not exist (renamed? fix the doc)")
    for doc, path in sorted(elsewhere):
        if not (root / doc).is_file() or path not in (root / doc).read_text(encoding="utf-8"):
            found.append(f"cited_elsewhere '{doc}::{path}' is no longer cited: delete it")

    if c["features_dir"]:
        for f in sorted((root / c["features_dir"]).glob("*.md")):
            if f.name != "README.md":
                for p in feature_problems(f.read_text(encoding="utf-8"), c["feature_sections"]):
                    found.append(f"{c['features_dir']}/{f.name}: {p}")

    found += [f"{f}: test file CI never runs (move under {c['test_roots']})"
              for f in stray_tests(root, c["test_globs"], c["test_roots"])]  # fmt: skip
    found += ratchet_problems(root, cfg["ratchet"])
    return found


def main() -> int:
    found = check_repo(kit_config.ROOT, kit_config.load())
    for problem in found:
        print(f"::error::{problem}")
    print(f"Contracts: {len(found)} problem(s)." if found else "Contracts: ok.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
