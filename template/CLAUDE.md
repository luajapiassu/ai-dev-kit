@AGENTS.md

As regras do projeto moram no `AGENTS.md` (importado acima), para todo agente ler as mesmas.
Aqui fica só o que é do Claude Code:

- Skills em `.claude/skills/`: `pr-review` (roda `property-tests`, `regression-tests`,
  `e2e-tests` e `code-review`), `verify-web`.
- Rode `/pr-review` antes de `gh pr create` / `gh pr ready`: o hook
  `.claude/hooks/pr_review_gate.py` nega o comando até a skill rodar na branch atual; draft
  passa. Ele também nega `gh pr create` sem a seção "Instruções de agente" respondida:
  passe a descrição com `--body-file`.
- Depois de um `gh pr create`, o hook `.claude/hooks/kill_dev_servers.py` derruba os
  servidores locais das portas de `[dev_servers]` no `.ai-kit.toml`.
- O hook `cpcheck hook` avisa quando uma função nova duplica uma existente: abra a
  existente, reuse ou renomeie deixando a diferença explícita.
- Preferências pessoais vão no `CLAUDE.local.md` (fora do git).
