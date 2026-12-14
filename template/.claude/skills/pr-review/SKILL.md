---
name: pr-review
description: Revisão pré-PR completa da branch atual: varredura de caminho local, segredo, host de prod, dado sensível e debug esquecido; julgamento contra o AGENTS.md; lint; testes de propriedade, regressão e E2E (skills property-tests, regression-tests, e2e-tests); duplicidade (cpcheck); bugs de correção (code-review). Corrige no working tree, sem commitar, os achados 🔴/🟡 que não pedem decisão (`--no-fix` só lista). Use quando pedirem "revisa meu PR", "pr-review", "posso subir?", "checa antes do PR" ou /pr-review.
---

# PR Review

Revisa **só o que a branch adiciona** em relação à main e **corrige sozinha os achados 🔴 e
🟡** (passo 9) sem perguntar antes, sem commitar. ⚪ só é listado. Com `--no-fix`, só lista.
A branch principal é `main_branch` do `.ai-kit.toml` (abaixo, `main`).

## 1. Escopo

Primeiro sincronize com a main (branch atrasada abre o PR com "Update branch" e pode
esconder conflito):

```bash
git fetch origin main -q
git rev-list --left-right --count origin/main...HEAD   # "<atrás> <à frente>"
```

Se estiver atrás:
- Mudança não commitada → commit WIP antes (nunca `git stash`: a pilha é compartilhada
  entre worktrees e sessões).
- `git merge origin/main`, nunca rebase (branch enviada exigiria force-push).
- Conflito → `git merge --abort` e pare: liste os arquivos e pergunte como resolver.

Depois:

```bash
git diff --name-status origin/main...HEAD
git diff origin/main...HEAD -U0
git status --short          # mudança não commitada entra na revisão (git diff HEAD -U0)
```

## 2. Varredura mecânica (linhas adicionadas)

```bash
python scripts/ci_diff_guard.py origin/main   # caminho local, host de prod, segredo, ADR apagado
d="$(git diff origin/main...HEAD -U0; git diff HEAD -U0)"
added() { printf '%s\n' "$d" | grep -E '^\+[^+]' | cut -c2- | grep -nEi "$1"; }
added '[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}' | grep -viE 'example\.(com|org)|noreply@'   # e-mails
added '\bprint\(|breakpoint\(|import pdb|console\.log|debugger;|# ?TODO|FIXME|XXX'        # debug
```

Mais os padrões da seção "Dados sensíveis" do `AGENTS.md` (documento pessoal, ID interno).
Cada hit vira achado, a menos que seja claramente legítimo (fixture com `@example.com`).

Arquivos que não deveriam estar no PR:

```bash
git diff --name-only --diff-filter=A origin/main...HEAD \
  | grep -Ei '\.env$|\.env\.|\.xlsx?$|\.csv$|\.parquet$|\.pdf$|\.db$|\.sqlite|\.ipynb$|scratch|tmp'
```

`.env.example` é ok. Arquivo de dado ou script descartável pode ser intencional: pergunte.

## 3. Revisão com julgamento

Leia os arquivos alterados inteiros (não só o hunk) e os `AGENTS.md` que os governam (da
pasta do arquivo até a raiz). Cheque:

- **Hardcode**: listas literais de dado de negócio (clientes, contas, e-mails de destino,
  IDs) que deveriam vir de banco, config ou parâmetro; datas fixas fora de teste; "casos
  especiais" por nome; hosts e URLs de ambiente fora da config.
- **Regras do AGENTS.md** da área: cada uma que o diff toca.
- **Teste**: lógica nova não trivial (cálculo, parser, regra de negócio) tem teste.
- **Higiene**: código comentado, código morto, mudança fora do escopo do PR, log ou
  mensagem expondo dado pessoal.

## 4. Lint rápido

Rode o lint do repo (seção "O que as máquinas já checam" do `AGENTS.md`, ou as entradas
de lint em `[[pre_push]]` do `.ai-kit.toml`) só nos arquivos do diff. Não rode a suíte
inteira: o pre-push faz isso.

## 5. Testes de propriedade

Skill `property-tests` sobre o diff. Contraexemplo que mostra bug = 🔴; "pergunta de regra"
= 🟡; "nada aplicável" não gera linha. Testes novos ficam sem commit.

## 5b. Regressão

Skill `regression-tests`. Destino/valor mudado fora do alvo do PR, ou caminho novo que
devolve vazio sem erro = 🔴; "consumidor externo — confirmar" e "mudou sem consumidor
achado" = 🟡.

## 6. E2E

Skill `e2e-tests`. Fluxo que falha = 🔴; `não verificado` = 🟡 (com o motivo). Copie o
bloco "Como foi testado" que ela devolve para o fim da saída.

## 7. Duplicidade (cpcheck)

```bash
cpcheck review --base origin/main
```

Sem cpcheck instalado: 🔴 `pendente (instalar o cpcheck, ver .cpcheck.toml)`. Cada linha
`nova:N funcao -> existente:N funcao` vira 🟡: abra as duas; mesma conta → reusar a
existente e apagar a nova; diferença que muda o resultado → renomear deixando a diferença
explícita.

## 8. Bugs de correção

Skill embutida `code-review` sobre a branch contra `origin/main`, nível `high`, salvo se o
usuário pedir outro. Não repasse `--fix` nem `--comment`. Bug que quebra comportamento = 🔴;
resto = 🟡/⚪. Deduplique com os passos anteriores.

## 9. Autofix (🔴 e 🟡)

Corrija cada 🔴 e 🟡 no working tree, sem perguntar:

- **Bug / contraexemplo / regressão**: primeiro o teste que falha (rode e veja falhar),
  depois o fix mínimo, depois rode de novo. Teste marcado `xfail(strict=True)` pelas skills:
  tire a marca junto com o fix.
- **Mecânico** (debug, caminho local, host hardcoded, formatação): troque por config,
  logging ou parâmetro.
- **Duplicidade**: só quando as duas funções dão o mesmo resultado para qualquer entrada.

**Não corrija, marque `pendente (motivo)`** quando o fix pede decisão de alguém: regra de
negócio ambígua, schema ou dado gravado, arquivo talvez intencional, E2E sem dado/acesso,
correção fora do escopo, duplicidade com qualquer diferença de conta, e **segredo ou dado
já commitado** (trocar no working tree não tira do histórico: diga o que fazer, como girar
a chave ou reescrever). Na dúvida, pendente.

Depois: lint e testes do que o autofix tocou (fix que quebra teste volta e vira pendente);
fix em fluxo do passo 6 → `e2e-tests` de novo nesse fluxo, ou marque `não verificado após
autofix`. **Não commite.**

## 10. Saída

Uma linha por achado, mais grave primeiro, sem elogio nem resumo do PR:

```
- 🔴 src/x.py:42 — caminho C:\Users\...\base.xlsx — ler de parâmetro — corrigido
- 🟡 api/y.ts:10 — lista de clientes literal — vir do banco — pendente (regra de negócio)
- ⚪ web/z.tsx:5 — código comentado — apagar — —
```

- 🔴 = vaza dado/segredo/caminho, aponta para prod, bug de correção, contraexemplo,
  regressão, fluxo E2E quebrado.
- 🟡 = hardcode de negócio, viola regra do AGENTS.md, falta teste, fluxo não verificado,
  duplicidade.
- ⚪ = estilo/higiene.

Depois, o bloco "Como foi testado" do passo 6. Termine com uma linha, a primeira que valer:
`N bloqueios antes do PR` (🔴 pendentes) / `N correções sem commit — revisar o git diff e
commitar antes do PR` / `Pronto pra PR`.
