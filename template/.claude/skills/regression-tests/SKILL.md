---
name: regression-tests
description: Acha quem já usava o que a branch mudou (outra tela, endpoint, job, arquivo que passava pelo mesmo roteador) e compara main × branch para provar que o resultado deles não mudou. Pega a mudança que funciona para o caso novo e quebra o vizinho. Use quando pedirem "regression tests", "teste de regressão", "quem mais é afetado", "isso quebra outra tela?", ou como passo do /pr-review.
---

# Regression Tests

Os testes do PR provam que o caso **novo** funciona. Esta skill responde outra pergunta:
**quem já passava pelo código que mudou, e o resultado dele continua igual?** Base:
`docs/adr/2026-12-14-skills-de-teste-no-pr-review.md`.

Sem banco nem arquivo real: entradas sintéticas, como os testes do repo já fazem. Não
corrige nada: reporta.

## 1. Pontos compartilhados no diff

```bash
git fetch origin main -q
git diff --name-status origin/main...HEAD
```

Liste o que o diff **mudou** (não o que só criou do zero) e que mais alguém pode usar:

- função/classe/constante de módulo compartilhado;
- roteador / registry / fallback (dict de regras "primeira que casa", ordem de `if/elif`,
  default novo, `if` que escolhe caminho);
- endpoint: rota, parâmetros, schema, campos da resposta, regra que muda os valores;
- banco: coluna removida, renomeada, mudou de tipo ou de **significado**;
- componente/hook compartilhado da UI, rota que outra tela consome.

Arquivo novo que ninguém importa, endpoint novo, coluna nova opcional → não é ponto
compartilhado. Nenhum → `Regression tests: nada compartilhado no diff` e pare.

## 2. Mapa de consumidores

Para cada ponto, quem usa **na main** (fora dos testes) e o que exatamente lê:

```bash
git grep -n -w "<nome>" origin/main -- ':!**/tests/**' ':!tests/**'
git grep -n "<prefixo>/<rota>" origin/main            # endpoint aparece como string
git grep -n -E "\.<coluna>\b|['\"]<coluna>['\"]" origin/main
```

Anote o campo/destino exato (a tela B lê `resp.total`). Consumidor que não lê o que mudou
sai do mapa. Consumidor fora do repo (API pública, outro sistema) não aparece em busca:
mudou a resposta de algo assim → 🟡 "consumidor externo — confirmar com o dono".

## 3. Comparação main × branch

O mapa diz quem **pode** ser afetado; a comparação prova se **foi**. Mesma entrada, código
da main e da branch, compare a saída:

```bash
base="<scratchpad>/regression/main"; mkdir -p "$base"   # scratchpad da sessão, nunca no repo
git archive origin/main <pastas do código> | tar -x -C "$base"
```

Um script descartável (no scratchpad) importa o ponto compartilhado a partir da raiz que
recebe por argumento, roda os casos e imprime JSON ordenado; rode com a raiz da main e com
a da branch e `diff` as saídas. Confira que cada rodada importou a árvore certa.

- Mesmo mock nos dois lados, hermético. Troque a dependência **no módulo de origem, antes
  de importar** o código testado (patch num atributo que só existe na branch quebra a main).
- Gere a entrada de verdade quando a decisão depende dela (um PDF real, não bytes falsos).
- Roteador e destino mudando juntos → compare o par (rota, resultado) pelo consumidor.

**Entradas**: um caso por consumidor/chave/ramo **que já existia na main** (tire dos
testes atuais), cada um também com ruído realista (termos de outra chave, campos vazios,
`None`, lista vazia). O caso novo do PR entra só como controle (deve mudar).

## 4. Classificar

- Entrada que é **alvo do PR** mudou → esperado, ✅.
- Entrada **fora do alvo** mudou → 🔴, com o consumidor que depende dela.
- Caminho novo devolve **vazio sem erro** onde a main devolvia algo → 🔴 sempre.
- Campo/coluna removido, renomeado ou com outro tipo/significado, e um consumidor do mapa
  lê sem ter sido ajustado no diff → 🔴 (nem precisa rodar).
- Mudou sem consumidor achado → 🟡 "confirmar se é intencional".
- Entrada **hipotética** (layout que você inventou sem exemplo real) → no máximo 🟡
  "(hipótese)".
- Errado igual nos dois lados → seção à parte "já na main", sem severidade.

## 5. Deixar a rede

Para cada roteador e `if` de caminho, escreva o teste negativo que trava o comportamento
da main: `parametrize` com (entrada) → destino/valor da main, em
`test_<modulo>_regression.py` ao lado dos testes atuais. Caso 🔴 → `xfail(strict=True,
reason="regressão: <caso>")`. Ficam **sem commit**. Não escreva no worktree de outra
pessoa/sessão: nesse caso, crie no scratchpad e liste o caminho. Apague o `$base` e o
script ao terminar.

## 6. Saída

```
- src/roteador.py:template_for — "Banco A.pdf" com "Banco B" no cabeçalho — 🔴 main: banco_a → branch: banco_b (volta vazio)
- api/clientes:/clientes — campo `aum` virou `aum_brl` — 🔴 lido por web/painel/page.tsx:88
- src/x.py:calcula_total — 12 casos da main — ✅ sem diferença
- /api/publica/precos — 🟡 consumidor externo — confirmar com o dono
```

Termine com os arquivos de teste criados (sem commit).
