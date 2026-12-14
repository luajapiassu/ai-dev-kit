"""Pure-logic tests for the CI diff guard. Secret-shaped strings are built by concatenation
so this file never looks like a leak itself."""

from __future__ import annotations

import kit_config
from ci_diff_guard import added_lines, adr_rewrites, scan

HOST = "db.prod" + ".example.com"
CFG = kit_config.load()
CFG["diff_guard"] = {
    "prod_patterns": [r"db\.prod\.example\.com", "AccountName=prodstore;"],
    "skip_files": ["scripts/check_env.py"],
}

DIFF = """diff --git a/shared/x.py b/shared/x.py
--- a/shared/x.py
+++ b/shared/x.py
@@ -10,0 +11,2 @@ def f():
+    path = "C:\\\\Users\\\\fulano\\\\Downloads\\\\base.xlsx"
+    ok = 1
diff --git a/old.py b/old.py
--- a/old.py
+++ /dev/null
@@ -1 +0,0 @@
-gone = 1
"""


def test_added_lines_tracks_file_and_line_numbers():
    assert added_lines(DIFF) == [
        ("shared/x.py", 11, '    path = "C:\\\\Users\\\\fulano\\\\Downloads\\\\base.xlsx"'),
        ("shared/x.py", 12, "    ok = 1"),
    ]


def _hits(path: str, text: str) -> list[str]:
    return scan([(path, 1, text)], CFG)


def test_blocks_leaks_in_code():
    host = HOST
    assert _hits("shared/a.py", r'p = "C:\Users\fulano\x"') == ["shared/a.py:1: local machine path"]
    assert _hits("apps/web/a.ts", "const p = '/Users/fulano/dev/x'")
    assert _hits("shared/a.py", f'HOST = "{host}"')
    assert _hits("shared/a.py", "conn = 'AccountName=prodstore;AccountKey=" + "A" * 40 + "'")
    assert _hits("shared/a.py", "k = '" + "-----BEGIN RSA " + "PRIVATE KEY-----'")
    assert _hits("shared/a.py", "t = 'sk-ant-" + "x" * 30 + "'")
    assert _hits("shared/a.py", "password = '" + "hunter22xyz" + "'")


def test_lets_through_what_is_legitimate():
    host = HOST
    # docs may name prod in a warning, tests may fake it, CI paths are fine
    assert _hits("CLAUDE.md", f"never point at `{host}`") == []
    assert _hits("tests/unit/test_x.py", f'setattr(Config, "DATABASE_HOST", "{host}")') == []
    assert _hits("scripts/a.sh", "cd /home/runner/work/x") == []
    assert _hits("shared/a.py", 'password = os.environ["DB_PASS"]') == []
    assert _hits("shared/a.py", "password = '${DB_PASS}'") == []
    assert _hits("shared/a.py", f'HOST = "{host}"  # diff-guard: allow (doc example)') == []
    assert _hits("scripts/check_env.py", f'PROD_DB_HOST = "{host}"') == []
    # secrets are blocked in docs too
    assert _hits("docs/x.md", "AccountKey=" + "B" * 40)


def test_without_prod_patterns_only_prod_rule_is_off():
    assert scan([("a.py", 1, f'HOST = "{HOST}"')], kit_config.load()) == []
    assert scan([("a.py", 1, "t = 'sk-ant-" + "x" * 30 + "'")], kit_config.load())


def test_adr_delete_or_rename_is_caught():
    status = (
        "M\tdocs/adr/0009-gates.md\n"
        "D\tdocs/adr/0010-old.md\n"
        "R100\tdocs/adr/0011-a.md\tdocs/adr/2026-12-10-a.md\n"
        "A\tdocs/adr/2026-12-10-new.md\n"
    )
    assert adr_rewrites(status) == ["docs/adr/0010-old.md: deleted", "docs/adr/0011-a.md: renamed"]
