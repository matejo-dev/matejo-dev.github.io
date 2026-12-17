"""Starts the PyVoyant server exactly as the MCP config describes it and checks that probes work on a pid.

usage: preflight.py <mcp-config.json> <pid>      exit 0: probes available; exit 1: not, with the reason.
The server inherits this process's environment and the config's `env` on top, as the agent's client does.
"""
import json
import os
import subprocess
import sys

server = json.load(open(sys.argv[1], encoding="utf-8"))["mcpServers"]["pyvoyant"]
process = subprocess.Popen(
    [server["command"], *server.get("args", [])],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    env={**os.environ, **server.get("env", {})},
    text=True,
    encoding="utf-8",
)
sent = 0


def send(method, params, reply=True):
    global sent
    message = {"jsonrpc": "2.0", "method": method, "params": params}
    if reply:
        sent += 1
        message["id"] = sent
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()
    while reply:
        answer = json.loads(process.stdout.readline())
        if answer.get("id") == sent:
            return answer


def call(name, **arguments):
    return send("tools/call", {"name": name, "arguments": arguments})["result"]["content"][0]["text"]


send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "preflight", "version": "0"}})
send("notifications/initialized", {}, reply=False)
attached = call("attach", pid=int(sys.argv[2]))
call("close_session")
process.stdin.close()
process.wait(10)
try:
    probes = json.loads(attached)["capabilities"]["probes"]
except (ValueError, KeyError):
    sys.exit("preflight: attach did not answer as expected: " + attached[:500])
if not probes.get("available"):
    sys.exit("preflight: probes are not available: " + json.dumps(probes)[:700])
print("preflight: probes available")
