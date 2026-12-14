# ai-dev-kit

**Quando o agente escreve o código e ninguém revisa o PR, quem segura a qualidade são os gates.**
ai-dev-kit leva para qualquer repo o harness de desenvolvimento com Claude Code: hooks, skills de revisão e teste, gates de CI, ADRs e instruções em `AGENTS.md`.

Princípio: **o que pode ser máquina vira máquina; o resto o agente prova antes do PR.** Regra mecânica vira lint ou contrato no CI; regra que pede julgamento vira skill que roda sempre, travada por hook. As guardas do kit são Python só com biblioteca padrão: rodam em repo de qualquer linguagem.

## Exemplo: o caminho que vazou no PR

**Pedido:** "Claude, exporta o relatório para Excel."

**Sem ai-dev-kit:** o Claude escreveu o export, testou na própria máquina e abriu o PR:

```python
def exportar(df):
    df.to_excel("C:\\Users\\ana\\Downloads\\relatorio.xlsx")
```

*Ninguém revisou. Em produção, o arquivo vai para uma pasta que não existe.*

**Com ai-dev-kit:** o `gh pr create` é negado antes de o PR existir:

```
Rode /pr-review (Skill pr-review) na branch feat/export antes de abrir o PR; depois repita o comando.
```

No `/pr-review`, a varredura acha o caminho e o autofix troca por parâmetro, com teste. Na tentativa seguinte, o hook ainda pede a seção que todo PR responde:

```
the PR description has no "## Instruções de agente" section. Releia os arquivos de instrução
que regem o que mudou: AGENTS.md. ...
```

E se alguém pular o Claude Code, o pre-push e o CI pegam a mesma linha:

```
[pre-push] diff guard
::error file=src/export.py,line=2::local machine path in an added line
```

*Um caminho local a menos em produção. Custo: zero tokens nas guardas; o review roda uma vez por PR.*

As saídas acima são reais: instale o kit num repo vazio, faça o commit do `exportar` e rode `python scripts/kit_pre_push.py`.

## O que vem no kit

| Peça | Onde | O que faz |
|---|---|---|
| Gate do PR | `.claude/hooks/pr_review_gate.py` | nega `gh pr create`/`ready` sem `/pr-review` na branch e sem "Instruções de agente"; draft passa |
| `/pr-review` | `.claude/skills/pr-review/` | varredura (caminho local, segredo, prod, dado sensível, debug), julgamento contra o `AGENTS.md`, lint, property, regressão, E2E, duplicidade, `code-review`; corrige 🔴/🟡 sem commitar |
| Testes que o autor não pensou | `property-tests`, `regression-tests`, `e2e-tests` | propriedades (Hypothesis/fast-check), main × branch para quem já usava o código, fluxo do usuário no sistema rodando |
| Verificação da web | `.claude/skills/verify-web/` | Playwright + uma receita por tela, com contrato de seções |
| Duplicidade | `cpcheck hook` + `cpcheck review` | [copy-paste-check](https://github.com/luajapiassu/copy-paste-check): avisa função que já existe com outro nome |
| Diff Guard | `scripts/ci_diff_guard.py` | linhas adicionadas: caminho local, host de prod, segredo, ADR apagado |
| Agent Docs | `scripts/ci_agent_docs.py` | todo PR diz se as instruções que toca continuam certas; lista os `AGENTS.md` a reler |
| Contracts | `scripts/ci_contracts.py` | nome de ADR, caminho citado em instrução, receitas, teste fora do CI, catracas de lint |
| CI | `.github/workflows/ci.yml` | jobs por caminho e um único check obrigatório, `CI Gate` |
| Bot de CI | `.github/workflows/corrigir-ci.yml` | atualiza a branch com a main e roda o formatador; uma guarda recusa o resto |
| Pre-push | `.githooks/pre-push` | guardas do kit + checagens do repo, filtradas pelo que mudou |
| Servidores locais | `.claude/hooks/kill_dev_servers.py` | derruba as portas de dev depois do PR (Windows, Mac, Linux) |
| Decisões | `docs/adr/` | README de quando escrever ADR + 9 ADRs com o porquê de cada peça |
| Instruções | `AGENTS.md`, `CLAUDE.md` | esqueleto: nunca tocar prod, ADRs, provar antes do PR, testes primeiro, OK humano para banco |

## Instalação

```bash
git clone https://github.com/luajapiassu/ai-dev-kit
python ai-dev-kit/install.py <caminho-do-seu-repo>
```

O install copia `template/` sem sobrescrever nada: o que já existe sai numa lista para juntar à mão. Depois:

1. Preencha o `.ai-kit.toml` e os `<...>` do `AGENTS.md`.
2. `git config core.hooksPath .githooks` (cada pessoa, no seu clone).
3. cpcheck, obrigatório: `uv tool install "copy-paste-check[formula] @ git+https://github.com/luajapiassu/copy-paste-check"`.
4. GitHub: branch protection exigindo só `CI Gate`; secret `CI_FIX_TOKEN` para o bot.

Precisa de Python 3.11+ (`tomllib`) e `gh`.

## Configuração

Tudo o que muda de um repo para outro mora no `.ai-kit.toml`. Chave com typo é erro, de propósito: um typo calado desligaria uma guarda.

```toml
main_branch = "main"

[diff_guard]
prod_patterns = ['mydb\.prod\.example\.com']   # host de produção no diff barra o PR

[contracts]
test_globs = ["*test_*.py", "*.test.ts"]
test_roots = ["tests/", "src/"]                 # teste fora daqui o CI nunca roda

[[ratchet]]                                      # a contagem só desce
name = "noqa de print"
pattern = '#\s*noqa:[^#\n]*\bT201\b'
paths = ["*.py"]
ceiling = 33

[[pre_push]]
name = "web build"
run = "cd web && npm run build"
when = '^web/'                                   # só se mudou algo em web/

[ci_bot]
autofix = ["uvx ruff check --fix .", "uvx ruff format ."]

[dev_servers]
ports = [3000, 8000]
```

O arquivo completo, comentado, está em [`template/.ai-kit.toml`](template/.ai-kit.toml).

## Desenvolvimento

```bash
python -m pytest tests
```

Os testes rodam contra `template/`, inclusive um que instala o kit num repo vazio e exige que ele já nasça verde nos próprios contratos.

## Licença

[MIT](LICENSE)
