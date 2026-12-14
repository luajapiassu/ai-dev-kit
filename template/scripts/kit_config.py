"""Configuração do AI Dev Kit: `.ai-kit.toml` na raiz do repo, por cima de DEFAULTS.

Cada seção do arquivo substitui as chaves que cita e mantém as outras. Chave desconhecida
é erro: um typo calado deixaria uma guarda desligada sem ninguém ver.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # scripts/ fica na raiz do repo

DEFAULTS: dict = {
    "main_branch": "main",
    "agent_docs": {
        "heading": "## Instruções de agente",
        "no_change": "sem mudança",
        "min_reason": 10,
        "instruction_files": ["ONBOARDING.md", ".github/pull_request_template.md"],
        "instruction_prefixes": [".claude/skills/", ".cursor/skills/", ".cursor/rules/"],
    },
    "diff_guard": {"prod_patterns": [], "skip_files": []},
    "contracts": {
        "adr_dir": "docs/adr",
        "legacy_adrs": [],
        "path_bases": [],
        "cited_elsewhere": [],
        "features_dir": "",
        "feature_sections": [
            "Sub-features",
            "Como chegar (visão do usuário)",
            "Como dirigir",
            "Pegadinhas",
        ],
        "test_globs": [],
        "test_roots": [],
    },
    "ratchet": [],
    "pre_push": [],
    "ci_bot": {
        "autofix": [],
        "fix_suffixes": [".py"],
        "protected": [".github/", ".githooks/"],
        "max_files": 50,
    },
    "dev_servers": {"ports": []},
}


def load(root: Path | str = ROOT) -> dict:
    path = Path(root) / ".ai-kit.toml"
    user = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    unknown = [k for k in user if k not in DEFAULTS]
    unknown += [
        f"{section}.{k}"
        for section, value in user.items()
        if isinstance(DEFAULTS.get(section), dict)
        for k in value
        if k not in DEFAULTS[section]
    ]
    if unknown:
        raise SystemExit(f"{path}: chave desconhecida {unknown}")
    return {
        k: {**v, **user.get(k, {})} if isinstance(v, dict) else user.get(k, v)
        for k, v in DEFAULTS.items()
    }
