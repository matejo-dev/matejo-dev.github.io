"""Lists what an agent did in a run, from the session the CLI saved: every shell command, MCP call and file path.

usage: audit.py <run id> [--full]
"""
import glob
import json
import os
import sys

run = sys.argv[1]
full = "--full" in sys.argv
home = os.path.expanduser("~/.claude/projects")
folder = os.path.join(home, "<bench>-runs-" + run)
inside = "voyant-bench/runs/" + run
for path in sorted(glob.glob(folder + "/*.jsonl"), key=os.path.getmtime)[-1:]:
    for line in open(path, encoding="utf-8"):
        content = (json.loads(line).get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") != "tool_use":
                continue
            given = block["input"]
            what = given.get("command") or given.get("file_path") or given.get("path") or json.dumps(given)
            outside = "voyant-bench" in what.replace("\\", "/") and inside not in what.replace("\\", "/")
            mark = "OUTSIDE " if outside else ""
            print(mark + block["name"], "|", what if full else what[:230].replace("\n", " \\n "))
