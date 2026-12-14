# Architecture Decision Records (ADRs)

Um ADR registra **por que** uma decisão foi tomada: o contexto, as alternativas
consideradas e as consequências aceitas. O código mostra *o que* foi feito; o ADR evita
que daqui a seis meses alguém (pessoa ou agente) desfaça a decisão sem saber o motivo.

## Onde fica cada tipo de "por quê"

| Tamanho da decisão | Onde registrar |
|---|---|
| Arquitetura, segurança, processo, CI/CD, schema/modelo de dados, contrato de API, trade-off que afeta mais de um PR | **ADR** aqui em `docs/adr/` |
| Por que este PR existe, como foi testado | **Descrição do PR** (template em `.github/pull_request_template.md`) |
| Detalhe não óbvio no código ou config | **Comentário no próprio lugar** |
| Regra que todos e todo agente devem seguir | **`AGENTS.md`**: a regra curta + link para o ADR com o porquê |

## Quando escrever um ADR

Escreva (ou atualize) um ADR se o PR:

- muda arquitetura, fronteira entre apps, ou introduz/remove um serviço ou dependência relevante;
- muda autenticação, autorização, exposição de dados ou qualquer invariante de segurança;
- muda o processo de CI/CD, revisão ou deploy;
- muda o modelo de dados de forma que não é óbvia pela migration (versionamento, imutabilidade, soft vs hard delete…);
- escolhe entre alternativas razoáveis e a escolhida não é a óbvia.

Na dúvida, escreva — um ADR curto custa minutos.

## Regras

- **Nome = data + título**, `AAAA-MM-DD-titulo-curto.md` (a data de quando você
  escreve). Sem número: dois PRs em paralelo não disputam o mesmo número. ADRs antigos
  fora do padrão ficam em `[contracts].legacy_adrs` do `.ai-kit.toml`. O job `Contracts`
  (`scripts/ci_contracts.py`) barra nome fora do padrão.
- **ADRs não são apagados nem reescritos** (o job `Diff Guard` do CI barra apagar ou
  renomear). Se a decisão mudar, escreva um novo ADR e
  marque o antigo com `Status: superseded by <arquivo>` (ou `amended by`) e um bloco no topo
  apontando para o novo.
- Português ou inglês, o que for mais natural para quem escreve.
- Status: `proposed` → `accepted` | `rejected` | `deferred` | `superseded by <arquivo>`.

## Template

```markdown
# Título da decisão

Date: AAAA-MM-DD
Status: accepted

## Context
Qual problema, quais restrições, o que motivou decidir agora.

## Alternatives considered
- Opção A — por que não.
- Opção B — por que não.

## Decision
O que foi decidido, de forma concreta e verificável.

## Consequences
O que fica mais fácil, o que fica mais difícil, custos, o que precisa acontecer depois.
```

## Lista

Não há índice para manter: um índice conflita entre PRs abertos ao mesmo tempo.
Os arquivos desta pasta já ordenam por data; título e status estão no topo de cada um:

```bash
grep -m1 -H '^# ' docs/adr/[0-9]*.md      # títulos
grep -m1 -H -i 'status' docs/adr/[0-9]*.md  # status
```
