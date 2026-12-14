from __future__ import annotations

import importlib.util

from conftest import TEMPLATE

spec = importlib.util.spec_from_file_location(
    "kill_dev_servers", TEMPLATE / ".claude" / "hooks" / "kill_dev_servers.py"
)
kds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kds)

NETSTAT = """
  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:3000           0.0.0.0:0              LISTENING       111
  TCP    [::]:3000              [::]:0                 LISTENING       111
  TCP    127.0.0.1:30001        0.0.0.0:0              LISTENING       999
  TCP    127.0.0.1:3000         127.0.0.1:5555         ESTABLISHED     222
"""

# pid -> (ppid, nome): terminal > uv > python (reloader) > python (worker na porta)
TABLE = {
    10: (1, "bash"),
    20: (10, "uv.exe"),
    30: (20, "python.exe"),
    40: (30, "python.exe"),
    50: (40, "node"),
}


def test_netstat_listening_pids_for_the_exact_port():
    assert kds.netstat_pids(NETSTAT, 3000) == {111}


def test_climb_stops_below_the_terminal():
    assert kds.climb(40, TABLE) == 20


def test_descendants_include_the_whole_tree():
    assert kds.descendants(20, TABLE) == [20, 30, 40, 50]


def test_only_after_a_pr_was_created():
    ok = {"tool_input": {"command": "gh pr create --title t"},
          "tool_response": {"stdout": "https://github.com/o/r/pull/12\n"}}  # fmt: skip
    assert kds.after_pr_created(ok)
    assert not kds.after_pr_created({**ok, "tool_response": {"stderr": "failed"}})
    assert not kds.after_pr_created({**ok, "tool_input": {"command": "gh pr view 12"}})
