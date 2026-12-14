from pathlib import Path

import pytest
from conftest import TEMPLATE

import kit_config


def test_missing_file_gives_defaults(tmp_path: Path) -> None:
    cfg = kit_config.load(tmp_path)
    assert cfg["main_branch"] == "main"
    assert cfg["agent_docs"]["heading"] == "## Instruções de agente"
    assert cfg["ratchet"] == []


def test_file_overrides_per_key_and_keeps_the_rest(tmp_path: Path) -> None:
    (tmp_path / ".ai-kit.toml").write_text(
        'main_branch = "trunk"\n[agent_docs]\nheading = "## Agent docs"\n', encoding="utf-8"
    )
    cfg = kit_config.load(tmp_path)
    assert cfg["main_branch"] == "trunk"
    assert cfg["agent_docs"]["heading"] == "## Agent docs"
    assert cfg["agent_docs"]["no_change"] == "sem mudança"  # default mantido


@pytest.mark.parametrize("toml", ['main_brnach = "x"\n', '[diff_guard]\nprod_pattern = ["x"]\n'])
def test_typo_is_an_error(tmp_path: Path, toml: str) -> None:
    (tmp_path / ".ai-kit.toml").write_text(toml, encoding="utf-8")
    with pytest.raises(SystemExit, match="desconhecida"):
        kit_config.load(tmp_path)


def test_template_config_loads() -> None:
    assert kit_config.load(TEMPLATE)["main_branch"] == "main"
