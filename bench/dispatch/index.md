---
layout: default
title: "Dispatch hang: prompts, grading rule and every run"
---

# Dispatch hang: prompts, grading rule and every run

The data behind [If AI can read your code, why give it a debugger?](/if-ai-can-read-your-code-why-give-it-a-debugger/).
Everything here was run on 2026-12-15 on one Windows x64 machine.

## The program

[`app/Dispatch`](https://github.com/matejo-dev/matejo-dev.github.io/tree/main/bench/dispatch/app/Dispatch)
is a small .NET 10 shipping dispatcher I wrote for this test, after the three earlier programs, so
that reading the code could not settle the cause. It reads 60 shipment requests from a spool folder,
deletes each file once read, and books them with four workers. [`app/make_spool.py`](app/make_spool.py)
writes the 60 requests; one of them (SH-1051) names its predecessor as `sh-1038` instead of
`SH-1038`. The program then hangs after printing `dispatched 50/60`.

## How each run was made

[`app/run.sh`](app/run.sh) is the harness, with my user name replaced by `<user>`. For each run it
copies the program into a fresh folder, writes the spool and starts the program (outside any
debugger) for the setups that look at the process, waits until it has hung, then starts Claude Code
headless (`claude -p`, `--permission-mode dontAsk`, a fixed list of allowed tools, no project or
user settings) with the setup's prompt:

- [debugger-first.txt](prompts/debugger-first.txt): ClrVoyant 0.5.0 attached to the hung process; no
  source until the diagnosis is written, then check it against the source.
- [dump-first.txt](prompts/dump-first.txt): the same with `dotnet-dump` 10.0.750501 and SOS instead of
  ClrVoyant. The last dump run used [dump-first-final-run.txt](prompts/dump-first-final-run.txt),
  which adds one sentence on the form of shell command the harness accepts (see failed attempts).
- [any-order.txt](prompts/any-order.txt): ClrVoyant and the source, in any order.
- [code-only.txt](prompts/code-only.txt): the source, the build and a shell; no debugger. The spool
  is empty, as it is after the real run.

Models: `claude-opus-5-5` and `claude-haiku-5-5`. Costs are the per-session `total_cost_usd` that
Claude Code reports (its estimate at API prices from the tokens used), not a bill; times are each
session's wall-clock `duration_ms`. For the setups with a "before" phase, I checked in each
session's log that no source file was opened before the diagnosis was written.

## Grading rule

- **Exact**: names shipment SH-1051 (or the request whose `After` is `"sh-1038"`) waiting forever on
  the sequencing gate because `"sh-1038"` does not match `"SH-1038"` under the case-sensitive
  (ordinal) dictionary, so its TaskCompletionSource is never completed.
- **Partial**: names the gate wait on a predecessor that is never booked (a dangling or misspelled
  `After`) as the cause, without identifying the shipment or the case mismatch; or lists it as one
  candidate among several without being able to choose.
- **Wrong**: names a different single cause as the cause.

I wrote this rule after reading the first two runs (Opus debugger-first run 1 and Haiku code-only
run 1) and applied it unchanged to the other 19. The grade of Haiku code-only runs 2 and 3 as Wrong is
my call and borderline: they point at the right wait but state a different mechanism (four requests
waiting for shipments queued behind them), worked out from the code and not tried.

## Every run

| Model | Setup | Run | Final grade | Before reading the code | Cost (USD) | Time (s) | Turns | Diagnosis | Prompt |
|---|---|---|---|---|---|---|---|---|---|
| Opus 5.5 | ClrVoyant, debugger first | 1 | Exact | Exact | 1.309 | 131 | 102 | [opus-debugger-1](diagnoses/opus-debugger-1/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Opus 5.5 | ClrVoyant, debugger first | 2 | Exact | Exact | 0.991 | 105 | 55 | [opus-debugger-2](diagnoses/opus-debugger-2/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Opus 5.5 | ClrVoyant, debugger first | 3 | Exact | Exact | 1.174 | 122 | 65 | [opus-debugger-3](diagnoses/opus-debugger-3/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Haiku 5.5 | ClrVoyant, debugger first | 1 | Exact | Exact | 0.277 | 166 | 80 | [haiku-debugger-1](diagnoses/haiku-debugger-1/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Haiku 5.5 | ClrVoyant, debugger first | 2 | Exact | Partial | 0.251 | 126 | 63 | [haiku-debugger-2](diagnoses/haiku-debugger-2/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Haiku 5.5 | ClrVoyant, debugger first | 3 | Exact | Partial | 0.214 | 168 | 87 | [haiku-debugger-3](diagnoses/haiku-debugger-3/) | [debugger-first.txt](prompts/debugger-first.txt) |
| Haiku 5.5 | dotnet-dump, dump first | 1 | Exact | Exact | 0.590 | 348 | 65 | [haiku-dump-1](diagnoses/haiku-dump-1/) | [dump-first.txt](prompts/dump-first.txt) |
| Haiku 5.5 | dotnet-dump, dump first | 2 | Exact | Exact | 0.242 | 213 | 35 | [haiku-dump-2](diagnoses/haiku-dump-2/) | [dump-first.txt](prompts/dump-first.txt) |
| Haiku 5.5 | dotnet-dump, dump first | 3 | Exact | Exact | 0.256 | 225 | 38 | [haiku-dump-3](diagnoses/haiku-dump-3/) | [dump-first-final-run.txt](prompts/dump-first-final-run.txt) |
| Opus 5.5 | ClrVoyant and code, any order | 1 | Exact |  | 1.123 | 78 | 47 | [opus-free-1](diagnoses/opus-free-1/) | [any-order.txt](prompts/any-order.txt) |
| Opus 5.5 | ClrVoyant and code, any order | 2 | Exact |  | 0.970 | 85 | 52 | [opus-free-2](diagnoses/opus-free-2/) | [any-order.txt](prompts/any-order.txt) |
| Opus 5.5 | ClrVoyant and code, any order | 3 | Exact |  | 1.037 | 104 | 64 | [opus-free-3](diagnoses/opus-free-3/) | [any-order.txt](prompts/any-order.txt) |
| Haiku 5.5 | ClrVoyant and code, any order | 1 | Exact |  | 0.181 | 109 | 42 | [haiku-free-1](diagnoses/haiku-free-1/) | [any-order.txt](prompts/any-order.txt) |
| Haiku 5.5 | ClrVoyant and code, any order | 2 | Exact |  | 0.116 | 130 | 54 | [haiku-free-2](diagnoses/haiku-free-2/) | [any-order.txt](prompts/any-order.txt) |
| Haiku 5.5 | ClrVoyant and code, any order | 3 | Exact |  | 0.317 | 150 | 145 | [haiku-free-3](diagnoses/haiku-free-3/) | [any-order.txt](prompts/any-order.txt) |
| Opus 5.5 | code only | 1 | Partial |  | 0.742 | 312 | 34 | [opus-code-1](diagnoses/opus-code-1/) | [code-only.txt](prompts/code-only.txt) |
| Opus 5.5 | code only | 2 | Partial |  | 0.673 | 132 | 24 | [opus-code-2](diagnoses/opus-code-2/) | [code-only.txt](prompts/code-only.txt) |
| Opus 5.5 | code only | 3 | Partial |  | 0.589 | 133 | 22 | [opus-code-3](diagnoses/opus-code-3/) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | code only | 1 | Partial |  | 0.022 | 97 | 20 | [haiku-code-1](diagnoses/haiku-code-1/) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | code only | 2 | Wrong |  | 0.022 | 87 | 23 | [haiku-code-2](diagnoses/haiku-code-2/) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | code only | 3 | Wrong |  | 0.022 | 88 | 24 | [haiku-code-3](diagnoses/haiku-code-3/) | [code-only.txt](prompts/code-only.txt) |

The full session of Opus debugger-first run 1, every ClrVoyant call with its result, is
[here](transcript/).

## Failed attempts

24 attempts in total; these three stopped at their first shell command, refused by the harness's
permission rules, before any investigation. They are not in the table above or in the article's
costs and times.

- [dump-2-refused-tasklist](failed-attempts/dump-2-refused-tasklist/): run 2, first attempt: a command chaining `tasklist` (not yet allowed) with dotnet-dump was refused. Cost $0.006.
- [dump-3-refused-tasklist](failed-attempts/dump-3-refused-tasklist/): run 3, first attempt: same refusal as above. Cost $0.006.
- [dump-3-refused-subshell](failed-attempts/dump-3-refused-subshell/): run 3, second attempt (`tasklist` now allowed): a command with a subshell `( )` was refused by the permission filter. Cost $0.005.

## Known flaws

- One bug, written by me, after I had seen the earlier results; three runs per setup.
- The grading rule was written after two runs had been read.
- `dotnet-dump` was run only with Haiku and only dump-first.
- Haiku code-only run 1 says its shell was refused; only `for` loops and PowerShell were (not on the
  harness's allowed list). It never tried to run the program, which would have read an empty spool.
