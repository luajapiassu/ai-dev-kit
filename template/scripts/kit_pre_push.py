"""Pre-push: as guardas do kit e depois as checagens do repo ([[pre_push]] no .ai-kit.toml).

Rápido e por caminho: uma checagem com `when` só roda se algum arquivo alterado em relação
à main casar o regex. Sem merge-base com a main, roda tudo (melhor lento que calado).
Para no primeiro erro. O CI repete tudo; isto só adianta o aviso.

    python3 scripts/kit_pre_push.py      (chamado por .githooks/pre-push)
"""

from __future__ import annotations

import re
import subprocess
import sys

import kit_config


def selected(checks: list[dict], changed: list[str] | None) -> list[dict]:
    return [
        c
        for c in checks
        if changed is None or "when" not in c or any(re.search(c["when"], f) for f in changed)
    ]


def _git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=kit_config.ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # acentos no console do Windows
    cfg = kit_config.load()
    base = _git("merge-base", "HEAD", f"origin/{cfg['main_branch']}")
    changed = _git("diff", "--name-only", base, "HEAD").splitlines() if base else None
    if not base:
        print(f"aviso: sem merge-base com origin/{cfg['main_branch']}: rodando tudo")
    py = f'"{sys.executable}"'
    checks = [
        *([{"name": "diff guard", "run": f"{py} scripts/ci_diff_guard.py {base}"}] if base else []),
        {"name": "contracts", "run": f"{py} scripts/ci_contracts.py"},
        *selected(cfg["pre_push"], changed),
    ]
    for c in checks:
        print(f"[pre-push] {c['name']}", flush=True)
        if subprocess.run(c["run"], shell=True, cwd=kit_config.ROOT).returncode != 0:
            print(f"pre-push falhou em '{c['name']}'. Emergência: git push --no-verify")
            return 1
    print("pre-push ok.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
