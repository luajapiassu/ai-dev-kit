# Receitas de verificação da web

Uma receita por tela, nesta pasta, com o nome da área. Leia este README antes de dirigir.
Não há lista das receitas aqui de propósito: cada PR que acrescentava uma linha conflitaria
com os outros abertos (`ls` a pasta).

## Como subir

<Comandos para subir a web e o que ela consome, portas, variáveis. Ex.: `npm run dev` em
:3000 e a API em :8000. Como saber que está pronto (URL de health).>

## Login

<Como entrar localmente (usuário de teste, provider de dev) e com qual perfil cada tela
precisa ser vista.>

## Contrato de cada receita

H1 com o título, um parágrafo com o comportamento visível, e exatamente estas seções H2,
nesta ordem (o job `Contracts` confere):

- `Sub-features`: o que a tela faz, em itens.
- `Como chegar (visão do usuário)`: o caminho pelo menu, não a URL só.
- `Como dirigir`: os passos do Playwright (papéis e nomes) e o que conferir no fim.
- `Pegadinhas`: o que já enganou alguém (dado que precisa existir, cache, permissão).
