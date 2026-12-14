"""Hook do Claude Code: `gh pr create` / `gh pr ready` só depois do /pr-review na branch.

Marca: a branch revisada em <git-dir>/pr-review-ok (um por worktree), gravada quando a
Skill pr-review roda (PostToolUse) ou quando a pessoa digita /pr-review (UserPromptSubmit).
PreToolUse(Bash|PowerShell) nega o PR se a marca não for da branch atual. Draft passa.
Por quê: docs/adr/2026-12-14-hook-pr-review-antes-do-pr.md.

Também nega `gh pr create` cuja descrição não responde "Instruções de agente" (mesma regra
do job Agent Docs do CI, `scripts/ci_agent_docs.py`) e lista os AGENTS.md que regem os
arquivos alterados, para o agente reler antes de abrir o PR.
A branch principal e o cabeçalho da seção vêm do `.ai-kit.toml`.
"""

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# `gh` no início, depois de ; & | { ( $( ou de VAR=x, com flags globais (-R org/r) antes de `pr`.
# Quebra de linha não conta: em heredoc de commit, "gh pr create" é texto (comando em linha
# nova depois de outro escapa — aceito).
GH_PR = re.compile(
    r"(?:^|[;&|{(]|\$\()\s*(?:\w+=\S*\s+)*gh(?:\.exe)?(?:\s+-\S+(?:\s+[^-\s]\S*)?)*"
    r"\s+pr\s+(create|ready)\b([^;&|\n)}]*)"
)
DRAFT = re.compile(r"(?:^|\s)(?:--draft|-d|--undo)(?=\s|$)")
BODY_FILE = re.compile(r"""(?:--body-file|-F)(?:=|\s+)(?:"([^"]+)"|'([^']+)'|(\S+))""")
# O corpo vem do template (navegador / arquivo de template): a seção já está lá.
FROM_TEMPLATE = re.compile(r"(?:^|\s)(?:--web|-w|--template|-T)(?=[\s=]|$)")
HEREDOC = re.compile(r"""<<-?\s*(['"]?)(\w+)\1[^\n]*\n(?P<body>.*?)\n\s*\2\s*(?:\n|\)|$)""", re.S)
HERE_STRING = re.compile(r"""@(['"])\n(?P<body>.*?)\n\1@""", re.S)  # PowerShell @'...'@
CD = re.compile(r"""^\s*cd\s+(?:"([^"]+)"|'([^']+)'|(\S+))\s*(?:&&|;)""")

payload = json.load(sys.stdin)
event = payload.get("hook_event_name")
cwd = Path(payload.get("cwd") or ".")
tool_input = payload.get("tool_input", {})
cmd = tool_input.get("command", "")

if event == "PreToolUse":
    unquoted = re.sub(r"'[^']*'|\"[^\"]*\"", "''", cmd)
    if not any(not DRAFT.search(m.group(2)) for m in GH_PR.finditer(unquoted)):
        sys.exit(0)
    if cd := CD.match(cmd):  # `cd <checkout> && gh pr ...` vale a marca de lá
        target = cwd / next(g for g in cd.groups() if g)
        cwd = target if target.is_dir() else cwd
elif event == "PostToolUse":
    if not tool_input.get("skill", "").endswith("pr-review"):
        sys.exit(0)
elif event == "UserPromptSubmit":
    if not payload.get("prompt", "").lstrip().startswith("/pr-review"):
        sys.exit(0)
else:
    sys.exit(0)


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


git_dir = git("rev-parse", "--git-dir")
if not git_dir:
    sys.exit(0)
branch = git("branch", "--show-current")  # vazio em HEAD destacado: nunca marca nem passa
marker = cwd / git_dir / "pr-review-ok"

if event != "PreToolUse":
    if branch:
        marker.write_text(branch)
    sys.exit(0)


def deny(reason: str) -> None:
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(out))
    sys.exit(0)


def body_file_path(raw: str) -> Path:
    """O caminho como o shell veria: ~ e $VAR expandidos, /c/... do Git Bash vira C:/..."""
    raw = os.path.expandvars(os.path.expanduser(raw))
    if os.name == "nt" and (drive := re.match(r"^/([a-zA-Z])/(.*)", raw)):
        raw = f"{drive[1]}:/{drive[2]}"
    return cwd / raw


def agent_docs_reason() -> str | None:
    """Motivo para negar o `gh pr create` sem a seção "Instruções de agente", ou None."""
    creates = [
        m.group(2)
        for m in GH_PR.finditer(unquoted)
        if m.group(1) == "create" and not DRAFT.search(m.group(2))
    ]
    if not creates or any(FROM_TEMPLATE.search(args) for args in creates):
        return None
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    script = scripts / "ci_agent_docs.py"
    if not script.is_file():  # checkout sem o script: fica com o CI
        return None
    sys.path.insert(0, str(scripts))  # o ci_agent_docs importa o kit_config
    spec = importlib.util.spec_from_file_location("ci_agent_docs", script)
    docs_check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(docs_check)

    inline = True
    starts = [m.end() for m in re.finditer(r"\bpr\s+create\b", cmd)]
    after = cmd[starts[-1] :] if starts else cmd
    body = after  # --body "...": o texto está no próprio comando
    # Acha a flag fora de aspas (um "-F" no --title não conta) e lê o valor no texto original.
    masked = re.sub(
        r"'[^']*'|\"[^\"]*\"", lambda q: q[0][0] + " " * (len(q[0]) - 2) + q[0][-1], after
    )
    flag = BODY_FILE.search(masked)
    found = BODY_FILE.match(after, flag.start()) if flag else None
    piped = found and found.group(3) == "-"  # `cat <<EOF | gh pr create -F -`: corpo antes do gh
    source = cmd if piped else after
    if doc := HEREDOC.search(source) or HERE_STRING.search(source):
        body = doc.group("body")  # sem o EOF / '@ e o que vem depois
    if found and not piped:
        path = body_file_path(next(g for g in found.groups() if g))
        if not path.is_file():
            return None  # caminho que não dá para resolver daqui: fica com o CI
        body, inline = path.read_text(encoding="utf-8", errors="replace"), False
    # A seção está no comando, mas numa forma que não dá para recortar aqui: fica com o CI.
    if inline and docs_check.HEADING.lower() in body.lower() and docs_check.answer(body) is None:
        return None

    top = Path(git("rev-parse", "--show-toplevel") or cwd)
    main_branch = docs_check.CFG["main_branch"]
    changed = git("diff", "--name-only", f"origin/{main_branch}...HEAD").splitlines()
    problems = docs_check.problems(body, changed)
    if not problems:
        return None
    governing = docs_check.governing_docs(changed, lambda p: (top / p).is_file())
    return (
        "; ".join(problems)
        + ". Releia os arquivos de instrução que regem o que mudou: "
        + (", ".join(governing) or "AGENTS.md")
        + ". Atualize-os se a mudança alterou uma regra, comando, caminho ou fluxo descrito neles; "
        + f'depois responda "{docs_check.HEADING}" na descrição (de preferência via --body-file) '
        + "e repita o comando."
    )


if not branch or not marker.exists() or marker.read_text().strip() != branch:
    deny(
        f"Rode /pr-review (Skill pr-review) na branch {branch or '(HEAD destacado)'} antes de abrir o PR; depois repita o comando."
    )
if reason := agent_docs_reason():
    deny(reason)
