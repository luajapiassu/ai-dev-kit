"""Hook PostToolUse: depois de um `gh pr create` que deu certo, derruba os servidores locais.

As portas vêm do `.ai-kit.toml` ([dev_servers].ports; vazio = desligado). Mata a árvore a
partir do processo mais alto que ainda é node/python/uv (reloader do uvicorn, `uv run`,
`next dev`), nunca o terminal.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

CLIMB = {"node", "python", "python3", "pythonw", "uv", "uvicorn", "npm", "npx"}
WINDOWS = os.name == "nt"


def after_pr_created(payload: dict) -> bool:
    cmd = payload.get("tool_input", {}).get("command", "")
    return bool(re.search(r"gh\s+pr\s+create", cmd)) and bool(
        re.search(r"/pull/\d+", json.dumps(payload.get("tool_response", "")))
    )


def netstat_pids(text: str, port: int) -> set[int]:
    pids = set()
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[3] == "LISTENING" and parts[1].endswith(f":{port}"):
            pids.add(int(parts[4]))
    return pids


def climb(pid: int, table: dict[int, tuple[int, str]]) -> int:
    while (parent := table.get(pid, (0, ""))[0]) in table:
        if Path(table[parent][1]).stem.lower() not in CLIMB:
            break
        pid = parent
    return pid


def descendants(pid: int, table: dict[int, tuple[int, str]]) -> list[int]:
    out, todo = [], [pid]
    while todo:
        p = todo.pop(0)
        out.append(p)
        todo += sorted(c for c, (ppid, _) in table.items() if ppid == p and c not in out)
    return out


def _run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def process_table() -> dict[int, tuple[int, str]]:
    if WINDOWS:
        ps = 'Get-CimInstance Win32_Process | % { "$($_.ProcessId) $($_.ParentProcessId) $($_.Name)" }'
        text = _run("powershell", "-NoProfile", "-Command", ps)
    else:
        text = _run("ps", "-A", "-o", "pid=,ppid=,comm=")
    table = {}
    for line in text.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            table[int(parts[0])] = (int(parts[1]), parts[2].strip())
    return table


def listening(port: int) -> set[int]:
    if WINDOWS:
        return netstat_pids(_run("netstat", "-ano", "-p", "TCP"), port)
    return {int(p) for p in _run("lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t").split()}


def main() -> None:
    payload = json.load(sys.stdin)
    if not after_pr_created(payload):
        return
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    import kit_config

    ports = kit_config.load()["dev_servers"]["ports"]
    if not ports:
        return
    table, killed = process_table(), []
    for port in ports:
        for pid in listening(port):
            top = climb(pid, table)
            if WINDOWS:
                _run("taskkill", "/PID", str(top), "/T", "/F")
            else:
                for p in reversed(descendants(top, table)):
                    try:
                        os.kill(p, signal.SIGTERM)
                    except OSError:
                        pass
            killed.append(f"{port}: {table.get(top, (0, '?'))[1]} #{top}")
    if killed:
        print(json.dumps({"systemMessage": f"Servidores locais derrubados após o PR: {', '.join(killed)}"}))


if __name__ == "__main__":
    main()
