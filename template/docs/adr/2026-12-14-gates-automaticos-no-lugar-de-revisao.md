# Gates automáticos no lugar de revisão humana obrigatória

Date: 2026-12-14
Status: accepted

## Context
Boa parte do código é escrita por agentes e os merges são muitos por dia. Revisar cada PR
com atenção deixou de ser viável, e aprovar sem ler é pior do que admitir que a revisão não
acontece. O risco que a revisão segurava precisa de outro dono.

## Alternatives considered
- **Revisão humana obrigatória em todo PR**: não escala e vira aprovação sem leitura.
- **Revisor dedicado**: caro e vira gargalo único.
- **Aceitar a falta de revisão sem compensar**: o risco vai inteiro para produção.
- **Gates automáticos obrigatórios + humano só onde o risco é alto** (escolhida).

## Decision
1. Um único check obrigatório na branch protection: **`CI Gate`**
   (`.github/workflows/ci.yml`). O job `changes` classifica os caminhos; cada job roda só se
   relevante; `CI Gate` sempre roda e falha se algum job falhou ou foi cancelado (pulado =
   ok). Mudança em `.github/workflows/` roda tudo.
2. Gates do kit, em todo PR: Diff Guard, Agent Docs e Contracts (ADRs próprios).
3. Antes do PR, o agente roda `/pr-review` e prova que a mudança funciona
   (`2026-12-14-prova-antes-do-pr.md`).
4. O *porquê* fica em ADR, regra curta no `AGENTS.md`.

Configuração no GitHub: PR obrigatório com 0 aprovações, check `CI Gate` obrigatório,
branch atualizada antes do merge, sem force-push.

## Consequences
- O que quebra é pego no CI; o que compila mas não faz o que devia depende da prova do autor.
- Cada job novo do repo entra no `needs` do `CI Gate`, senão não bloqueia nada.
- Revisão humana continua onde o risco é alto (auth, deploy, schema): CODEOWNERS quando
  o time decidir.
