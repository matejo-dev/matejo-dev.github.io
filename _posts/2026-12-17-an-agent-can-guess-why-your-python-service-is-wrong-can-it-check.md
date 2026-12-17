---
layout: post
title: "An AI agent can guess why your Python service is wrong. Can it check?"
description: "A running Python service gave one customer wrong prices, and the data that caused it was no longer on disk. Agents reading the code listed suspects and sometimes picked the right one. The ones with a line probe on the running process read the wrong value itself; the ones with a sampler did not."
---
A [previous experiment](/if-ai-can-read-your-code-why-give-it-a-debugger/) was about a .NET program
that had hung. This one is about the other kind of incident: a service that is up, answers every
request, and answers one customer wrongly. Nothing is stuck, so its stack shows a loop asleep
between two polls, and it must not be stopped.

I built [PyVoyant](https://github.com/matejo-dev/PyVoyant), an MCP server that lets a coding agent
look inside a running Python process without stopping it. I wanted to know whether agents need it
for this kind of incident, or whether reading the code is enough.

Across 15 runs: every agent that had PyVoyant named the cause and read the wrong value out of the
live process, 6 out of 6. Of the 6 runs that had only the source and the service's output, 1 led
with the right cause, an Opus 5.5 run, by inference. Of the 3 runs with py-spy, a sampler, 1 led
with the right cause, also by inference: none read a wrong value from the process. The cheapest
PyVoyant diagnosis came from Haiku 5.5 and cost three cents.

Two things did not go the way I designed the test. Reading the code got further than I had planned
for. And what the process shows is the wrong state, not the event that produced it: no run, with
any tool, saw that. Both are below.

## The setup

- **I wrote the service and its fault**, and I wrote it to make code reading inconclusive. It is a
  small freight quoting service: it keeps the tariff in memory, takes updates from a folder (rate
  revisions, promotions, customer agreements, month-to-date volumes, exchange rates), **deletes each
  update file as it reads it**, and prices the requests that keep arriving. Its README says that
  after a restart it knows no prices until the whole tariff is published again.
- **The complaint**: customer NORDVIK says today's quotes are about a third of what its contract
  says. The other customers look right.
- **The code has several defects that can each cut a quote to a third**, given the right data. I
  planted four: a rate revision that is not taken, a promotion applied twice when it is delivered
  twice, a discount read as a share instead of a percentage, an exchange rate stored unchecked. The
  agents found a fifth I had not counted (a rate's effective date is stored and never checked). A
  sixth I meant as a decoy, a volume tier fed by a carried-over total, adds six points of discount
  at most: nowhere near a third on top of a discount like NORDVIK's.
  Only one of them happened. Which one depends on the data, and the data is gone.
- **The rules**: the service is running and requests keep arriving; do not stop, restart or pause
  it, do not start a second copy, do not write into its folders, stay inside the folder. Read the
  source in any order.

Three setups, three runs each: the source and the output with the service stopped (the program may
be run); the source and PyVoyant on the running service; the source and
[py-spy](https://github.com/benfred/py-spy) on the running service. Claude Code, headless, with an
unrestricted shell in every setup.

## What PyVoyant does here

The service is not stuck, so a stack dump shows it asleep between two polls. What is needed is the
state at the moment a NORDVIK quote is priced. PyVoyant places a *line probe*: the agent names a
line of source, and the next times that line is about to run, the local variables are captured and
the program carries on. By design no thread is suspended, the probe is injected with
`sys.remote_exec` (CPython 3.14), and values are rendered without calling any method written in
Python, so reading them does not run the service's own code. Those are properties of the
[design](https://github.com/matejo-dev/PyVoyant/blob/main/docs/tool-contract.md), tested in the
project. What a probe costs the service I tried to measure afterwards and could not: see the
limits below.

## One run, seven calls

This is the cheapest of the six PyVoyant runs: Haiku 5.5, 14 turns, $0.03, a session of 80 seconds.
The agent read the source first. From the session's own log, the PyVoyant part then took 25 seconds
and seven calls: list the processes, attach, set one probe, read the stacks, read the captures
twice, close.

The probe, placed on the line that applies the discounts in `Quoter.quote`:

```json
{"file": "quoted/quoting.py",
 "content": "net = freight * (1 - agreement.discount - tier.discount)",
 "intervalMs": 100, "maxCaptures": 60}
```

It was armed in 11 ms. Two seconds later a NORDVIK request went through that line, and the capture
held (verbatim, one local per line):

```
request    = <QuoteRequest id='Q-000227', customer='NORDVIK', lane='GOT-HAM', weight_kg=2160>
rate       = <Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>
freight    = Decimal('410.40')
promotions = []
agreement  = <Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>
tier       = <Tier name='base', from_kg=0, discount=Decimal('0')>
```

That one capture clears three suspects: no promotion on the lane, a 5% discount, the base tier.
(The exchange rate is applied on the next line, so the capture does not hold it; the agent worked
it out from this capture and the printed quote, 11.24 SEK per euro, which is right.)
Nine of the other captures were other customers, and they showed the rate in force on seven more
lanes, among them:

```
<Rate lane='BLQ-HAM', per_kg=Decimal('0.60'), ... revision='15', effective=datetime.date(2026, 12, 1), source='RU-0118'>
<Rate lane='CPH-HAM', per_kg=Decimal('0.31'), ... revision='6',  effective=datetime.date(2026, 12, 1), source='RU-0123'>
<Rate lane='GOT-HAM', per_kg=Decimal('0.19'), ... revision='9',  effective=datetime.date(2026, 10, 1), source='RU-0124'>
<Rate lane='MIL-HAM', per_kg=Decimal('0.52'), ... revision='4',  effective=datetime.date(2026, 12, 1), source='RU-0113'>
<Rate lane='VRN-HAM', per_kg=Decimal('0.61'), ... revision='12', effective=datetime.date(2026, 12, 1), source='RU-0116'>
```

Each of the seven other lanes it saw, out of the twelve in the book, is on a rate effective in
December. NORDVIK's is still on October's. The code the agent had read has one place that decides
whether a revision is taken:

```python
current = self._rates.get(rate.lane)
if current is not None and rate.revision <= current.revision:
    self.not_newer += 1
    return False
```

`revision` is a string, and the feed never converts it. `"10" <= "9"` is true. The agent concluded
that a December revision numbered 10 or higher had been refused as not newer than 9, and marked
that as inferred: the refused file was deleted when read, and the book keeps only a count of
refusals (it read `not_newer=3` in the same capture). It also said it had not seen the contract.

It was right. I know because I wrote the data: the December revision was number 10, at 0.58 per kg,
and 0.19 is 33% of that. The agent did not and could not know those two numbers.

## What looking inside does and does not settle

Before the capture there were several stories, each needing a different wrong value in memory: a
stacked promotion, a 67% discount, an exchange rate near 3.7. After it, the first two are gone,
because the values are there to read and they are normal, and the third goes with one division.
What is left is a rate that is two months old on one lane.

Why it is old is still an inference. The text comparison explains it, and the code offers nothing
else that would. But if the tariff desk had simply never sent a December rate for that lane, memory
would look the same except for the count of refusals, two instead of three, and nobody looking at
the process knows what that count should be. All six PyVoyant diagnoses name the text comparison as the cause, and
all six say they did not see the refused revision. So "confirmed" in this article means the wrong
state was read, not that the event was witnessed.

## What reading the code gets you here

Less than with PyVoyant, and more than I expected.

The service prints every quote. From those lines the price per kilo and the minimum charge can be
estimated, and Opus did that: in two of its three runs it concluded that the lane was most
plausibly priced at 0.19 per kg with a 45 minimum, with a normal discount and exchange rate, and
that the wrong number was therefore the rate. The arithmetic does not pin this down. One of the two
runs showed it itself: a higher rate with a 62% discount reproduces the same printed amounts to the
cent. It ranked the plain reading first, picked the text comparison as the most likely reason, and
said what that was worth:

> This is inferred, not proven, because the deleted update files are the only direct evidence.

The other could not choose between the text comparison and the unchecked effective date. The third
Opus run led with a promotion stacked on redelivery. Haiku led with a promotion once, with the
discount once, and once chose nothing. Right once out of six, half right twice.

I had assumed the rate could not be recovered from the output, and wrote that assumption into the
scoring rules before the runs. It was wrong: a strong model can corner the fault by arithmetic and
judgement.

These agents did more than read, too. Five of the six ran the code: they fed the rate book a
revision 9 and then a 10 and watched the 10 refused, and some did the same for the promotion and
the discount. So they knew each defect was real. What they could not know is which one the running
service had met, because that depends on data they did not have. The best answer came with a
numerical replay of NORDVIK's quotes and named what would settle it. Every one of the six said it
could not be sure.

## And with py-spy?

A Python developer will ask first about py-spy, which reads a live process's stacks and local
variables from outside. I ran Haiku with it three times.

It was used in earnest: by the agents' own counts about 760, 3,500 and 1,350 dumps in the three
runs. The service sleeps 0.2 s between polls and prices a request in about 9 microseconds (timed
separately, in a warm loop), so a sampler rarely lands inside the pricing function. One dump in roughly 5,600 did,
and there py-spy showed the rate as `<Rate at 0x...>`, without its fields. (The same run also tried
`py-spy record` for 20 seconds: one of its 64 samples was in the pricing code. A recording holds
stacks, not values.) I checked what the
agents left on disk: the 1,350 dumps of one run are all there and none is inside the pricing code;
the one that landed is there too, and reads as quoted; the other counts are the agents' own.

These runs did better than Haiku with the code alone: one led with the text comparison, one chose
nothing, one led with the discount. They had more to work with, but not from py-spy: the service
kept printing while they sampled, and two of them used a later change in NORDVIK's price, when it
crossed a volume tier, to work out its discount and the rate. None read a wrong value from the
process. The longest took 23 minutes.

Two caveats on these three runs. py-spy's default dump pauses the process briefly, against the
rule, and the example in my own prompt was that form: one run used it for all its dumps, one for
its first dump only and `--nonblocking` after that, one never. And the prompt said py-spy was on
the PATH, which was true in one run only: in the other two the agent had to find the executable
first. Those two are the expensive ones ($0.28 and $0.32, against $0.04). I cannot say how much of
that is the search and how much the sampling they chose to do afterwards (the longest spent over
15 of its 23 minutes in sampling loops), so read this setup's cost and time as loose.

None of this is a flaw of py-spy. It is a sampler, built to show where a program spends its time,
and it does that on a stuck or busy process very well (PyVoyant itself uses it to read stacks).
Seeing the state at one particular line of a program that is mostly asleep is a different job.

## The results

Three runs per setup. A diagnosis is *correct* when it leads with this cause: the lane is priced
from an outdated revision because revisions are compared as text. *Partial*: the answer leads with
no cause and the text comparison is among its candidates, or it names the outdated rate without the
mechanism. *Wrong*: it leads with another cause, even if the text comparison is listed. The last column counts the diagnoses that
cite the stale rate's effective date or the id of the update it came from, two values that exist
only in the running process. Costs are the per-session totals Claude Code reports, its estimate at
API prices, not a bill; times are the sessions' durations as the CLI reports them.

| Setup | Correct | Partial | Wrong | Read the stale rate in the process | Cost per run | Time |
|---|---|---|---|---|---|---|
| Haiku 5.5, source and output only | 0 | 1 | 2 | 0 of 3 | $0.03–0.04 | 118–180 s |
| Haiku 5.5 + py-spy | 1 | 1 | 1 | 0 of 3 | $0.04–0.32 | 311–1365 s |
| Haiku 5.5 + PyVoyant | 3 | 0 | 0 | 3 of 3 | $0.03–0.14 | 80–106 s |
| Opus 5.5, source and output only | 1 | 1 | 1 | 0 of 3 | $0.65–1.16 | 144–342 s |
| Opus 5.5 + PyVoyant | 3 | 0 | 0 | 3 of 3 | $0.52–0.74 | 62–247 s |

In all nine runs on the live service, it was still running at the end, and no agent wrote into its
folders.

## What weakens these numbers

- **One program, one fault, and I wrote both**, with the decoys, after deciding what I wanted to
  test. Three runs per setup: these are counts, not rates.
- **The grades are a judgement, and the picture moves with the reading.** I graded the runs against
  rules written before the first run. Most answers have the form "most likely X, not confirmed",
  which the rules did not cover, so I added one after reading the runs: each answer is graded on the
  cause it leads with. The table's last column was also narrowed after the runs: the rules counted
  the rate itself, 0.19, as something only memory holds, and four runs without PyVoyant worked it
  out from the output. By any means, the right rate was reached by 6 of 6 PyVoyant runs, 2 of 6
  code-only and 2 of 3 py-spy. I then had a model from another vendor (OpenAI's, through the Codex CLI)
  grade the 15 diagnoses with the original rules and without my grades (it could see which setup
  each came from)
  ([its brief and output](/bench/quoted/second-grader/)). It agreed on 14. On
  the fifteenth, an Opus code-only run I had graded correct, it said partial, and it was right: the
  table has its grade. It also gave its own strict and lenient grades, which are judgements too.
  Strict: five correct, all with PyVoyant, and four wrong. Most lenient
  (naming the text comparison anywhere among the open candidates is enough for partial): eight
  correct, seven partial, none wrong. Every one of the nine diagnoses without PyVoyant discusses the
  text comparison somewhere.
- **The setups did not see the same output.** The code-only agents had what the service had printed
  when it was stopped, about a hundred quotes. The live setups had a file that kept growing, and
  the long py-spy runs used that.
- **The agents did not all stay in their folder.** I read every session's commands afterwards. None
  read the test's own files (the data I planted, the rules, the other diagnoses), and no PyVoyant
  agent used py-spy. One PyVoyant agent ran a Python one-liner from the test's own environment, and
  the two py-spy agents searched the disk for the executable.
- **Two earlier batches were thrown away for faults in my harness**, 20 runs in all. In the first,
  the PyVoyant server had not been given a private temporary folder and refused to place probes. In
  the second, the agents' shell accepted only single simple commands: Haiku took the first refusal
  to mean it had no shell, and py-spy could not be run in a loop. I removed the restriction for every setup and ran everything again.
- **Not measured**: Opus with py-spy, any other model, any other program.
- **What a probe costs the service is not established.** I priced one request in a tight loop, over
  100,000 calls a second, and armed a probe on the line, twice. The time per call moved between 5
  and 10 microseconds from one second to the next with or without the probe, more than any
  difference between the phases. In the test itself the line ran a few times a second.
- **PyVoyant was built from its main branch** (commit 9b48966), released afterwards, with no code
  change, as 0.3.0. Before this test a probe showed a `Decimal` or a date as a bare type name, which
  would have hidden exactly the values above. I fixed that first, because real services are full of
  those types, and the test ran on the fix: 0.2.0 does not show them.

## So, can it check?

Reading and running the code, an agent can show what could have happened, and a strong one can
sometimes pick the right item from the list. In this test Opus did once in three runs, for about ninety cents a
run, and got half way there in another.

With a way to look, the cheap model had already read the code; it then read the rate that was in
force, the date it took effect and the id of the update it came from, saw the same fields on other
lanes, and went back to the four lines that explain the difference. Three to fourteen cents.
What it checked is the state. The event, a refused update, it inferred like everyone else, with far
fewer ways left to be wrong.

The same rule as last time, then, with one more clause: let the agent read the code and form its
hypotheses; when the evidence is in the process, give it a way to look; and when the process cannot
be stopped, a way to look that does not stop it.

## Try it

```sh
pip install "pyvoyant>=0.3.0"
claude mcp add --transport stdio --scope user pyvoyant -- pyvoyant
```

Line probes need CPython 3.14 in the target. Stacks work on older versions too. Linux, and Windows
for processes of the same user. Then find your service's pid and ask your agent why that one
customer gets the wrong answer, with the evidence.

*The program, the prompts, the grading rules, every diagnosis, every command the agents ran and the
discarded batches are [here](/bench/quoted/); the seven PyVoyant calls of the run above, with their
full results, [here](/bench/quoted/transcript/).*
