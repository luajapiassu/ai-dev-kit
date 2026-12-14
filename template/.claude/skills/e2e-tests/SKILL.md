---
name: e2e-tests
description: Prova ponta a ponta que a mudança da branch funciona no sistema rodando de verdade (web pelo navegador, API por request real, job/migration no ambiente de dev), não só que os testes de unidade passam. Escolhe o caminho pelo diff, executa o fluxo do usuário, guarda evidência e devolve o texto do "Como foi testado". Use quando pedirem "e2e", "testa de ponta a ponta", "prova que funciona", ou como passo do /pr-review.
---

# E2E Tests

Teste de unidade pode passar com a feature quebrada: código e teste podem errar juntos. O
fluxo do usuário funciona ou não. Esta skill executa
`docs/adr/2026-12-14-prova-antes-do-pr.md` a partir do diff.

**Nunca contra produção.** Antes de qualquer coisa, rode a checagem de ambiente que a
seção "Nunca tocar produção" do `AGENTS.md` indica; falhou → pare.

## 1. O que mudou → qual caminho

```bash
git fetch origin main -q
git diff --name-only origin/main...HEAD
```

O caminho de cada área está na lista "Prove que funciona antes do PR" do `AGENTS.md`
(web → skill `verify-web`; API → request real; job/migration → comando no ambiente de dev).
Só docs/testes/CI/skills → `E2E: não se aplica (<motivo>)` e pare. Código compartilhado vale
pelo consumidor: ache quem chama e teste por ele. Um fluxo pela tela que passa pela API
cobre também a API.

Para cada área, **um fluxo do usuário com critério de pronto concreto** ("abrir /clientes,
criar X, recarregar, X aparece"), tirado do PR/issue/ADR e da receita, não do código. Nada
de "abriu a página".

**Dados.** Ambiente de dev compartilhado: fluxo que grava usa dado claramente de teste
(nome com "TESTE") e você limpa no fim ou lista o que ficou. Reuse registro de teste que já
existe antes de criar outro. Nada de criar tabela/coluna à mão para o teste passar.

**Nada sai do sistema.** Não dispare envio real (e-mail, mensagem, assinatura, gravação em
sistema de terceiro). Pare no passo anterior ao envio (tela de confirmação, payload montado,
dry-run/mock que o repo já tem) e marque o envio como 🟡 `não verificado: envio externo`.

## 2. Executar

- **Web**: skill `verify-web` e a receita da tela. Prova = ação + estado resultante
  (screenshot + texto) + segunda leitura confirmando o efeito (recarregar, GET da API), não
  o toast.
- **API**: suba o servidor só se a porta estiver livre (não derrube servidor de outra
  sessão). Chame o endpoint com o mesmo caminho e autenticação do consumidor real; guarde
  status + trecho da resposta que prova a regra; endpoint que grava → leia de novo.
- **Job / migration**: rode com parâmetros pequenos (uma data, um registro) contra o
  ambiente de dev e confira com uma consulta de leitura. Migration: upgrade → downgrade →
  upgrade, só se a migration é do próprio PR.

## 3. Quando falha

- Falha do produto → 🔴 com o passo que quebrou, o esperado e o visto. **Não corrija**
  dentro do `/pr-review`; reporte.
- Falha de ambiente (serviço fora, dado inexistente) → 🟡 `não verificado: <o quê> —
  <por quê>`. Nunca diga que verificou um caminho testando outro.
- Instável → nada de retry até passar, nem `sleep`. Ache a causa.
- Máximo 3 rodadas por fluxo; depois leve ao humano.

## 4. Saída

Uma linha por fluxo + o bloco pronto para o PR:

```
- web /clientes criar cliente — ✅ artifacts/<run>/clientes.png, reload mostra "TESTE E2E"
- api POST /pedidos — 🔴 422 "itens vazio" com 2 itens no carrinho
- job importacao — 🟡 não verificado: ambiente de dev sem o arquivo de novembro
```

````markdown
### Como foi testado
- <comando> → 200, "<trecho>"; evidência em <caminho>
- Não verificado: <o quê> — <por quê>
````

Evidência fica em `artifacts/` (fora do git); o PR leva o texto e o caminho. Ao terminar,
pare o que você subiu.
