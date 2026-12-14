import kit_config
from ci_agent_docs import answer, governing_docs, is_instruction_file, problems

TEMPLATE_EMPTY = """## O que e por quê

x

## Instruções de agente

<!-- Arquivos atualizados, ou "sem mudança: <motivo>". -->

## Checklist de risco
"""


def _body(text: str) -> str:
    return TEMPLATE_EMPTY.replace("<!-- Arquivos", f"{text}\n<!-- Arquivos")


def test_governing_docs_walks_up_to_the_root():
    existing = {"AGENTS.md", "pipelines/AGENTS.md", "apps/web/AGENTS.md"}
    docs = governing_docs(["pipelines/flows/x/y.py", "README.md"], existing.__contains__)
    assert docs == ["pipelines/AGENTS.md", "AGENTS.md"]
    assert (
        governing_docs(["apps/web/app/page.tsx"], existing.__contains__)[0] == "apps/web/AGENTS.md"
    )


def test_answer_strips_comments_and_stops_at_next_heading():
    assert answer(TEMPLATE_EMPTY) == ""
    assert answer(_body("pipelines/AGENTS.md")) == "pipelines/AGENTS.md"
    assert answer("no section here") is None


def test_problems():
    assert problems("sem seção", ["a.py"])  # missing heading
    assert problems(TEMPLATE_EMPTY, ["a.py"])  # template left as is
    assert problems(_body("sem mudança"), ["a.py"])  # no reason
    assert problems(_body("sem mudança: só renomeia uma variável local"), ["a.py"]) == []
    assert problems(_body("atualizei pipelines/AGENTS.md"), ["pipelines/AGENTS.md"]) == []
    # The section answered with an update: no reason needed.
    assert problems(_body("sem mudança"), ["tests/AGENTS.md"]) == []


def test_is_instruction_file():
    assert is_instruction_file("AGENTS.md")
    assert is_instruction_file("shared/CLAUDE.md")
    assert is_instruction_file(".claude/skills/pr-review/SKILL.md")
    assert not is_instruction_file("docs/adr/README.md")


def test_heading_and_no_change_come_from_the_config():
    cfg = kit_config.load()
    cfg["agent_docs"] = {**cfg["agent_docs"], "heading": "## Agent docs", "no_change": "no change"}
    body = "## Agent docs\nno change\n"
    assert "needs a reason" in problems(body, ["a.py"], cfg)[0]
    assert problems("## Agent docs\nno change: only renames a local\n", ["a.py"], cfg) == []
    assert problems(_body("sem mudança: só renomeia"), ["a.py"], cfg)  # cabeçalho padrão não vale
