"""Hook do Claude Code: `gh pr create` / `gh pr ready` só depois do /pr-review na branch,
e `gh pr create` só com a seção "Instruções de agente" respondida."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import TEMPLATE

GATE = TEMPLATE / ".claude" / "hooks" / "pr_review_gate.py"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


# Descrição inline que responde a seção: com ela o PR só depende do /pr-review.
PR = 'gh pr create --title t --body "## Instruções de agente\nsem mudança: só testa o hook"'


def _run(payload: dict, gate: Path = GATE) -> dict | None:
    out = subprocess.run(
        [sys.executable, str(gate)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)["hookSpecificOutput"] if out.strip() else None


def _hook(payload: dict) -> str | None:
    out = _run(payload)
    return out["permissionDecision"] if out else None


def _pre(repo: Path, command: str) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": str(repo),
        "tool_input": {"command": command},
    }


def _shell(repo: Path, command: str) -> str | None:
    return _hook(_pre(repo, command))


def _reason(repo: Path, command: str) -> str:
    out = _run(_pre(repo, command))
    assert out and out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


def _review(repo: Path) -> None:
    _hook(
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "Skill",
            "cwd": str(repo),
            "tool_input": {"skill": "pr-review"},
        }
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-b", "feat/x")
    # O runner do CI não tem user.name/email: sem isso o `git commit` falha (128).
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "user.email", "t@t")
    return tmp_path


@pytest.mark.parametrize(
    "command",
    [
        "gh pr create --title t",
        "gh pr ready 12",
        "cd .worktrees/x && gh pr create --title t",
        "git push; if ($?) { gh pr create --title t }",
        "GH_REPO=org/r gh pr create --title t",
        "gh -R org/r pr create --title t",
        "echo $(gh pr create --title t)",
        "gh pr create --draft --title t && gh pr ready",
        "gh pr create --title t --body 'vira --draft depois'",
    ],
)
def test_pr_without_review_is_denied(repo: Path, command: str) -> None:
    assert _shell(repo, command) == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "gh pr create --draft --title t",
        "gh pr create -d --title wip",
        "gh pr ready 12 --undo",
        "git status",
        "git commit -m 'hook\n\ngh pr create / gh pr ready só com review'",  # texto, não comando
    ],
)
def test_draft_and_other_commands_pass(repo: Path, command: str) -> None:
    assert _shell(repo, command) is None


def test_pr_after_review_passes(repo: Path) -> None:
    _review(repo)
    assert _shell(repo, PR) is None


def test_review_of_another_branch_does_not_count(repo: Path) -> None:
    _review(repo)
    _git(repo, "checkout", "-b", "feat/y")
    assert _shell(repo, "gh pr create --title t") == "deny"


def test_other_skill_does_not_mark(repo: Path) -> None:
    _hook(
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "Skill",
            "cwd": str(repo),
            "tool_input": {"skill": "e2e-tests"},
        }
    )
    assert _shell(repo, "gh pr create --title t") == "deny"


def test_typed_slash_command_marks(repo: Path) -> None:
    _hook({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "/pr-review high"})
    assert _shell(repo, PR) is None


def test_other_prompt_does_not_mark(repo: Path) -> None:
    _hook({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "sobe o pr"})
    assert _shell(repo, "gh pr create --title t") == "deny"


def test_cd_into_other_checkout_uses_its_marker(repo: Path, tmp_path_factory) -> None:
    other = tmp_path_factory.mktemp("other")
    _git(other, "init", "-b", "feat/x")  # mesma branch, outro checkout, sem review
    _review(repo)
    assert _shell(repo, f'cd "{other}" && gh pr create --title t') == "deny"
    _review(other)
    assert _shell(Path("/"), f'cd "{other}" && {PR}') is None


def test_detached_head_never_passes(repo: Path) -> None:
    _git(repo, "commit", "--allow-empty", "-m", "x")
    _git(repo, "checkout", "--detach")
    _review(repo)
    assert _shell(repo, "gh pr ready 12") == "deny"


# --- Seção "Instruções de agente" (mesma regra do job Agent Docs) ---------------------


def test_pr_without_agent_docs_section_is_denied(repo: Path) -> None:
    _review(repo)
    assert "Instruções de agente" in _reason(repo, "gh pr create --title t --fill")


def test_body_file_is_read(repo: Path) -> None:
    _review(repo)
    (repo / "ok.md").write_text(
        "## Resumo\nx\n\n## Instruções de agente\natualizei tests/AGENTS.md\n", encoding="utf-8"
    )
    (repo / "vazio.md").write_text(
        "## Instruções de agente\n<!-- responda aqui -->\n## Checklist\n", encoding="utf-8"
    )
    assert _shell(repo, "gh pr create --title t --body-file ok.md") is None
    assert _shell(repo, "gh pr create -t t -F=ok.md") is None
    assert "is empty" in _reason(repo, "gh pr create --title t --body-file vazio.md")


def test_body_file_of_another_command_is_ignored(repo: Path) -> None:
    _review(repo)
    (repo / "ok.md").write_text(
        "## Instruções de agente\nsem mudança: só documentação do hook\n", encoding="utf-8"
    )
    (repo / "msg.txt").write_text("commit\n", encoding="utf-8")
    assert _shell(repo, "git commit -F ok.md && gh pr create --title t --fill") == "deny"
    assert _shell(repo, "git commit -F msg.txt && gh pr create --title t -F ok.md") is None


def test_template_and_web_pass(repo: Path) -> None:
    _review(repo)
    assert _shell(repo, "gh pr create --web") is None
    assert (
        _shell(repo, "gh pr create --title t --template .github/pull_request_template.md") is None
    )


def test_short_sem_mudanca_is_denied(repo: Path) -> None:
    _review(repo)
    (repo / "curto.md").write_text("## Instruções de agente\nsem mudança\n", encoding="utf-8")
    assert "needs a reason" in _reason(repo, "gh pr create --title t --body-file curto.md")


def test_heredoc_body_is_checked(repo: Path) -> None:
    _review(repo)
    heredoc = "gh pr create --title t --body \"$(cat <<'EOF'\n## Resumo\nx\n\n## Instruções de agente\n{}\nEOF\n)\""
    assert _shell(repo, heredoc.format("atualizei database/AGENTS.md")) is None
    assert "is empty" in _reason(repo, heredoc.format("<!-- nada -->"))


def test_unreadable_inline_section_is_left_to_ci(repo: Path) -> None:
    # Uma linha só com \n literal: a seção está lá, mas não dá para recortar; o CI confere.
    _review(repo)
    assert _shell(repo, PR) is None


def test_reason_lists_governing_agents_md(repo: Path) -> None:
    (repo / "AGENTS.md").write_text("raiz\n", encoding="utf-8")
    (repo / "db").mkdir()
    (repo / "db" / "AGENTS.md").write_text("db\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "base")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    (repo / "db" / "m.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "muda db")
    _review(repo)
    reason = _reason(repo, "gh pr create --title t --fill")
    assert "db/AGENTS.md, AGENTS.md" in reason


def test_draft_skips_the_section_check(repo: Path) -> None:
    assert _shell(repo, "gh pr create --draft --title t --fill") is None


def test_powershell_here_string_body_is_checked(repo: Path) -> None:
    _review(repo)
    cmd = "gh pr create --title t --body @'\n## Instruções de agente\n{}\n'@"
    assert _shell(repo, cmd.format("sem mudança: só o hook de PR mudou")) is None
    assert "is empty" in _reason(repo, cmd.format(""))


def test_body_piped_from_heredoc(repo: Path) -> None:
    _review(repo)
    cmd = "cat <<'EOF' | gh pr create --title t -F -\n## Instruções de agente\n{}\nEOF"
    assert _shell(repo, cmd.format("atualizei apps/api/AGENTS.md")) is None
    assert "is empty" in _reason(repo, cmd.format(""))


def test_body_file_paths_as_the_shell_sees_them(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _review(repo)
    body = repo / "corpo.md"
    body.write_text(
        "## Instruções de agente\nsem mudança: só o hook de PR mudou\n", encoding="utf-8"
    )
    monkeypatch.setenv("PR_BODY_DIR", str(repo))
    assert _shell(repo, "gh pr create --title t --body-file $PR_BODY_DIR/corpo.md") is None
    assert _shell(repo, f'gh pr create --title t --body-file "{body}"') is None
    if os.name == "nt":  # Git Bash: /c/Users/... é C:/Users/...
        posix = "/" + body.drive[0].lower() + body.as_posix()[2:]
        assert _shell(repo, f"gh pr create --title t --body-file {posix}") is None
    # Caminho que não dá para resolver: não nega (o CI confere a descrição).
    assert _shell(repo, "gh pr create --title t --body-file nao/existe.md") is None


def test_flag_inside_quoted_title_is_ignored(repo: Path) -> None:
    _review(repo)
    (repo / "b.md").write_text(
        "## Instruções de agente\natualizei tests/AGENTS.md\n", encoding="utf-8"
    )
    assert _shell(repo, 'gh pr create --title "tira o -F x" --body-file b.md') is None


def test_main_branch_comes_from_the_config(repo: Path) -> None:
    # Gate instalado no próprio repo: lê o .ai-kit.toml de lá.
    subprocess.run([sys.executable, str(TEMPLATE.parent / "install.py"), str(repo)], check=True,
                   capture_output=True)  # fmt: skip
    (repo / ".ai-kit.toml").write_text('main_branch = "trunk"\n', encoding="utf-8")
    (repo / "db").mkdir()
    (repo / "db" / "AGENTS.md").write_text("db\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "base")
    _git(repo, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    (repo / "db" / "m.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "muda db")
    gate = repo / ".claude" / "hooks" / "pr_review_gate.py"
    _run({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "/pr-review"}, gate)
    out = _run(_pre(repo, "gh pr create --title t --fill"), gate)
    assert out and "db/AGENTS.md" in out["permissionDecisionReason"]
