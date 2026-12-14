# Verificação pelo agente antes do PR (prova, não afirmação)

Date: 2026-12-14
Status: accepted

## Context
Os gates (`2026-12-14-gates-automaticos-no-lugar-de-revisao.md`) pegam o que **quebra**:
lint, teste, build. Não pegam o que compila mas não faz o que devia: a página que renderiza
vazia, o filtro que ignora um campo, o número certo na coluna errada. Sem revisão, isso só
é pego se quem fez a mudança provar que ela funciona.

## Alternatives considered
- **Revisão humana para mudança de UI**: não escala, e ler diff de UI sem rodar o app não
  prova nada.
- **E2E de tudo no CI**: desejável, mas exige dados realistas no CI e muito investimento
  antes de dar retorno; não cobre a mudança específica.
- **Prova obrigatória no PR, colhida pelo agente com uma skill de verificação** (escolhida).

## Decision
1. "Como foi testado" no template de PR pede evidência: comandos, status/trechos e caminho
   dos artefatos. "Passou no CI" não basta; "não verificado" vale com o motivo.
2. A lista "Prove que funciona antes do PR" do `AGENTS.md` diz como provar cada área. A
   skill `e2e-tests` escolhe o caminho pelo diff; a web usa a skill `verify-web`.
3. As receitas do `verify-web` (uma por tela) crescem com o trabalho: tela mexida sem
   receita ganha uma no mesmo PR.

## Consequences
- Abrir PR fica um pouco mais lento, em troca de pegar o erro que nenhum gate pega.
- A prova é declarada; o `/pr-review` só garante que alguém tentou.
- Evidência fica em `artifacts/` (fora do git); o PR leva o texto e o caminho.
