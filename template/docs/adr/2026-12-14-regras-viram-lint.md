# Regras mecânicas viram lint, com catraca para o que já existe

Date: 2026-12-14
Status: accepted

## Context
Regra que só existe em prosa (`AGENTS.md`) é descumprida sem ninguém ver, e todo texto de
instrução custa contexto em toda sessão de agente. Ligar um lint novo num repo antigo
esbarra nas violações que já existem.

## Alternatives considered
- **Corrigir tudo antes de ligar o lint**: PR grande e arriscado para uma mudança de
  ferramenta.
- **Isenção por arquivo**: o arquivo isento ganha violação nova sem ninguém ver.
- **Lint só avisando**: o aviso novo some no meio dos antigos.

## Decision
- Regra mecânica vira lint do repo; uso antigo leva supressão na linha (não por arquivo).
- A contagem de supressões e de violações conhecidas é uma catraca (`[[ratchet]]` no
  `.ai-kit.toml`, checada por `scripts/ci_contracts.py`): passar do teto falha; ficar
  abaixo também falha, pedindo para baixar o teto. Fronteira entre camadas é uma catraca
  com `paths` restrito à camada.
- A prosa no `AGENTS.md` vira uma linha apontando para o lint.

## Consequences
- Código novo que viola a regra falha no CI com a mensagem do lint.
- Corrigir um uso antigo exige baixar o teto no mesmo PR; acrescentar supressão aparece no
  diff do `.ai-kit.toml` e precisa de justificativa.
