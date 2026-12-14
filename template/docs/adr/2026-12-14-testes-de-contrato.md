# Contratos para regras que só viviam em texto

Date: 2026-12-14
Status: accepted

## Context
Algumas regras ligam dois arquivos, ou um arquivo e o diff do PR, e nenhum lint as alcança:
o caminho citado numa instrução que foi renomeado, o ADR com nome fora do padrão ou apagado,
o caminho local ou o host de produção num diff, o arquivo de teste que o CI nunca roda.
Uma skill que procura isso só roda quando alguém lembra.

## Alternatives considered
- **gitleaks no CI**: pega mais formatos de segredo, mas não sabe dos hosts de prod nem dos
  ADRs. Pode entrar junto, se a guarda própria deixar passar algo.
- **Só no pre-push**: pode ser pulado com `--no-verify`. O CI é obrigatório.

## Decision
- **Diff Guard** (`scripts/ci_diff_guard.py`, só biblioteca padrão) em todo PR, inclusive
  só de docs. Olha só as linhas adicionadas e barra caminho local, host de prod
  (`[diff_guard].prod_patterns`), formato de segredo e ADR apagado ou renomeado. Teste pode
  citar host de prod para provar que uma guarda o recusa. Exceção deliberada leva
  `diff-guard: allow` na linha e o PR diz por quê.
- **Contracts** (`scripts/ci_contracts.py`): nome de ADR, caminho citado em doc de agente,
  seções das receitas do verify-web, teste fora de `[contracts].test_roots`, catracas.
- Listas de exceção (`legacy_adrs`, `cited_elsewhere`) só encolhem: item que deixou de
  valer também falha.

## Consequences
- Rename sem atualizar a instrução quebra o CI no PR, não o próximo agente que segue o texto.
- E-mail e documento pessoal no diff ficam só no `/pr-review`: há uso legítimo demais
  (fixtures, exemplos) para barrar sem julgamento.
