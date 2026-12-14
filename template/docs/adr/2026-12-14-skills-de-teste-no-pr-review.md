# Testes de propriedade, regressão, E2E e code-review dentro do /pr-review

Date: 2026-12-14
Status: accepted

## Context
Teste de exemplo escrito pelo mesmo agente que escreveu o código erra junto com ele. E o PR
que funciona para o caso novo pode quebrar o vizinho que passava pelo mesmo código.

## Alternatives considered
- **Só os testes que o autor escreveu**: herdam o viés do autor.
- **Cada skill rodada à mão quando alguém lembra**: não roda.

## Decision
O `/pr-review` chama, nesta ordem:
- `property-tests`: propriedades que não podem falhar (ida e volta, invariante,
  idempotência, oráculo), geradas por Hypothesis/fast-check, sobre a lógica pura do diff;
- `regression-tests`: acha quem já usava o que mudou e compara main × branch com a mesma
  entrada;
- `e2e-tests`: prova o fluxo do usuário no sistema rodando;
- `code-review` (embutida do Claude Code) no nível `high`, para bugs de correção.
Depois corrige sozinho os 🔴/🟡 que não pedem decisão, com teste que falha antes do fix, e
não commita.

## Consequences
- O review leva minutos, não segundos; roda uma vez antes do PR (draft pula).
- Testes novos ficam sem commit para o autor decidir; os verdes devem entrar.
