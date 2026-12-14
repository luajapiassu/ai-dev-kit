# <Nome do repo> — instruções para agentes

Lido por todo agente de código (Claude Code via `CLAUDE.md`, Cursor, Codex, Copilot).
Stack: <linguagens, banco, frameworks>. Setup e como rodar: <ONBOARDING ou README>.

Cada área com regra própria tem o seu `AGENTS.md` (leia antes de mexer lá): <listar>.
Por que este formato: `docs/adr/2026-12-14-agents-md-como-fonte.md`.

## Nunca tocar produção

<Como o ambiente local aponta para dev/sandbox e qual comando recusa prod antes de
qualquer escrita ou migration.> Leia hosts da configuração, nunca no código: o Diff Guard
barra os padrões de `[diff_guard].prod_patterns` do `.ai-kit.toml`.
**Sempre pergunte antes de:** escrever em banco de produção, push, apagar arquivo ou dado,
force-push.

## Decisões ficam registradas (ADRs)

Os PRs não têm revisão humana obrigatória; os gates automáticos são a rede
(`docs/adr/2026-12-14-gates-automaticos-no-lugar-de-revisao.md`). Por isso o *porquê* mora
no repo:

- ADR em `docs/adr/` (`AAAA-MM-DD-titulo-curto.md`, template em `docs/adr/README.md`)
  quando a mudança toca arquitetura, auth / exposição de dado, CI/CD ou deploy, regra de
  modelo de dados não óbvia, contrato de API, ou escolhe entre alternativas razoáveis.
- ADR nunca é apagado nem reescrito: escreva outro que o substitui.
- Detalhe pequeno e não óbvio vira comentário no lugar.

## Prove que funciona antes do PR

O CI prova que nada quebrou, não que a mudança faz o que promete
(`docs/adr/2026-12-14-prova-antes-do-pr.md`). A evidência vai no "Como foi testado" do PR.
A skill `e2e-tests` lê esta lista para escolher o caminho:

- <área web> → skill `verify-web` (receitas em `.claude/skills/verify-web/features/README.md`);
  tela sem receita ganha uma no mesmo PR.
- <área API> → request real contra local/dev (status + trecho da resposta).
- <jobs / migrations> → o comando rodado contra o ambiente de dev e o resultado.
- Não deu para verificar? Diga exatamente o que ficou sem prova e por quê. Nunca diga que
  verificou um caminho testando outro.

## Testes primeiro

Código novo ou alterado: primeiro o teste que falha (rode e veja falhar), depois o código
mínimo que faz passar, depois refatore com os testes verdes. Ao reportar, diga qual teste
falhava antes e passa agora.

## Antes de escrever função nova

`cpcheck ask "<o que precisa, em linguagem natural>"` (sem custo de tokens; tente o termo
em português e em inglês). Abra as candidatas e diga qual é a canônica e que diferença
muda o resultado. One-liners ("tirar acento", "é dia útil?") incluídos: é onde mais se
duplica. Por quê: `docs/adr/2026-12-14-cpcheck-duplicidade.md`.

## Banco de dados: OK humano antes

Pare e pergunte antes de criar/alterar/remover tabela, coluna, índice ou enum, ou de passar
a gravar dado novo. Diga o que será guardado, por quê, por quanto tempo, se é dado pessoal
e a alternativa sem guardar.

## Dados sensíveis

<Padrões que não podem entrar no diff além de segredo e caminho local: documentos
pessoais, e-mails de cliente, IDs internos. O `/pr-review` procura por eles.>

## Mantenha estas instruções verdadeiras

Todo PR responde "Instruções de agente" na descrição: quais arquivos de instrução atualizou,
ou `sem mudança` e por quê. O CI falha sem resposta (`scripts/ci_agent_docs.py`) e lista
os arquivos que governam o que mudou; no Claude Code um hook confere o mesmo antes do
`gh pr create`. Atualize-os quando o PR muda uma regra, comando, caminho, flag ou fluxo
que eles descrevem. Escreva regras, não histórico; regra que pode ser lint ou teste vira
lint ou teste, e aqui fica um ponteiro de uma linha.

## O que as máquinas já checam

Não repita em prosa; quando falham, corrija o código.

- **Diff Guard** (`scripts/ci_diff_guard.py`): caminho local, host de prod, segredo e ADR
  apagado nas linhas adicionadas.
- **Contratos** (`scripts/ci_contracts.py`): nome de ADR, caminho citado em doc de agente,
  receitas do verify-web, teste fora do que o CI roda, catracas do `.ai-kit.toml`.
- **Agent Docs** (`scripts/ci_agent_docs.py`): a seção "Instruções de agente" do PR.
- **Lint do repo**: <comando e o que ele barra>.

Listas de dívida ao lado dessas checagens só encolhem: corrigiu um item, apague a linha.

## Convenções que nada checa ainda

- <nomes, idioma de UI/erros/comentários, padrões de acesso a dado, etc.>
- Leia o código existente primeiro, siga o padrão dele, mudança mínima.

## Testes e CI

<comandos de teste>. Um workflow de PR, `.github/workflows/ci.yml`: o job `changes` filtra
por caminho e `CI Gate` é o único check obrigatório; job novo entra lá e no `needs` do
`CI Gate`. Pre-push: `git config core.hooksPath .githooks` (checagens no `.ai-kit.toml`).
