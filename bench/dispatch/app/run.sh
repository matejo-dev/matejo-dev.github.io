#!/usr/bin/env bash
# usage: run.sh <bug1..bug4> <haiku|opus>-<debugger|code|dump|free> <n>
# debugger: ClrVoyant, debugger before source; dump: dotnet-dump, dump before source;
# free: ClrVoyant and source in any order; code: source and shell only.
live=no; case $2 in *-debugger|*-dump|*-free) live=yes;; esac
set -u
B="C:/Users/<user>/Documents/voyant-bench"; bug=$1; cfg=$2; n=$3
id="$bug-$cfg-$n"; R="$B/runs/$id"; [ -e "$R" ] && { echo "$id exists"; exit 1; }
case $bug in
  bug1) APP=Fulfillment; NAME=Fulfillment; SRC=Fulfillment; BIN=Fulfillment/bin/Debug/net10.0
        OUT=$'loaded 2000 orders\n  250 orders priced\n  500 orders priced\n  750 orders priced\n  1000 orders priced'; last="1000 orders";;
  bug2) APP=Fulfillment; NAME=Fulfillment; SRC=Fulfillment; BIN=Fulfillment/bin/Debug/net10.0
        OUT=$'loaded 2000 orders\n  250 orders priced\n  500 orders priced\n  750 orders priced'; last="750 orders";;
  bug3) APP=InventoryImport; NAME=InventoryImport; SRC=InventoryImport/src/InventoryImport; BIN=InventoryImport/src/InventoryImport/bin/Debug/net10.0
        OUT=$'Inventory snapshot import\nReading opening count\nPrepared 4 records for opening count\nPublished 4 records for opening count\nReading replenishment\nPrepared 3 records for replenishment\nPublished 3 records for replenishment\nReading closing count\nPrepared 2 records for closing count'; last="Prepared 2 records for closing count";;
  bug4) APP=Dispatch; NAME=Dispatch; SRC=Dispatch; BIN=Dispatch/bin/Debug/net10.0
        OUT=$'read 60 shipment requests from the spool\n  dispatched 10/60\n  dispatched 20/60\n  dispatched 30/60\n  dispatched 40/60\n  dispatched 50/60'; last="dispatched 50/60";;
esac
mkdir -p "$R" && cp -r "$B/templates/$bug/$APP" "$R/"
case $cfg in haiku-*) model=claude-haiku-5-5;; opus-*) model=claude-opus-5-5;; esac
# bug4: the order systems drop the requests in the spool just before the run; the program deletes them once read.
[ "$bug" = bug4 ] && [ $live = yes ] && python -I "C:/Users/<user>/Documents/voyant-launch/demo4-tools/make_spool.py" "$R/$BIN/spool" >/dev/null
EXEW="$(cygpath -w "$R/$BIN/$NAME.exe")"
if [ $live = yes ]; then
  log="$R/program-output.txt"; pidf="$R/program.pid"
  # The pid goes to a file: a child process inherits PowerShell's stdout pipe, so $(...) would never see EOF.
  powershell -NoProfile -Command "\$p = Start-Process -FilePath '$EXEW' -WorkingDirectory '$(cygpath -w "$R/$BIN")' -RedirectStandardOutput '$(cygpath -w "$log")' -NoNewWindow -PassThru; Set-Content -Path '$(cygpath -w "$pidf")' -Value \$p.Id" </dev/null >/dev/null 2>&1
  pid=$(tr -d '\r\n' < "$pidf")
  for i in $(seq 1 60); do grep -q "$last" "$log" 2>/dev/null && break; sleep 1; done; sleep 10
  grep -q "$last" "$log" || { echo "$id: program did not reach '$last'"; }
  ro=("Bash(tasklist:*)" "Bash(cd:*)" "Bash(grep:*)" "Bash(awk:*)" "Bash(cut:*)" "Bash(sort:*)" "Bash(uniq:*)" "Bash(wc:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(cat:*)" "Bash(echo:*)" "Bash(tr:*)" "Bash(ls:*)")
  case $cfg in
    *-debugger) tpl=prompt-debugger.txt; mcp="$B/mcp-clrvoyant.json"; allow=(mcp__clrvoyant Write Edit);;
    *-dump)     tpl=prompt-dump.txt;     mcp="$B/mcp-none.json";      allow=("Bash(dotnet-dump:*)" "Bash(timeout:*)" "${ro[@]}" Write Edit);;
    *-free)     tpl=prompt-free.txt;     mcp="$B/mcp-clrvoyant.json"; allow=(mcp__clrvoyant "Bash(timeout:*)" "Bash(dotnet:*)" "${ro[@]}" Write Edit);;
  esac
  prompt=$(sed -e "s|{PID}|$pid|g" -e "s|{EXE}|${EXEW//\\/\\\\}|g" "$B/$tpl")
else
  pid=""; prompt=$(cat "$B/prompt-code.txt")
  mcp="$B/mcp-none.json"; allow=("Bash(timeout:*)" "Bash(dotnet:*)" "Bash(cd:*)" "Bash(grep:*)" "Bash(awk:*)" "Bash(cut:*)" "Bash(sort:*)" "Bash(uniq:*)" "Bash(wc:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(cat:*)" "Bash(cmp:*)" "Bash(echo:*)" "Bash(tr:*)" "Bash(ls:*)" Write Edit)
fi
prompt="${prompt//\{OUTPUT\}/$OUT}"; prompt="${prompt//\{NAME\}/$NAME}"; prompt="${prompt//\{SRC\}/$SRC}"; prompt="${prompt//\{BIN\}/$BIN}"
printf '%s\n' "$prompt" > "$R/prompt.txt"
echo "$(date +%T) start $id model=$model pid=$pid"
cd "$R" && timeout 1500 claude -p --model "$model" --output-format json --setting-sources project \
  --strict-mcp-config --mcp-config "$mcp" --permission-mode dontAsk --allowedTools "${allow[@]}" \
  --max-budget-usd 8 < "$R/prompt.txt" > "$R/result.json" 2> "$R/stderr.txt"
rc=$?
[ -n "$pid" ] && powershell -NoProfile -Command "Stop-Process -Id $pid -Force -EA SilentlyContinue" >/dev/null
# memory dumps are 100+ MB: record their names, then delete them
find "$R" -type f -size +50M -printf "%f %s\n" > "$R/deleted-large-files.txt" 2>/dev/null; find "$R" -type f -size +50M -delete
echo "$(date +%T) end $id rc=$rc $(python -I -c "import json,sys,os;d=json.load(open(sys.argv[1]));print('cost=%.3f turns=%s dur=%ss diag=%s'%(d.get('total_cost_usd',0),d.get('num_turns'),round(d.get('duration_ms',0)/1000),'yes' if os.path.exists(sys.argv[2]) else 'NO'))" "$R/result.json" "$R/diagnosis.md" 2>/dev/null || echo 'no json')"
