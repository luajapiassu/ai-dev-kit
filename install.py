"""Copia o AI Dev Kit (template/) para um repo. Nunca sobrescreve: arquivo que já existe
é listado para juntar à mão.

    python install.py <caminho-do-repo>
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "template"
GITIGNORE = [".cpcheck/", ".claude/settings.local.json", "CLAUDE.local.md"]

NEXT_STEPS = """
Próximos passos (uma vez por repo):
  1. Preencha .ai-kit.toml (prod_patterns, test_roots, pre_push, portas) e o AGENTS.md.
  2. Pre-push: git config core.hooksPath .githooks   (cada pessoa, no seu clone)
  3. cpcheck (obrigatório):
     uv tool install "copy-paste-check[formula] @ git+https://github.com/luajapiassu/copy-paste-check"
  4. GitHub: branch protection da main exigindo só o check "CI Gate";
     secret CI_FIX_TOKEN (PAT com contents:write) para o bot de CI.
  5. Abra o primeiro PR com o kit: o próprio CI confere o que foi instalado.
"""


def main(target: Path) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # acentos no console do Windows
    copied, existing = [], []
    for src in sorted(p for p in TEMPLATE.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        rel = src.relative_to(TEMPLATE)
        dst = target / rel
        if dst.exists():
            existing.append(rel.as_posix())
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(rel.as_posix())

    ignore = target / ".gitignore"
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.exists() else []
    missing = [line for line in GITIGNORE if line not in lines]
    if missing:
        ignore.write_text("\n".join([*lines, *missing]) + "\n", encoding="utf-8")

    print(f"Copiados {len(copied)} arquivos para {target}.")
    if existing:
        print("Já existiam (nada foi sobrescrito), juntar à mão com o do kit:")
        for rel in existing:
            print(f"  {rel}")
    print(NEXT_STEPS)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
