# Hook do Claude Code exige /pr-review antes de abrir o PR

Date: 2026-12-14
Status: accepted

## Context
Sem revisão humana, a revisão pré-PR é a skill `/pr-review`. Como instrução em texto, o
agente pode abrir o PR sem rodá-la e nada impede.

## Alternatives considered
- **Só a instrução no `CLAUDE.md`**: é o que falha.
- **Check no CI**: o CI não sabe se a skill rodou, e quem não usa Claude Code ficaria preso.
- **Marca pelo hash do commit**: cada ajuste pós-review obrigaria a rodar tudo de novo.

## Decision
`.claude/settings.json` + `.claude/hooks/pr_review_gate.py`:
- `PostToolUse` na Skill `pr-review` e `/pr-review` digitado gravam a branch em
  `<git-dir>/pr-review-ok` (um por worktree, fora do repo). HEAD destacado nunca passa.
- `PreToolUse` em Bash/PowerShell nega `gh pr create` e `gh pr ready` se a marca não for da
  branch atual. Draft passa: o review vale na saída do draft.
- Também nega `gh pr create` cuja descrição não responde "Instruções de agente" e lista os
  `AGENTS.md` que governam o diff.

## Consequences
- Vale só para o Claude Code; Cursor e PR aberto à mão ficam com o CI.
- É trava contra esquecer, não prova de revisão: commits depois do review não pedem outro.
- Precisa de `python` no PATH; sem ele o hook dá erro não bloqueante.
