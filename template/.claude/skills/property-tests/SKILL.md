---
name: property-tests
description: Escreve e roda testes de propriedade (Hypothesis em Python, fast-check em TS) para a lógica que a branch adicionou ou mudou: cálculo, datas/calendário, parser, normalização, conversão, atrás dos casos de borda que nem o autor nem o agente pensaram. Use quando pedirem "property tests", "testes de propriedade", "hypothesis", "fast-check", ou como passo do /pr-review.
---

# Property Tests

Teste de exemplo confere o caso que quem escreveu o código imaginou. Teste de propriedade
afirma algo que **não pode falhar** e deixa a biblioteca gerar centenas de entradas tentando
derrubar, inclusive as que o agente que escreveu o código não pensaria. Base:
`docs/adr/2026-12-14-skills-de-teste-no-pr-review.md`.

Biblioteca: Hypothesis (Python) ou fast-check (TS/JS). Se ela não está nas dependências de
dev do repo, **pergunte antes de adicionar**; sem ela, registre "sem cobertura" e siga.

## 1. Achar alvos no diff

```bash
git fetch origin main -q
git diff --name-only --diff-filter=AMR origin/main...HEAD
git diff origin/main...HEAD -- <arquivo>
```

Fique com as funções novas/alteradas **puras ou quase** (entrada → saída, sem banco, HTTP,
arquivo ou LLM) e com regra de verdade: conta, rateio, calendário, parsing de data/número/
documento, normalização de texto, serialização, conversão de unidade, ordenação/dedup.

Pule (e diga que pulou): migration, model de ORM, rota, job, código só de I/O, função de
uma linha sem regra. Função que mistura I/O com regra → teste a parte pura; se não dá para
separar mas o repo já tem um fake desse I/O nos testes, pode usá-lo; sem isso, ⚪ "regra
presa no I/O".

Nenhum alvo → `Property tests: nada aplicável no diff` e pare.

## 2. A propriedade antes do teste

Para cada alvo, uma frase do que **sempre** vale:

- **Ida e volta**: `parse(format(x)) == x`; serializar/desserializar.
- **Invariante**: pesos somam 1 (± tolerância); rateio soma o total; resultado sempre dia
  útil; saída ordenada.
- **Idempotência**: `f(f(x)) == f(x)` (normalizar, dedup, migração de dado rodada 2x).
- **Oráculo**: versão otimizada == versão ingênua; função nova == função já validada do
  repo (procure antes com `cpcheck ask`: se existe cálculo validado, ele é o oráculo).
- **Metamórfica**: dobrar as entradas dobra o total; inverter a ordem não muda o acumulado.

A propriedade vem da **regra de negócio** (docstring, ADR, nome, PR/issue, quem pediu),
nunca do corpo da função. Se só dá para descrevê-la lendo a implementação, ela não testa
nada: ache outra ou pule.

## 3. Escrever e rodar

Arquivo ao lado dos testes do módulo, `test_<modulo>_props.py` / `<modulo>.props.test.ts`.

```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=300, deadline=None)  # deadline=None: sem flake em máquina lenta
@given(st.lists(st.decimals(min_value=0, max_value=10**9, places=2), min_size=1))
def test_rateio_soma_o_total(valores):
    assert sum(ratear(sum(valores), valores)) == sum(valores)
```

- Estratégias com o domínio real (faixa de datas plausível, `Decimal` onde o código usa
  `Decimal`). Se o dado real pode ter NaN/vazio, **deixe gerar**: é aí que o bug está.
- `assume()`/`filter` só para pré-condição documentada, nunca para esconder o caso que falha.
- Hermético como o resto dos testes: sem banco, HTTP, `sleep`.
- ≤ ~1 s por propriedade; lento → reduza `max_examples`, não tire a propriedade.

## 4. Quando falha

A biblioteca encolhe a entrada até o menor contraexemplo. Com ele na mão:

- **Bug no código** → 🔴 com o contraexemplo literal. **Não corrija aqui** (o autofix do
  `/pr-review` corrige). Marque `xfail(strict=True, reason="bug: <contraexemplo>")` (ou
  `it.failing` no TS): fica como prova sem travar o pre-push, e o strict obriga a tirar a
  marca quando o código for corrigido. Entrada implausível no dado real → 🟡 "entrada
  improvável", dizendo por quê.
- **Propriedade errada** (a regra permite aquilo) → corrija a propriedade e diga por quê.
  Nunca afrouxe só para passar; dúvida de regra é 🟡 "pergunta de regra" para o autor.
- **Instável** → nada de retry ou sleep. Ache a causa; sem causa, apague e anote.

Máximo 3 rodadas por alvo; depois leve ao humano.

## 5. Saída

Uma linha por propriedade, sempre com o arquivo do teste:

```
- src/x.py:ratear — rateio soma o total — ✅ 300 exemplos — tests/test_x_props.py
- src/y.py:dia_util — sempre dia útil — 🔴 2026-12-31 → 2027-01-01 (feriado) — tests/test_y_props.py (xfail)
- src/w.py:taxa — 🟡 pergunta de regra: taxa sobre total negativo dá negativa — pode?
- src/q.py:carregar — ⚪ regra presa no I/O
```

Os testes novos ficam **sem commit**; os verdes normalmente devem entrar no PR.
