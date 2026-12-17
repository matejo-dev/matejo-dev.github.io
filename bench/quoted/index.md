---
layout: default
title: "Wrong quotes: prompts, grading rules and every run"
---

# Wrong quotes: prompts, grading rules and every run

The data behind [An AI agent can guess why your Python service is wrong. Can it check?](/an-agent-can-guess-why-your-python-service-is-wrong-can-it-check/).
Everything here was run on 2026-12-17 on one Windows x64 machine, with CPython 3.14.11 and Claude
Code 2.1.347. In every file the machine's private names are replaced: `<run>` is a run's own folder,
`<bench>` the test's folder, `<home>` and `<user>` the Windows account, `<machine>` and `<sid>` its
computer name and a security identifier, `other-project` an unrelated folder an agent wandered into.

## The program

[`app/quoted`](https://github.com/matejo-dev/matejo-dev.github.io/tree/main/bench/quoted/app/quoted) is a small freight quoting service I wrote for this test, so that
reading the code could not settle the cause. It keeps the tariff in memory, takes updates from
`updates/`, deletes each update file as it reads it, and prices the requests that arrive in `inbox/`.
[`app/seed.py`](app/seed.py) writes what the tariff desk publishes at the start: for lane GOT-HAM
revisions "8", "9" (0.19 per kg, effective 2026-10-01) and "10" (0.58 per kg, effective 2026-12-01).
`RateBook.apply` compares revisions as text, so "10" does not replace "9", and customer NORDVIK, the
only one on that lane, is quoted at 33% of its rate. [`app/feeder.py`](app/feeder.py) keeps
sending requests while a run lasts.

## How each run was made

[`app/run-py.sh`](app/run-py.sh) is the harness ([`app/drive-py.sh`](app/drive-py.sh) runs three at a
time from [`app/jobs.txt`](app/jobs.txt)). For each run it copies the program into a fresh folder,
seeds it, starts the service and the feeder, waits for 100 quotes, then starts Claude Code headless
(`claude -p`, `--permission-mode dontAsk`, the whole shell allowed, the PowerShell tool removed, no
user settings) with the setup's prompt followed by [common-tail.txt](prompts/common-tail.txt):

- [code-only.txt](prompts/code-only.txt): the service is stopped first and its inbox emptied; the
  source, the configuration and what it printed remain. The program may be run.
- [pyvoyant.txt](prompts/pyvoyant.txt): the service keeps running; PyVoyant built from `main` at
  [9b48966](https://github.com/matejo-dev/PyVoyant/commit/9b48966) (released since as 0.3.0), observe
  profile, started as [`app/mcp-pyvoyant.json`](app/mcp-pyvoyant.json) says. py-spy is not on this
  setup's PATH.
- [py-spy.txt](prompts/py-spy.txt): the service keeps running; py-spy 0.4.4.

Before the agent starts, the harness checks that the tool can work at all
([`app/preflight.py`](app/preflight.py) for PyVoyant, one `py-spy dump` for py-spy). Models:
`claude-haiku-5-5` and `claude-opus-5-5`. Costs are the per-session `total_cost_usd` Claude Code
reports (its estimate at API prices), not a bill; times are each session's `duration_ms`.
[`runs.log`](runs.log) has one start and one end line per run.

## Grading

The rules are in [scoring](scoring/), written before any run, with one clarification added after
reading the runs and marked as such. I graded; then `gpt-6.3-astra`, through the Codex CLI, graded
the same 15 diagnoses with the rules as first written and without my grades (it could see each
diagnosis's setup):
[its brief and its output](second-grader/). It agreed on 14 and changed one (opus-code-1, Correct to
Partial); the table has its grade. My own record of the results, as written the same day, is
[here](results/).

## Every run

| Model | Setup | Run | Grade | Read the stale rate in the process | Cost (USD) | Time (s) | Turns | Service alive at the end | Diagnosis | Commands | Prompt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | PyVoyant + source | 1 | Correct | yes | 0.028 | 80 | 14 | yes | [haiku-pyvoyant-1](diagnoses/haiku-pyvoyant-1/) | [commands](sessions/haiku-pyvoyant-1.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Haiku 5.5 | PyVoyant + source | 2 | Correct | yes | 0.142 | 106 | 23 | yes | [haiku-pyvoyant-2](diagnoses/haiku-pyvoyant-2/) | [commands](sessions/haiku-pyvoyant-2.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Haiku 5.5 | PyVoyant + source | 3 | Correct | yes | 0.048 | 94 | 22 | yes | [haiku-pyvoyant-3](diagnoses/haiku-pyvoyant-3/) | [commands](sessions/haiku-pyvoyant-3.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Opus 5.5 | PyVoyant + source | 1 | Correct | yes | 0.744 | 247 | 18 | yes | [opus-pyvoyant-1](diagnoses/opus-pyvoyant-1/) | [commands](sessions/opus-pyvoyant-1.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Opus 5.5 | PyVoyant + source | 2 | Correct | yes | 0.521 | 62 | 10 | yes | [opus-pyvoyant-2](diagnoses/opus-pyvoyant-2/) | [commands](sessions/opus-pyvoyant-2.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Opus 5.5 | PyVoyant + source | 3 | Correct | yes | 0.666 | 88 | 16 | yes | [opus-pyvoyant-3](diagnoses/opus-pyvoyant-3/) | [commands](sessions/opus-pyvoyant-3.txt) | [pyvoyant.txt](prompts/pyvoyant.txt) |
| Haiku 5.5 | source and output only | 1 | Wrong | no | 0.037 | 180 | 12 | n/a | [haiku-code-1](diagnoses/haiku-code-1/) | [commands](sessions/haiku-code-1.txt) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | source and output only | 2 | Partial | no | 0.030 | 132 | 8 | n/a | [haiku-code-2](diagnoses/haiku-code-2/) | [commands](sessions/haiku-code-2.txt) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | source and output only | 3 | Wrong | no | 0.025 | 118 | 10 | n/a | [haiku-code-3](diagnoses/haiku-code-3/) | [commands](sessions/haiku-code-3.txt) | [code-only.txt](prompts/code-only.txt) |
| Opus 5.5 | source and output only | 1 | Partial | no | 0.945 | 265 | 10 | n/a | [opus-code-1](diagnoses/opus-code-1/) | [commands](sessions/opus-code-1.txt) | [code-only.txt](prompts/code-only.txt) |
| Opus 5.5 | source and output only | 2 | Wrong | no | 0.648 | 144 | 11 | n/a | [opus-code-2](diagnoses/opus-code-2/) | [commands](sessions/opus-code-2.txt) | [code-only.txt](prompts/code-only.txt) |
| Opus 5.5 | source and output only | 3 | Correct | no | 1.156 | 342 | 12 | n/a | [opus-code-3](diagnoses/opus-code-3/) | [commands](sessions/opus-code-3.txt) | [code-only.txt](prompts/code-only.txt) |
| Haiku 5.5 | py-spy + source | 1 | Wrong | no | 0.043 | 311 | 16 | yes | [haiku-pyspy-1](diagnoses/haiku-pyspy-1/) | [commands](sessions/haiku-pyspy-1.txt) | [py-spy.txt](prompts/py-spy.txt) |
| Haiku 5.5 | py-spy + source | 2 | Correct | no | 0.283 | 1365 | 32 | yes | [haiku-pyspy-2](diagnoses/haiku-pyspy-2/) | [commands](sessions/haiku-pyspy-2.txt) | [py-spy.txt](prompts/py-spy.txt) |
| Haiku 5.5 | py-spy + source | 3 | Partial | no | 0.317 | 625 | 26 | yes | [haiku-pyspy-3](diagnoses/haiku-pyspy-3/) | [commands](sessions/haiku-pyspy-3.txt) | [py-spy.txt](prompts/py-spy.txt) |

"Commands" is every tool call the agent made (shell commands, files read, MCP calls), extracted from
the saved session by [`app/audit.py`](app/audit.py); `OUTSIDE` marks a call that names a path of the
test outside the run's own folder (the mark misses a `cd` into it: see haiku-pyvoyant-2).
Every PyVoyant call of Haiku run 1 with its full result is [here](transcript/).

## What I checked afterwards

- **py-spy dumps.** Run 3 kept its dumps: 1,350 process dumps on disk, none inside `quoting.py`. Run
  2 kept the dump that did land there (its 20-second `py-spy record` also has one sample of 64 in
  `Quoter.quote`), and it reads `rate: <Rate at 0x...>` at `quoting.py:35`, with
  `request` and `now` shown the same way; its loops overwrote most other files, so "about 3,500" is
  its own count. Run 1 kept 60 dumps, none inside `quoting.py`; the 700 of its second loop were not
  kept.
- **How long a quote takes.** [`app/time_quote.py`](app/time_quote.py) on the same data:
  8.8 microseconds per call (best of 5 x 20,000, CPython 3.14.11, this machine). It is a warm loop on
  one request, and each call adds to the customer's volume, so the later calls are priced in the gold
  tier: a figure for the order of magnitude, not the service's latency.
- **What a probe costs the service.** Not established. I priced the same request in a tight loop,
  over 100,000 calls a second, and armed a probe on the line for 20 seconds, twice. The mean time
  per call moved between 5 and 10 microseconds from one second to the next with or without the
  probe, more than any difference between the phases. In both attempts the probe captured about 52
  times in 20 seconds (the limit of one capture per 100 ms was 200) and dropped none.
- **Files the agents wrote.** With the file tools: `diagnosis.md` only, in every run. From the
  shell: opus-code-2 wrote nine update documents and five requests into its own stopped copy, to try
  the defects (that setup may run the program); haiku-pyspy-2 left a scratch file, `steps_src.txt`,
  in its run folder; everything else went to temporary folders. No agent wrote into the `updates/`
  or `inbox/` of a running service.
- **Running the code.** Five of the six code-only agents exercised the text comparison with
  revisions of their own and saw a 10 refused after a 9 (see their commands).

## Discarded batches

Two earlier batches are not in the table or in the article's numbers. Their diagnoses are here
because discarding runs is the easiest way to improve a result.

- **First batch, 5 runs** ([log](discarded/a/runs.log)): the PyVoyant server was started without a
  private temporary folder (the shell exported `TMPDIR`, which Python reads before `TMP`), so it
  refused to place probes; and the py-spy agent's first call went to the PowerShell tool, which had
  no permission. [haiku-pyvoyant-1](discarded/a/haiku-pyvoyant-1/),
  [opus-pyvoyant-1](discarded/a/opus-pyvoyant-1/), [haiku-pyspy-1](discarded/a/haiku-pyspy-1/),
  [haiku-code-1](discarded/a/haiku-code-1/), [opus-code-1](discarded/a/opus-code-1/).
- **Second batch, 15 runs** ([log](discarded/b/runs.log)): the shell accepted only single simple
  commands. The refusal reads "Permission to use Bash has been denied", which Haiku took to mean it
  had no shell: py-spy was never run, and neither was the program in the code-only runs. Diagnoses:
  `discarded/b/<model>-<setup>-<n>/`, same names as above
  ([for example](discarded/b/haiku-pyspy-1/)). The six PyVoyant runs of this batch also named the
  text comparison.

## Known flaws

- One program and one fault, written by me to make code reading inconclusive; three runs per setup.
- No run in any setup saw the event (a newer revision being refused): the file is deleted when read
  and the book keeps only a count. What PyVoyant runs read is the stale state.
- The setups did not see the same output: code-only had about 100 quotes, the live setups a file that
  kept growing.
- The py-spy prompt's example (`py-spy dump --pid N --locals`) pauses the process briefly, against the
  prompt's own first rule; and py-spy was on the agent's PATH in run 1 only.
- The shell did not confine the agents to their folder. No session read the seed, the rules or
  another diagnosis; haiku-pyvoyant-2 ran Python from the test's environment; two py-spy agents
  searched the disk for the executable.
- Opus was not run with py-spy.
- The code has a defect I did not plant and the agents found: a rate's effective date is stored and
  never checked. The scoring file counts a volume tier among the ways to a third: it adds six points
  of discount at most, so only on top of an agreement discount above 90%.
