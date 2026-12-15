---
layout: post
title: "If AI can read your code, why give it a debugger?"
description: "Reading the code is often enough to find a bug, and cheaper. This is the case where it is not: the evidence existed only in the running process, and an agent found it through ClrVoyant."
---
I built [ClrVoyant](https://github.com/matejo-dev/ClrVoyant), an MCP server that gives a coding
agent a headless .NET debugger. Then I measured whether agents need it.

On the first three programs, they did not. I gave each hung program to agents, some runs with
ClrVoyant and some with only the source, the build and a shell, and every run that finished found
the cause. Claude Haiku 5.5 did it by reading the code, for between two and eleven cents. With the
debugger the same model got the same answer and cost more, up to eight times as much.

So I built a fourth program, designed so that reading the code could not settle it.

Across 21 completed runs, every agent with access to runtime evidence diagnosed the incident
exactly: 15 out of 15. None of the six without that evidence did. The cheapest exact diagnosis came from Haiku
with the source and ClrVoyant, at $0.20 a run. Opus 5.5 reading the code alone, at more than three
times that, never got there.

ClrVoyant was not the only tool that worked.

The trigger was two lowercase letters. The evidence was no longer on disk.

## The setup

- **I wrote the buggy app**, so I knew the answer. The agent did not. I designed it after the three
  results above, to defeat code reading: a case I built, not one I came across. It is a small shipping
  dispatcher: it reads 60 shipment requests from a spool folder, **deletes each file once read**
  (the spool is a hand-off, not an archive), and books them with four workers. A request can name
  another shipment it must follow.
- **The app was already hung** when the agent arrived. It had been started normally, outside any
  debugger, and had printed `dispatched 50/60` and then nothing. It prints progress every ten
  shipments.
- **The rules**: attach to the running process, never restart or kill it, and **do not open the
  source until the diagnosis is written down**, with the evidence for every claim. Only then read
  the code and report what it confirmed or contradicted.

The investigation below is one of the Opus 5.5 runs, with ClrVoyant 0.5.0 in Claude Code. I show it
because it reached the full diagnosis before opening the source; the other configurations come
after it. I checked the rules against the session's own log, not the agent's account of it: 87 ClrVoyant
calls, an attach and no launch, the last debugger call at 16:11:36 UTC, the diagnosis file written at
16:11:58, the first source file opened at 16:11:59. Every result quoted below is verbatim.

## Stuck, or just slow?

The first calls read the process's CPU time:

```json
{"state":"Running","cpuTimeMs":437,"readAt":"2026-12-15T16:10:35.9813258+00:00"}
{"state":"Running","cpuTimeMs":437,"readAt":"2026-12-15T16:10:36.0760396+00:00"}
```

Two reads a tenth of a second apart prove little on their own, and the agent said so in its
diagnosis. The thread stacks were consistent with a program waiting rather than working: after a
pause, the main thread was blocked in `Task.InternalWait` under `Program.<Main>()`, the thread-pool
worker it sampled was idle, and none of the stacks it read was in the app's code. They did not say
what it was waiting for.

## Who is waiting for what

While an `async` method is suspended at an `await`, it occupies no thread: its state is kept in a
state machine object on the heap. ClrVoyant reads the heap next to the debugger. `get_async_graph`, asked for the waiting
tasks, returned nine, and the chain under `Main` was short:

```
Program.<Main>$
 └ Dispatcher.RunAsync
   └ Task.WhenAll            ← one of the four workers has not finished
     └ Dispatcher.WorkAsync
       └ ShipmentPipeline.ShipAsync
         └ Task 0x2764d986240   (a plain promise, not an async method)
```

One shipment, stuck at an `await` on a task that some code is supposed to complete by hand. The
dispatcher's own counter read `_dispatched = 59`: with progress printed every ten, 59 done still
shows as `50/60`.

## What the stuck method holds

A method parked at an `await` has no stack frame, but the parameters and locals the compiler keeps
across the `await` are still on the heap, in its state machine. ClrVoyant reads them from there: fields only, no getter runs, nothing
executes in the target. `ShipAsync` held:

```
request     = {Dispatch.Model.ShipmentRequest}   0x2764d949570
predecessor = "sh-1038"                          0x2764d949548
retries     = 0
```

and the request itself:

```
Id    = "SH-1051"
After = "sh-1038"                                0x2764d949548
```

Shipment SH-1051 waits for the shipment it follows: `sh-1038`, in lower case.

## The gate's table

Following the pipeline's fields led to the object that does the waiting, a `SequencingGate`, and
its table of shipments:

```
_count    = 60
_comparer = {System.Collections.Generic.NonRandomizedStringEqualityComparer+OrdinalComparer}
```

An ordinal comparer: `"sh-1038"` and `"SH-1038"` are different keys. The agent then read the
table's entries one by one. Two of them matter:

```
key = "SH-1038"   value = {TaskCompletionSource}   0x2764d982028
key = "sh-1038"   value = {TaskCompletionSource}   0x2764d986228
```

The task behind `"SH-1038"` has completed: its state flags read `117441600`, which is
RanToCompletion. The task behind `"sh-1038"` is `0x2764d986240`, the very task `ShipAsync` is
waiting on, and nothing has completed it. And the key `"sh-1038"` is at `0x2764d949548`: the same
string object as the request's `After`, which is consistent with the waiting shipment having
created the entry itself. The source, later, confirmed it.

Reading the table took 60 of the session's 87 debugger calls. The whole session cost $1.31.

## The diagnosis, written before the code was opened

From the agent's diagnosis file, Phase 1:

> One shipment, `SH-1051`, declares that it must ship after its predecessor `"sh-1038"`, written in
> **lowercase**. The sequencing gate stores its entries in a `Dictionary<string,
> TaskCompletionSource>` with an **ordinal (case-sensitive)** comparer. Shipment `SH-1038` finished
> and completed its entry under the key `"SH-1038"`. `SH-1051` looked up `"sh-1038"`, found no
> entry, created a new `TaskCompletionSource`, and awaits it. Nobody will ever complete that one.

It also said what it could not decide from the debugger: whether the bug is in the data (a
lowercase reference) or in the code (a case-sensitive table that does not normalise its keys).

## Then the code

The source confirmed every point. The gate creates an entry on lookup, with the default
(case-sensitive) comparer:

```csharp
private readonly Dictionary<string, TaskCompletionSource> _booked = new();

private TaskCompletionSource Entry(string shipmentId)
{
    if (!_booked.TryGetValue(shipmentId, out var entry))
    {
        entry = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        _booked[shipmentId] = entry;
    }
    return entry;
}
```

and the pipeline waits on the request's `After` as it came in, with no timeout and, as the agent
checked, no cancellation token that could ever fire:

```csharp
if (request.After is { } predecessor)
{
    await sequencing.WhenBookedAsync(predecessor, cancellationToken);
}
```

It added one thing the debugger could not show: no code transforms `After`, so the lowercase value
came from the request file. And it named the general weakness behind the instance: the program
never checks that `After` names a shipment in the batch, so any misspelled or missing reference
hangs it the same way.

## What the agent could not see

- **The request file.** It was deleted when it was read. The claim that it said `sh-1038` rests on
  the value in memory plus the absence of any code that changes it, not on the file. The agent
  said so.
- **Why the ordinal comparer.** Whether case should matter in shipment ids is a decision about the
  data, not something a process can show.

## What reading the code gets you here

Same program, same output, but no debugger: the source, the build and a shell, and no rule about
what to read first. The requests were gone, so the only way to the data was the process, and these agents did not have it.

The best code-only run (Opus 5.5) read everything, listed three waits that can last forever,
and among the causes of one of them wrote that the predecessor's "id differs in case". Then it
wrote its own request files and showed the program hangs on a reference to a missing shipment, on a
quantity above the stock cap and on a product code in the wrong case. Its conclusion was honest:

> Which of them the 60-request run contained cannot be determined here, because `SpoolReader`
> deletes every spool file it reads and the spool is now empty.

That is a good engineer's answer, and it is as far as the code goes. It is a list of suspects. The
debugger run named the shipment, the key and the entry.

## And without ClrVoyant?

A .NET developer will object first that the runtime has had tools for this for years: `dotnet-dump`
takes a memory dump of a live process, and its SOS commands read async state machines and their
fields. So I ran Haiku three more times with `dotnet-dump` instead of ClrVoyant, under the same
rule: the dump first, the code only after the diagnosis.

It found the cause all three times, and all three times before opening the code, which Haiku with
ClrVoyant managed only once. All three read the gate's comparer and keys out of the dump, and two
listed every `ShipAsync` state machine on the heap to show that exactly one had not finished.

It cost more, $0.36 a run on average against $0.25 for Haiku with ClrVoyant under the same rule,
and it was slower: the slowest ClrVoyant run took 168 s, the fastest dump run 213 s. Each dump run
also wrote a 118 MB copy of the process's memory to disk.

So on this bug ClrVoyant is not what made the evidence reachable. The evidence was in the process,
and a tool that reads the process reaches it. The tool decided other things: how long the
investigation took, what it cost and, here in the dump's favour, whether Haiku could finish without
the source.

## What happens when the agent decides how to debug?

The debugger-first rule was useful for the experiment, but it is not how I would normally use a
coding agent when the source is available. So I removed it: both models got the source and ClrVoyant, with no order prescribed. Both
diagnosed the incident in all three runs.

Opus read the code first every time, then went to the process for the facts the code could not
give. Haiku went back and forth between the two. Given that freedom, both spent less and finished
sooner: Opus $1.04 a run against $1.16 (78–104 s against 105–131 s), Haiku $0.20 against $0.25
(109–150 s against 126–168 s).

That made Haiku with the source and ClrVoyant the cheapest configuration that found the cause. I
did not run `dotnet-dump` without the rule, so it is the cheapest I tested, not necessarily the
cheapest possible.

## The results

Each configuration ran three times. An exact diagnosis names SH-1051, the lowercase reference and
the case-sensitive table. A run that says honestly that it cannot tell which suspect fired is not
wrong, but it has not diagnosed the incident. I wrote that rule after reading the first two runs and
applied it unchanged to the other 19. Costs are the per-session totals Claude Code reports, its
estimate at API prices from the tokens used, not a bill; times are each session's wall-clock time.

| Setup | Exact diagnosis | Before reading the code | Mean cost | Time |
|---|---|---|---|---|
| Haiku 5.5, code only | 0 of 3 | | $0.02 | 87–97 s |
| Haiku 5.5 + ClrVoyant and code, any order | 3 of 3 | | $0.20 | 109–150 s |
| Haiku 5.5 + ClrVoyant, debugger first | 3 of 3 | 1 of 3 | $0.25 | 126–168 s |
| Haiku 5.5 + `dotnet-dump`, dump first | 3 of 3 | 3 of 3 | $0.36 | 213–348 s |
| Opus 5.5, code only | 0 of 3 | | $0.67 | 132–312 s |
| Opus 5.5 + ClrVoyant and code, any order | 3 of 3 | | $1.04 | 78–104 s |
| Opus 5.5 + ClrVoyant, debugger first | 3 of 3 | 3 of 3 | $1.16 | 105–131 s |

Every agent that could look at the process got the exact diagnosis, 15 out of 15: both models with
ClrVoyant, and Haiku with `dotnet-dump`. None of the six that could only read the code did. The three Opus code-only runs
ended with the same honest list of suspects. Two of the three Haiku code-only runs named a different
cause with confidence (four requests waiting for shipments queued behind them, starving all four
workers), worked out from the code and never tried. This is one incident I constructed, run 21
times, not 21 independent bugs.

I made 24 attempts. Three dump attempts, for two of the runs, stopped at their first shell command,
refused by my harness's permission rules rather than by the tool. They are not in the table or in
its costs and times; together they cost under two cents. After the last of them I added one
sentence to the prompt, on the form of shell command the harness accepts, for the final dump run. The prompts, the rule,
every diagnosis and the failed attempts are [here](/bench/dispatch/).

## So, why give an AI a debugger?

I started this wondering whether better models make tools like the one I built unnecessary. For
some bugs, they do. When the evidence was in the source or in a file, a cheap model found it for a
few cents, and a debugger made the investigation more expensive without changing the answer.

But finding a bug and diagnosing an incident are different problems. A model reading the source can
tell you that this program can hang on a case-sensitive lookup; the best code-only run did. It
cannot tell you that shipment SH-1051 was waiting for `"sh-1038"` when that fact exists only in a
process it cannot look at.

In this experiment, access to that evidence mattered more than the choice of model: Haiku with the
source and ClrVoyant beat Opus with the source alone, at under a third of the price. The choice of
tool mattered less, but it mattered: with ClrVoyant, Haiku spent less and finished sooner than with
`dotnet-dump`; with `dotnet-dump`, it more often finished without the source.

The limits:

- **With ClrVoyant, Haiku needed the source in two of its three debugger-first runs.** The debugger
  gave it the stuck shipment and the lowercase `"sh-1038"`, but its first explanation was wrong (a
  booking that failed); the source gave it the case-sensitive table. Opus got there from the
  debugger alone every time.
- **This is one bug, and I wrote it**, after seeing the first three results. The pattern held in
  every run of every configuration, but this is a small experiment on one program, not a general
  benchmark.

So my rule is: let the agent read the code and form its hypotheses; when the evidence runs out,
give it a way to look. A better model can produce better hypotheses. It cannot observe a fact it was
never given.

## What made this possible

Earlier versions of ClrVoyant could name the methods in a stuck chain, but not what they held: an
agent had to restart the program with a breakpoint and catch the state on the way in. Here that
would not even have worked: a restart reads an empty spool. ClrVoyant 0.5.0 reads a suspended
method's `this`, parameters and hoisted locals straight from the heap, on a launched or an attached
process, and that is what let the agent do it attached, without a restart.

## Try it

```sh
dotnet tool install -g ClrVoyant
claude mcp add --transport stdio --scope user clrvoyant -- clrvoyant
```

It speaks MCP over stdio, so any client that can start a local server can use it. It debugs .NET 8,
9 and 10 programs on Windows x64 and Linux x64 and arm64, and runs on the .NET 10 runtime. Then
start your stuck program, find its pid, and ask your agent to attach and tell you why it is stuck,
with the evidence. If the answer is in the code, it may not need to.

*The full session, all 87 calls with their results verbatim, is [here](/bench/dispatch/transcript/).*
