# Duplicidade de função checada pelo copy-paste-check (cpcheck), obrigatório

Date: 2026-12-14
Status: accepted

## Context
Agentes recriam funções que já existem com outro nome, e as cópias divergem com o tempo
(um parâmetro de cálculo, um feriado). Sem revisão humana, a duplicata só aparece quando os
números de duas telas discordam.

## Alternatives considered
- **Hook por nome da função**: muito falso positivo e não pega cópia com outro nome.
- **Subagente LLM com grep a cada função**: caro, lento e instável.
- **Job no CI**: exige índice e chamada de LLM no runner.

## Decision
- O cpcheck é pré-requisito do repo (instalação no `.cpcheck.toml`).
- Antes de escrever função nova: `cpcheck ask` (sem LLM), regra no `AGENTS.md`.
- Hook versionado `cpcheck hook` (Pre e PostToolUse em Write/Edit) avisa duplicata ao
  editar; `CPCHECK_MODE=warn` no `.claude/settings.json`.
- `/pr-review` roda `cpcheck review --base origin/<main>`; cada achado vira 🟡 (reusar a
  existente ou renomear deixando a diferença explícita). Sem cpcheck instalado, o passo é
  🔴 pendente: instalar.
- O índice (`.cpcheck/`) é local e fica fora do git.

## Consequences
- Quem não instalou vê erro do hook a cada edição: é o lembrete de instalar.
- O `review` faz 2 chamadas curtas a um modelo pequeno por PR; hook e `ask` não usam LLM.
- Cobertura por linguagem segue a do cpcheck.
