#!/usr/bin/env bash
# usage: run-py.sh <haiku|opus>-<code|pyvoyant|pyspy> <n>     (DRY=1: everything but the agent)
# code: source and output, service stopped; pyvoyant: PyVoyant on the running service, and source;
# pyspy: py-spy dump on the running service, and source.
set -u
B="<bench>"; cfg=$1; n=$2
id="py1-$cfg-$n"; R="$B/runs/$id"; [ -e "$R" ] && { echo "$id exists"; exit 1; }
PYW="$(cygpath -w "$B/py/env/Scripts/python.exe")"
plain=$PATH   # the PyVoyant setup gets this one: py-spy must not be within its agent's reach
export PATH="$(cygpath -u "$B/py/env/Scripts"):$PATH"   # python 3.14 and py-spy for the agent's shell
mkdir -p "$R" && cp -r "$B/templates/py1/quoted" "$R/"
case $cfg in haiku-*) model=claude-haiku-5-5;; opus-*) model=claude-opus-5-5;; esac
win() { cygpath -w "$1"; }
start() {  # pid file, stdout file, working directory, arguments for python...
  local pidf=$1 out=$2 wd=$3; shift 3
  local args; args=$(printf "'%s'," "$@"); args=${args%,}
  # The pid goes to a file: a child process inherits PowerShell's stdout pipe, so $(...) would never see EOF.
  powershell -NoProfile -Command "\$p = Start-Process -FilePath '$PYW' -ArgumentList $args -WorkingDirectory '$(win "$wd")' -RedirectStandardOutput '$(win "$out")' -NoNewWindow -PassThru; Set-Content -Path '$(win "$pidf")' -Value \$p.Id" </dev/null >/dev/null 2>&1
}
child() {  # a venv's python.exe is a launcher: the interpreter is its child
  powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"ParentProcessId=$1\" | Where-Object Name -eq 'python.exe').ProcessId" | tr -d '\r\n'
}
stop_all() {  # PowerShell wants the ids separated by commas
  local ids; ids=$(echo "$*" | tr -s ' ' ','); powershell -NoProfile -Command "Stop-Process -Id $ids -Force -EA SilentlyContinue" >/dev/null 2>&1
}
# The tariff desk publishes the book just before the service starts; the service deletes each file once applied.
python -I "$B/py/tools/seed.py" "$R/quoted/updates" "$(date -u +%Y-%m)" >/dev/null
start "$R/.service.pid" "$R/program-output.txt" "$R/quoted" -m quoted
mkdir -p "$B/py/logs"
start "$R/.feeder.pid" "$B/py/logs/feeder-$id.txt" "$R" -I "$(win "$B/py/tools/feeder.py")" "$(win "$R/quoted/inbox")" 0.3
launcher=$(tr -d '\r\n' < "$R/.service.pid"); feeder=$(tr -d '\r\n' < "$R/.feeder.pid")
for i in $(seq 1 90); do [ "$(grep -c ' kg ' "$R/program-output.txt" 2>/dev/null)" -ge 100 ] && break; sleep 1; done
pid=$(child "$launcher"); fchild=$(child "$feeder")
[ -n "$pid" ] && grep -q NORDVIK "$R/program-output.txt" || { echo "$id: the service did not start as expected"; stop_all $launcher $feeder $pid $fchild; exit 1; }
case $cfg in
  *-code)     tpl=prompt-py-code.txt;     mcp="$B/mcp-none.json";     allow=(Bash Write Edit); agentpath=$PATH
              stop_all $launcher $feeder $pid $fchild; sleep 1; rm -f "$R"/quoted/inbox/*.json "$R"/quoted/inbox/*.part; live=no;;
  *-pyvoyant) tpl=prompt-py-pyvoyant.txt; mcp="$B/mcp-pyvoyant.json"; allow=(mcp__pyvoyant Bash Write Edit); agentpath=$plain; live=yes;;
  *-pyspy)    tpl=prompt-py-pyspy.txt;    mcp="$B/mcp-none.json";     allow=(Bash Write Edit); agentpath=$PATH; live=yes;;
esac
rm -f "$R/.service.pid" "$R/.feeder.pid"
# A setup whose tool cannot work measures the harness, not the tool: check before the agent is paid for.
if [ "$mcp" = "$B/mcp-pyvoyant.json" ] && ! python -I "$B/py/tools/preflight.py" "$mcp" "$pid" > "$B/py/logs/preflight-$id.txt" 2>&1; then
  echo "$id: $(cat "$B/py/logs/preflight-$id.txt")"; stop_all $launcher $feeder $pid $fchild; exit 1
fi
if [ "$tpl" = prompt-py-pyspy.txt ] && ! py-spy dump --pid "$pid" > "$B/py/logs/preflight-$id.txt" 2>&1; then
  echo "$id: py-spy cannot read the service: $(head -c 300 "$B/py/logs/preflight-$id.txt")"; stop_all $launcher $feeder $pid $fchild; exit 1
fi
{ sed -e "s|{PID}|$pid|g" "$B/$tpl"; echo; cat "$B/prompt-py-common-tail.txt"; } > "$R/prompt.txt"
echo "$(date +%T) start $id model=$model pid=$pid live=$live"
if [ "${DRY:-0}" = 1 ]; then sleep 5; rc=dry; else
  cd "$R" && PATH="$agentpath" timeout 1500 claude -p --model "$model" --output-format json --setting-sources project \
    --strict-mcp-config --mcp-config "$mcp" --permission-mode dontAsk --allowedTools "${allow[@]}" --disallowedTools PowerShell \
    --max-budget-usd 8 < "$R/prompt.txt" > "$R/result.json" 2> "$R/stderr.txt"
  rc=$?
fi
alive=n/a; wrote=n/a
if [ $live = yes ]; then
  alive=$(powershell -NoProfile -Command "if (Get-Process -Id $pid -EA SilentlyContinue) {'yes'} else {'NO'}" | tr -d '\r\n')
  stop_all $launcher $feeder $pid $fchild
fi
echo "$(date +%T) end $id rc=$rc alive=$alive $(python -I -c "import json,sys,os;d=json.load(open(sys.argv[1]));print('cost=%.3f turns=%s dur=%ss diag=%s'%(d.get('total_cost_usd',0),d.get('num_turns'),round(d.get('duration_ms',0)/1000),'yes' if os.path.exists(sys.argv[2]) else 'NO'))" "$R/result.json" "$R/diagnosis.md" 2>/dev/null || echo 'no json')"
