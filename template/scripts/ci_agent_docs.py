"""CI: every PR says whether the agent instructions it touches are still true.

Instructions rot when code changes and nobody rereads the text that describes it. The PR
description answers "Instruções de agente": the files it updated, or `sem mudança` and
why. This check fails when the answer is missing or empty, and lists the instruction files
that govern the changed paths (each `AGENTS.md` from the file's folder up to the root), so
whoever writes the answer knows what to reread.

It does not judge the answer; the point is that someone (usually the agent opening the PR)
has to look. Heading and the "no change" words come from `.ai-kit.toml` [agent_docs].
Why: docs/adr/2026-12-14-agents-md-como-fonte.md.

    python3 scripts/ci_agent_docs.py <base-sha> <pr-body-file>
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

import kit_config

CFG = kit_config.load()
HEADING = CFG["agent_docs"]["heading"]


def is_instruction_file(path: str, cfg: dict = CFG) -> bool:
    """AGENTS.md / CLAUDE.md anywhere, plus the files and folders the config lists."""
    docs = cfg["agent_docs"]
    return (
        PurePosixPath(path).name in {"AGENTS.md", "CLAUDE.md"}
        or path in docs["instruction_files"]
        or path.startswith(tuple(docs["instruction_prefixes"]))
    )


def governing_docs(changed: list[str], exists) -> list[str]:
    """Every AGENTS.md on the way from each changed file's folder up to the root."""
    docs: set[str] = set()
    for path in changed:
        folder = PurePosixPath(path).parent
        while True:
            candidate = str(folder / "AGENTS.md") if str(folder) != "." else "AGENTS.md"
            if exists(candidate):
                docs.add(candidate)
            if str(folder) == ".":
                break
            folder = folder.parent
    return sorted(docs, key=lambda d: (d.count("/"), d), reverse=True)


def answer(body: str, heading: str = HEADING) -> str | None:
    """Text under the heading, without HTML comments; None when the heading is missing."""
    lines = body.replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        if line.strip().lower() == heading.lower():
            section = []
            for rest in lines[i + 1 :]:
                if rest.startswith("## "):
                    break
                section.append(rest)
            text = re.sub(r"<!--.*?-->", "", "\n".join(section), flags=re.S)
            return text.strip()
    return None


def problems(body: str, changed: list[str], cfg: dict = CFG) -> list[str]:
    docs = cfg["agent_docs"]
    heading, no_change = docs["heading"], docs["no_change"]
    text = answer(body, heading)
    if text is None:
        return [f'the PR description has no "{heading}" section (.github/pull_request_template.md)']
    if not text:
        return [f'"{heading}" is empty: list the files you updated, or "{no_change}: <why>"']
    touched = [p for p in changed if is_instruction_file(p, cfg)]
    match = re.search(re.escape(no_change) + r"\W*(.*)", text, flags=re.I | re.S)
    if match and not touched and len(match.group(1).strip()) < docs["min_reason"]:
        return [f'"{no_change}" needs a reason: why none of the files listed above went stale']
    return []


def main(base: str, body_file: str) -> int:
    changed = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    docs = governing_docs(changed, lambda p: Path(p).is_file())
    print("Instruction files that govern this PR's changes (reread them):")
    for doc in docs:
        print(f"  {doc}")
    found = problems(Path(body_file).read_text(encoding="utf-8"), changed)
    for problem in found:
        print(f"::error::{problem}")
    if found:
        print(
            "Edit the PR description, then re-run this job "
            "(gh run rerun <run-id> --failed): it reads the description live."
        )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
