# AGENTS.md como fonte das instruções, e todo PR declara se elas mudaram

Date: 2026-12-14
Status: accepted

## Context
- Cursor, Codex e Copilot leem `AGENTS.md`; o Claude Code lê `CLAUDE.md`. Regras num
  arquivo com nome de fornecedor amarram o repo a ele.
- Instrução apodrece quando o código muda e ninguém relê o texto. Sem revisão humana,
  ninguém relê no PR.

## Alternatives considered
- **`CLAUDE.md` como fonte, `AGENTS.md` como ponteiro**: deixa os outros agentes a um salto.
- **Symlink**: no Windows sem modo desenvolvedor vira arquivo de texto.
- **Caixa no template do PR**: marcada sem ler.
- **LLM no CI julgando se o texto envelheceu**: caro e não determinístico; o agente que
  abre o PR já tem o contexto.

## Decision
1. O conteúdo mora nos `AGENTS.md` (raiz curta + um por área). Cada `CLAUDE.md` é
   `@AGENTS.md` e, no máximo, o que só vale para o Claude Code.
2. Todo PR responde "Instruções de agente": os arquivos atualizados, ou
   `sem mudança: <motivo>`. O job `Agent Docs` (`scripts/ci_agent_docs.py`) falha sem
   resposta e lista os `AGENTS.md` que governam os caminhos alterados. Lê a descrição na
   hora: editar e re-rodar o job basta.
3. No Claude Code, o hook do `/pr-review` confere a mesma seção antes do `gh pr create`.
4. Caminho citado em doc de agente tem que existir (job `Contracts`).

## Consequences
- Trocar de ferramenta é escrever um arquivo de import, não migrar regras.
- Todo PR ganha uma pergunta; se virar `sem mudança: n/a` automático, o sinal fica no
  histórico e a próxima auditoria compara com o diff.
