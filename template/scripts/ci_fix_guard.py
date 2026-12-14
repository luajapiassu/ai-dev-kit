"""Guarda do bot de CI (.github/workflows/corrigir-ci.yml).

Lê `git diff --cached --name-status` no stdin e sai com 1 se o bot fez mais do que
modificar arquivos que o formatador do repo toca (`.ai-kit.toml` [ci_bot].fix_suffixes).
Roda num passo que o bot não edita, com a versão da main: vale mesmo se o formatador (ou o
PR) fizer algo inesperado. Why: docs/adr/2026-12-14-bot-corrige-ci.md.
"""

from __future__ import annotations

import sys

import kit_config


def violations(changes: list[tuple[str, str]], cfg: dict) -> list[str]:
    bot = cfg["ci_bot"]
    out = []
    if len(changes) > bot["max_files"]:
        out.append(f"{len(changes)} files changed (max {bot['max_files']})")
    for status, path in changes:
        if status != "M":
            out.append(f"{path}: status {status} (the bot only modifies files)")
        elif not path.endswith(tuple(bot["fix_suffixes"])):
            out.append(f"{path}: not one of {bot['fix_suffixes']}")
        elif path.startswith(tuple(bot["protected"])):
            out.append(f"{path}: protected path")
    return out


def main() -> int:
    changes = [tuple(line.split("\t", 1)) for line in sys.stdin.read().splitlines() if line]
    found = violations(changes, kit_config.load())
    for v in found:
        print(f"ci_fix_guard: {v}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
