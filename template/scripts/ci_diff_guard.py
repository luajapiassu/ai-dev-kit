"""Diff guard for CI: what a PR adds must not leak or rewrite history.

Runs on the lines a PR *adds* (`git diff BASE...HEAD`), so what already exists never trips
it. Blocks:

- local machine paths (C:\\Users\\..., /Users/<name>/, /home/<name>/) in code or config;
- production hosts in code or config, from `.ai-kit.toml` [diff_guard].prod_patterns
  (docs may name them in a warning);
- things shaped like secrets (storage keys, private keys, tokens, literal passwords);
- deleting or renaming an ADR (CLAUDE.md: never delete or rewrite an ADR; supersede it).

These used to be only in the /pr-review skill, which runs only if someone remembers. A line
that is a deliberate exception carries `diff-guard: allow` and the PR says why.
Why: docs/adr/2026-12-14-testes-de-contrato.md.

    python3 scripts/ci_diff_guard.py <base-sha>
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass

import kit_config

ALLOW_MARK = "diff-guard: allow"
# This guard itself; files whose job is to name prod come from the config.
SKIP_FILES = {"scripts/ci_diff_guard.py"}
SKIP_SUFFIXES = (".lock", "package-lock.json", ".svg", ".min.js")
DOC_SUFFIXES = (".md", ".mdx", ".txt")


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: re.Pattern[str]
    in_docs: bool  # also checked in .md/.txt files
    in_tests: bool = True  # tests may fake a prod host to prove a guard refuses it


def rules(cfg: dict) -> list[Rule]:
    prod = cfg["diff_guard"]["prod_patterns"]
    if not prod:
        return RULES
    host = Rule("production host", re.compile("|".join(prod)), in_docs=False, in_tests=False)
    return [RULES[0], host, *RULES[1:]]


RULES = [
    Rule(
        "local machine path",
        re.compile(
            r"[A-Za-z]:[\\/]+Users[\\/]+\w|/Users/[a-z][\w.-]+/|/home/(?!runner/)[a-z][\w.-]+/"
        ),
        in_docs=False,
    ),
    Rule(
        "storage account key",
        re.compile(r"AccountKey=[A-Za-z0-9+/]{20,}={0,2}"),
        in_docs=True,
    ),
    Rule("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), in_docs=True),
    Rule(
        "API token",
        re.compile(
            r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}"
            r"|\bxox[abps]-[A-Za-z0-9-]{10,}|\bBearer\s+[A-Za-z0-9._~+/-]{30,}"
        ),
        in_docs=True,
    ),
    Rule(
        "literal password",
        re.compile(r"""(?i)\b(password|passwd|pwd|secret)\s*[:=]\s*["'][^"'\s$<{]{8,}["']"""),
        in_docs=False,
    ),
]


def added_lines(diff: str) -> list[tuple[str, int, str]]:
    """(path, new line number, text) for each added line of a `git diff -U0`."""
    out: list[tuple[str, int, str]] = []
    path, line_no, prev = "", 0, ""
    for line in diff.splitlines():
        is_header, prev = line.startswith("+++ ") and prev.startswith("--- "), line
        if is_header:
            path = line[6:] if line.startswith("+++ b/") else ""
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            line_no = int(m.group(1)) if m else 0
        elif line.startswith("+") and path:
            out.append((path, line_no, line[1:]))
            line_no += 1
    return out


def scan(lines: list[tuple[str, int, str]], cfg: dict) -> list[str]:
    skip = SKIP_FILES | set(cfg["diff_guard"]["skip_files"])
    active = rules(cfg)
    hits = []
    for path, line_no, text in lines:
        if path in skip or path.endswith(SKIP_SUFFIXES) or ALLOW_MARK in text:
            continue
        is_doc = path.endswith(DOC_SUFFIXES)
        is_test = path.startswith("tests/") or "/tests/" in path
        for rule in active:
            if not rule.in_docs and is_doc or not rule.in_tests and is_test:
                continue
            if rule.pattern.search(text):
                hits.append(f"{path}:{line_no}: {rule.name}")
    return hits


def adr_rewrites(name_status: str, adr_dir: str = "docs/adr") -> list[str]:
    """ADR files a PR deletes or renames (`git diff --name-status` output)."""
    bad = []
    for line in name_status.splitlines():
        parts = line.split("\t")
        status, old = parts[0], parts[1] if len(parts) > 1 else ""
        if status[:1] in ("D", "R") and old.startswith(adr_dir.rstrip("/") + "/") and old.endswith(".md"):
            bad.append(f"{old}: {'deleted' if status[0] == 'D' else 'renamed'}")
    return bad


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    base = argv[0]
    cfg = kit_config.load()
    adr_dir = cfg["contracts"]["adr_dir"]
    hits = scan(added_lines(_git("diff", "-U0", "--no-color", f"{base}...HEAD")), cfg)
    adrs = adr_rewrites(_git("diff", "--name-status", "-M", f"{base}...HEAD", "--", adr_dir), adr_dir)
    for hit in hits:
        path, line_no, what = hit.split(":", 2)
        print(f"::error file={path},line={line_no}::{what.strip()} in an added line")
    for adr in adrs:
        print(f"::error::ADR {adr}. Never delete or rewrite an ADR: supersede it with a new one.")
    if hits or adrs:
        print(f"Diff guard: {len(hits)} finding(s), {len(adrs)} ADR change(s). "
              f"A deliberate exception carries `{ALLOW_MARK}` on the line.")  # fmt: skip
        return 1
    print("Diff guard: nothing found in the added lines.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
