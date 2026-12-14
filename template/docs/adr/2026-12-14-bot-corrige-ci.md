# Bot conserta falha mecânica de CI, com guarda

Date: 2026-12-14
Status: accepted

## Context
Boa parte dos CIs vermelhos é mecânica: branch atrás da main, formatação. Corrigir à mão
custa uma rodada de CI e atenção de alguém.

## Alternatives considered
- **LLM corrigindo qualquer falha**: não determinístico, e um bot que pode mudar código
  livremente consegue deixar um CI verde apagando o teste.
- **Formatador no pre-push**: pode ser pulado, e não atualiza a branch com a main.

## Decision
`.github/workflows/corrigir-ci.yml`, em PR de pessoa que falhou no CI:
1. branch atrás da main → merge (conflito: comenta e para);
2. roda `[ci_bot].autofix` do `.ai-kit.toml` (o formatador do repo);
3. a guarda `scripts/ci_fix_guard.py`, lida da main (o PR não a afrouxa), recusa qualquer
   coisa além de modificar arquivos de `[ci_bot].fix_suffixes`;
4. commit `ci-bot:` e push com um PAT (`CI_FIX_TOKEN`), para o CI rodar de novo.

## Consequences
- Quem confirma a correção é o CI seguinte, não o bot.
- CVE em dependência fica com o Dependabot (security updates), recurso nativo do GitHub.
- O PAT é um segredo a mais para girar.
