---
layout: default
title: "Opus 5.5, ClrVoyant and code, any order, run 2: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 17488) stops after "dispatched 50/60"

## Summary

59 of 60 shipments were dispatched. The last one, **SH-1051**, waits forever in the
sequencing gate for its predecessor, which its request names as **`"sh-1038"`** (lower case).
The predecessor was booked under the ID **`"SH-1038"`**. `SequencingGate` keys its dictionary
with the default, case-sensitive string comparer, so the booking of `"SH-1038"` completed a
different entry from the one SH-1051 waits on. Nothing will ever complete `"sh-1038"`, so one
worker never finishes, `Task.WhenAll(workers)` never returns, and the program hangs without
using CPU.

## Evidence

All runtime observations come from one stop (`stopId` 1): I attached to pid 17488 with
`debug_attach` and paused it with `pause`. Nothing was changed in the process. I detached with
`debug_stop(terminate=false)`, so the process is still running.

### 1. The process is waiting, not computing
- `debug_status` was called twice about 1 s apart. Both reads gave `cpuTimeMs = 281`, so
  the process is blocked on something and is not looping.

### 2. Only one shipment is still in flight, and it waits on a plain Task
`get_async_graph(status=WaitingForActivation)` returned 9 nodes:
- `Program.<Main>$` awaits `Dispatcher.RunAsync`, which awaits a `WhenAllPromise`
  (`Dispatcher.cs:28`, `await Task.WhenAll(workers)`).
- Only **one** `Dispatcher.WorkAsync` is still pending. It awaits
  `ShipmentPipeline.ShipAsync` (0x19315d8de80), which awaits a plain `System.Threading.Tasks.Task`
  (0x19315d8de40, "notAStateMachine"). The other three workers have finished: the channel was
  completed and drained.
- `ReplenishmentFeed.RunAsync` is still alive, waiting on its 150 ms `Task.Delay`
  (`ReplenishmentFeed.cs:18`). Stock replenishment is therefore still running, which makes stock
  starvation unlikely as the cause.
- The `Dispatcher` instance holds `_dispatched = 59`, `_lines = 115` and `_retries = 9`. Progress
  is printed only at multiples of 10 (`Dispatcher.cs:40`), so 59 completed shipments match the
  last printed line, "dispatched 50/60".

### 3. The stuck shipment and its predecessor
`get_variables` on the `ShipAsync` state machine:
- `request.Id = "SH-1051"`, `Carrier = "fastfreight"`, 1 line.
- `request.After = "sh-1038"` (string at 0x19315d49318). The hoisted local `predecessor` is the
  same string object.
- This means the method is suspended at `ShipmentPipeline.cs:24`
  (`await sequencing.WhenBookedAsync(predecessor, ...)`).

### 4. The gate holds two entries for the same shipment, differing only in case
I read `SequencingGate._booked` through `ShipmentPipeline.<sequencing>P`:
- `_count = 60` and `_comparer = NonRandomizedStringEqualityComparer+OrdinalComparer`, which is
  case-sensitive ordinal comparison. The dictionary is created without a comparer at
  `SequencingGate.cs:10`.
- Entry `[37]`: key `"SH-1038"`, TCS 0x19315d8a8e8, whose `_task` 0x19315d8a900 is
  **RanToCompletion** (`get_task`). SH-1038 was booked, and `MarkBooked` (`SequencingGate.cs:24`)
  completed this entry.
- Entry `[48]`: key `"sh-1038"`. The key is the same string object as `request.After`
  (0x19315d49318). Its TCS 0x19315d8de28 has `_task` **0x19315d8de40**, which is exactly the
  Task that `ShipAsync` awaits. `WhenBookedAsync` created this entry through `Entry()`
  (`SequencingGate.cs:16`, `:28-36`), and no `MarkBooked("sh-1038")` will ever arrive.
- The count adds up: 59 booked IDs plus 1 orphan waiter entry gives 60.

### 5. Why nothing times out
`Dispatcher.RunAsync` is called without a token (`Program.cs:27`), so the
`cancellationToken` passed to `WaitAsync` (`SequencingGate.cs:16`) can never fire, and the wait
has no upper bound. `Program.cs:28-29` (`stop.Cancel()` and the end of the feed) is never reached,
so the replenishment loop also keeps running forever.

### Contrast within the codebase
`CarrierSlots` builds its dictionary with `StringComparer.OrdinalIgnoreCase`
(`CarrierSlots.cs:8`), so carrier names are treated as case-insensitive. Shipment IDs in
`SequencingGate` are not. The input mixed the two casings, and only the gate is sensitive to that.

## What I could not see
- **The spool input.** `SpoolReader.Drain` deletes every file after reading it
  (`SpoolReader.cs:22`), so I could not inspect the JSON for SH-1051. That the order system wrote
  `"after": "sh-1038"` in lower case is inferred from the deserialized value in memory. Nothing in
  the code lower-cases IDs.
- **The state machine's `<>1__state` field.** The heap view did not show it. The await point
  (line 24 and not stock or carrier) is inferred from two facts: the awaited Task is the `_task`
  of the gate's `"sh-1038"` TCS, and `retries` is still 0.
- I did not walk all 60 dictionary entries. I read about 20, including both 1038 entries.
- I did not check whether other requests also have `After` values with mismatched case. Any such
  request booked earlier would have hung too, and only one worker is stuck, so this is the only
  live instance.

## Final answer
Shipment SH-1051 names its predecessor as `"sh-1038"`, but that shipment was booked as
`"SH-1038"`, and `SequencingGate` stores IDs in a `Dictionary<string, TaskCompletionSource>`
with the default case-sensitive comparer (`SequencingGate.cs:10`). `MarkBooked("SH-1038")`
therefore completed a different entry from the one SH-1051 awaits, so that worker waits forever
on a TaskCompletionSource nothing will complete, with no cancellation token to end the wait.
`Task.WhenAll(workers)` (`Dispatcher.cs:28`) never returns, and the program hangs after 59 of 60
shipments.

{% endraw %}
