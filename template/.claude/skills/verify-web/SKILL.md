---
name: verify-web
description: Dirige o app web local como um usuário (login, navegação, formulários) com Playwright e guarda prova (screenshot + texto visível). Cada tela tem uma receita em features/. Use para verificar UI ou fluxo pela tela antes de dizer que uma mudança web está pronta ou antes de abrir PR que mexe na web.
---

# Verify web

Prova de mudança na web é **o que o usuário vê depois da ação**, não o código nem o toast.
Base: `docs/adr/2026-12-14-prova-antes-do-pr.md`.

## Antes de dirigir

1. Leia `.claude/skills/verify-web/features/README.md` (como subir, login, convenções) e a
   receita da tela que você mudou.
2. Confira que o ambiente não é produção (seção "Nunca tocar produção" do `AGENTS.md`).
3. Suba o app como o README de features descreve, só se a porta estiver livre. Use
   `localhost`, não `127.0.0.1`, se a autenticação prende cookie ao host.

## Dirigir

Playwright direto, sem harness próprio:

- Uma tela, sem interação: `npx playwright screenshot --full-page <url> <arquivo.png>`.
- Com interação: um script curto (Python `playwright.sync_api` ou Node `@playwright/test`)
  salvo em `artifacts/<run>/`, que faz login, executa a ação da receita e salva
  `page.screenshot()` + `page.inner_text("body")` em `.png` e `.txt`.
- Localize por papel ARIA e nome visível (`get_by_role("button", name="Salvar")`), não por
  CSS ou posição. Botão habilitado/desabilitado não aparece no texto: confira com
  `is_disabled()`.

## Prova

- Ação + estado resultante + **segunda leitura** (recarregar a página ou GET da API)
  confirmando o efeito.
- Arquivos em `.claude/skills/verify-web/artifacts/<run>/` (fora do git); o PR leva os
  comandos, o trecho do texto e o caminho.
- Desfaça o que a execução gravou; não apague a prova.
- Caminho que não deu para alcançar: diga o comando e a pré-condição que faltou. Nunca
  reporte como verificado por outro caminho.

## Receitas

Tela mexida sem receita em `features/` ganha uma no mesmo PR, com H1 + um parágrafo e as
quatro seções fixas (o job `Contracts` confere): `Sub-features`,
`Como chegar (visão do usuário)`, `Como dirigir`, `Pegadinhas`.
