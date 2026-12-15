---
layout: default
title: "Opus 5.5, ClrVoyant and code, any order, run 1: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 44772) stops after "dispatched 50/60"

## Summary

59 of the 60 shipments were dispatched. The last one, **SH-1051**, is parked forever in
`SequencingGate.WhenBookedAsync` waiting for its predecessor. Its `After` field says
`"sh-1038"` (lower case), but the predecessor was booked as `"SH-1038"` (upper case). The
gate's dictionary compares keys ordinally (case-sensitive), so the two spellings are two
different entries. The booking completed the `"SH-1038"` entry; SH-1051 waits on a fresh
`"sh-1038"` entry that nothing will ever complete. Its worker never finishes, so
`Task.WhenAll(workers)` in `Dispatcher.RunAsync` never returns and the program hangs without
using any CPU. "50/60" is the last line only because progress is printed every 10 shipments.

## Evidence

All runtime observations come from one pause of the attached process (clrvoyant session `s1`, **stopId 1**).

### The process is waiting, not spinning
- `debug_status` twice, about 1 s apart, before pausing: `cpuTimeMs` 359 → 359 (flat), so it is blocked
  on something.
- `program-output.txt`: the last line is `  dispatched 50/60`. `stderr.txt` is empty.

### Only one shipment is still in flight
- `get_async_graph(status=WaitingForActivation)` returned 9 nodes, including just **one**
  `Dispatcher.WorkAsync` (0x29fb39672e8) and **one** `ShipmentPipeline.ShipAsync` (0x29fb39804e8).
  The other three workers have finished. The rest of the chain: `WhenAllPromise` 0x29fb398b5c0 →
  `Dispatcher.RunAsync` 0x29fb3968038 → `Main` 0x29fb3968088. The `ReplenishmentFeed.RunAsync` loop is
  separate, sitting in its normal `Task.Delay` (`ReplenishmentFeed.cs:18`).
- `Dispatcher` fields (`get_variables`): `_dispatched = 59`, `_lines = 115`, `_retries = 9`. In
  the remaining worker's state machine, `total = 60` and its local `dispatched = 47` (the value from
  its previous iteration).
- Because `ProgressEvery = 10` (`Program.cs:10`, `Dispatcher.cs:40`), 59 dispatched prints nothing
  after "50/60". That fits the output.

### The stuck shipment waits at the sequencing gate
- The state machine of `ShipAsync` 0x29fb39804e8 has `request` = { Id `"SH-1051"`, Customer
  `"customer-32"`, Carrier `"fastfreight"`, After `"sh-1038"` }, hoisted local
  `predecessor = "sh-1038"` (string at 0x29fb3949398), and `retries = 0`.
- It awaits Task 0x29fb39804a8, a plain `System.Threading.Tasks.Task` (not a state machine) with status
  `WaitingForActivation` whose continuation is that `ShipAsync` box. That makes it the
  await at `ShipmentPipeline.cs:24` (`await sequencing.WhenBookedAsync(predecessor, ...)`). The token
  is `default`, so `WaitAsync` (`SequencingGate.cs:16`) hands back the TCS task itself.
  It has not reached stock reservation or carrier slots.

### The gate holds both spellings, and only the upper-case one is completed
- `SequencingGate._booked`: `_count = 60`, `_comparer =
  NonRandomizedStringEqualityComparer+OrdinalComparer`. That is the default for `new Dictionary<string, …>()`
  (`SequencingGate.cs:10`, no comparer passed), and it is case-sensitive.
- `_entries[35]`: key `"SH-1038"` → TCS whose `_task` 0x29fb39826e0 is **RanToCompletion**
  (`get_task`). `MarkBooked("SH-1038")` ran (`ShipmentPipeline.cs:35`).
- `_entries[48]`: key `"sh-1038"` (same string object 0x29fb3949398 as SH-1051's `After`) → TCS whose
  `_task` is **0x29fb39804a8**, the exact task SH-1051 is awaiting, still `WaitingForActivation`.
- 60 entries = 59 booked IDs + the orphan `"sh-1038"`. SH-1051 never reached `MarkBooked`,
  so it has no entry of its own.

### Why nothing else will release it
- Nothing calls `MarkBooked("sh-1038")`: no shipment has that exact ID, and
  `MarkBooked` is called only with `request.Id` (`ShipmentPipeline.cs:35`).
- `Dispatcher.RunAsync` passes no cancellation token (`Program.cs:27`), so neither `WaitAsync`
  nor anything else times out.
- Notice that a sibling component already normalises carrier names case-insensitively:
  `CarrierSlots` builds its dictionary with `StringComparer.OrdinalIgnoreCase`
  (`CarrierSlots.cs:8`). `SequencingGate` does not do the same for shipment IDs.

## What I could not see

- **The spool input.** `SpoolReader.Drain` deletes every file after reading it
  (`SpoolReader.cs:22`), so I could not see which order system wrote `"sh-1038"` in lower case, or
  whether other files carry the same inconsistency. All I know is the in-memory value.
- **Every dictionary entry.** I read 9 of the 60 `_booked` entries (indices 35–37 and 46–50) and found
  the two that matter. I did not confirm that each of the other 57 is completed. The
  `_dispatched = 59` counter and the single remaining `ShipAsync` make that very likely, but it is
  inferred, not observed.
- **Whether this is the only possible hang.** The code has other ways to wait forever that this
  run did not hit. One is a shipment whose lines need more than the stock ceiling of 40
  (`ReplenishmentFeed.cs:9`, `StockLedger.cs:22`). Another is an `After` that names an ID not in
  the batch. I saw no evidence of either in this process, but I did not check the line
  quantities of all 60 requests.
- I did not set breakpoints or watch the run over time. Everything comes from a single pause (stopId 1)
  and two `debug_status` reads. The session was detached with `debug_stop(terminate=false)`, so the
  process is still running and still hung.

## Final answer

Shipment SH-1051 declares `After = "sh-1038"`, but its predecessor was booked as `"SH-1038"`, and
`SequencingGate._booked` is a `Dictionary<string, TaskCompletionSource>` with the default
case-sensitive ordinal comparer (`SequencingGate.cs:10`). `WhenBookedAsync` therefore created a new,
never-completed entry for the lower-case key, so SH-1051 waits forever at `ShipmentPipeline.cs:24`.
Its worker never finishes and `Task.WhenAll(workers)` (`Dispatcher.cs:28`) never returns, which
leaves the program stuck at 59/60 dispatched with no CPU use.

{% endraw %}
