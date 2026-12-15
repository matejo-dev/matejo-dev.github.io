---
layout: default
title: "Opus 5.5, ClrVoyant, debugger first, run 3: diagnosis"
---
{% raw %}
# Diagnosis: `Dispatch` (pid 4384) stops after "dispatched 50/60"

## Phase 1 — debugger only

All observations come from one attach session (`debug_attach(4384)`, session `s1`) and a single pause, **stopId 1**. No source or data file was opened before this section was written.

### 1. The process is waiting, not spinning
- `debug_status` twice, about 1 s apart: `cpuTimeMs` = 312 both times (16:25:56.47 and 16:25:57.46). CPU use is flat, so the process is blocked on something, not looping.
- After `pause`, `get_threads` + `get_callstack` show no managed user frame on any thread. The stop thread 6424 is a thread-pool worker idling in `LowLevelLifoSemaphore.WaitForSignal`. The program is therefore suspended in `await`s, not blocked synchronously.

### 2. The async chain that blocks `Main`
`get_async_graph(status=WaitingForActivation)` at stopId 1:

```
Program.<Main>$                     0x2ad119683e0  awaits Dispatcher.RunAsync
 └ Dispatcher.RunAsync              0x2ad11968390  awaits WhenAllPromise 0x2ad1198c3e8
    └ Task.WhenAll                  0x2ad1198c3e8  awaits ...
       └ Dispatcher.WorkAsync       0x2ad11967a70  (the only worker still alive) awaits
          └ ShipmentPipeline.ShipAsync 0x2ad11984660  awaits
             └ plain Task           0x2ad11984620  (not a state machine, no other continuation)
```
- `DispatchOptions.Workers` = 4 (`get_variables` on `Dispatcher.<options>P`), but only **one** `WorkAsync` state machine is still pending. The other three workers have finished, and `WhenAll` waits for the last one.
- `Stock.ReplenishmentFeed.RunAsync` (0x2ad11963280) also waits, on a `DelayPromiseWithCancellation`. That is a periodic background loop with no link into the `WhenAll`. I consider it unrelated to the hang (an inference, see "not seen" below).

### 3. What the last worker is processing
`get_variables` on the `WorkAsync` box (0x2ad11967a70): `total = 60`, `dispatched = 47` (a local counter), and `request` = object 0x2ad11949718.
`Dispatcher` fields: `_dispatched = 59`, `_lines = 115`, `_retries = 9`. So 59 of 60 shipments are done and exactly one is stuck. "dispatched 60/60" can never print, and nothing prints after 50 because the next progress line would be at 60.

The stuck request (0x2ad11949718):
- `Id` = `"SH-1051"`, `Customer` = `"customer-32"`, `Carrier` = `"fastfreight"`
- `After` = **`"sh-1038"`** (lower case, string object 0x2ad119496f0)

`ShipAsync` locals: `predecessor` = `"sh-1038"` (the **same** string object 0x2ad119496f0), `retries = 0`.

### 4. The sequencing gate: the predecessor is looked up with the wrong case
`ShipmentPipeline.<sequencing>P` → `SequencingGate`: `_lock`, `_booked : Dictionary<string, TaskCompletionSource>`.
- `_booked._comparer` = `NonRandomizedStringEqualityComparer+OrdinalComparer`, so key matching is **case-sensitive**.
- `_booked._count` = 60.
- Entry [36]: key `"SH-1038"` (0x2ad11929d58) → TCS 0x2ad1197c4d0 → Task 0x2ad1197c4e8, `get_task` status **RanToCompletion**. The predecessor really was booked and signalled.
- Entry [47]: key **`"sh-1038"`**, the **same string object 0x2ad119496f0** as `request.After` → TCS 0x2ad11984608 → `_task` = **0x2ad11984620**. That is exactly the Task `ShipAsync` awaits. Its `m_continuationObject` is the `ShipAsync` box and its status is `WaitingForActivation`.
- For comparison, `"SH-1050"` → Task 0x2ad119891a8 is `RanToCompletion`.

**Cause (as seen from the debugger):** shipment SH-1051 declares its predecessor as `"sh-1038"`. The sequencing gate looks predecessors up in an ordinal (case-sensitive) dictionary keyed by shipment Id. It does not find `"SH-1038"` under that spelling, so it creates a fresh, never-to-be-completed `TaskCompletionSource` under `"sh-1038"` and awaits it. No shipment has Id `"sh-1038"`, so nothing will ever complete that TCS. `ShipAsync` → `WorkAsync` → `WhenAll` → `RunAsync` → `Main` wait forever. There is no timeout and no cancellation that would fire (the CPU is idle, and no delay or timer sits in this chain).

The count fits: 59 completed shipments + 1 phantom `"sh-1038"` entry = `_count` 60. SH-1051 itself is not yet booked, which is consistent with booking happening only after the predecessor wait. I did not find a `"SH-1051"` key in the entries I sampled, but I did not inspect all 60.

### What I could not see / did not verify
- **Source logic not seen:** "create a TCS for an unknown predecessor and wait on it" is inferred from the heap (the phantom entry shares its key string with `request.After`, and its Task is the awaited one). I did not see whether the gate *should* normalise case, or whether it is the data (`After` written in lower case) that is wrong.
- Whether the lower-case `After` comes from the spool data file or is produced by parsing code: not visible from the heap.
- I inspected only about 20 of the 60 dictionary entries. "59 real + 1 phantom" is inferred from `_count` = 60 and `_dispatched` = 59.
- `ReplenishmentFeed` and the `Task<bool>` 0x2ad1198b088 / plain Task 0x2ad11999260 (both with no continuation) were not investigated. I judged them unrelated because nothing in the `Main` chain awaits them.
- The meaning of `_retries = 9` (retries happened elsewhere and are not related to this stall, judging by `retries = 0` on the stuck request) was not examined.
- I did not use `evaluate` (it runs code in the target). Everything above comes from `get_variables`, `get_task`, `list_tasks` and `get_async_graph`, which read memory.
- The process was left running (detached with `debug_stop(terminate=false)`).

## Phase 2 — checked against source and data

### Confirmed
- `SequencingGate` (`Dispatch/Dispatching/SequencingGate.cs:10`) is `new Dictionary<string, TaskCompletionSource>()` with the default comparer, which is ordinal and case-sensitive. `Entry()` (lines 28-36) creates and stores a new TCS for any unknown id. `WhenBookedAsync` and `MarkBooked` both go through it, so "either side may come first" is the intended design. This matches the phantom `"sh-1038"` entry exactly.
- `ShipmentPipeline.ShipAsync` (`ShipmentPipeline.cs:22-35`) awaits `WhenBookedAsync(request.After)` first, and calls `MarkBooked(request.Id)` only at the end. That explains why SH-1051 has no key yet, and why 59 + 1 phantom = 60 entries.
- `WhenBookedAsync` uses `WaitAsync(cancellationToken)`, but `Program.cs:27` calls `Dispatcher.RunAsync(requests)` with no token (`default`). Nothing can ever cancel or time out the wait. This confirms "no timeout, no cancellation".
- `Dispatcher.RunAsync` awaits `Task.WhenAll(workers)` (`Dispatcher.cs:28`). One stuck worker therefore blocks `Main`, and the final summary line never prints.
- `ReplenishmentFeed` is started with a separate `stop` token and is awaited only after the dispatcher returns (`Program.cs:25-29`). It is unrelated to the hang, as inferred.

### Corrected
- The `dispatched = 47` local in the stuck `WorkAsync` is **not** a per-worker count. It is the hoisted `var dispatched = Interlocked.Increment(...)` (`Dispatcher.cs:39`) left over from this worker's *previous* iteration. The authoritative figure is the field `_dispatched = 59`. Phase 1 did not misuse it, but it labelled it loosely.

### Added
- No code changes the case of `After`: no `ToLower`/`ToUpper` anywhere in the program (grep). `SpoolReader` deserializes it verbatim (`PropertyNameCaseInsensitive` affects property *names*, not values). So the lower-case `"sh-1038"` came from the spool file written by the upstream order system.
- **The data cannot be checked.** `SpoolReader.Drain` deletes each file after reading it (`SpoolReader.cs:22`), and there is no `data/` folder or remaining `spool/` folder. The only surviving copy of the offending request is in the running process's heap, which Phase 1 read.
- The codebase already treats another identifier case-insensitively: `CarrierSlots` uses `StringComparer.OrdinalIgnoreCase` (`CarrierSlots.cs:8`). This suggests mixed-case identifiers from the order systems are a known reality, and `SequencingGate` was not written with that in mind.
- The structural weakness goes beyond casing. Any `After` that names a shipment not in this batch (typo, a shipment from another spool drain, a deleted request) hangs the whole run silently in the same way. The gate cannot distinguish "not booked yet" from "will never be booked". A fix limited to the comparer would remove this instance but not that failure mode. Validating `After` against the batch's ids before dispatch, or failing a wait whose predecessor is unknown once the queue is drained, would cover both. Recorded as an observation only; no program file was changed.

## Final answer
Shipment SH-1051's spool request names its predecessor as `"sh-1038"`, while the predecessor was booked under the id `"SH-1038"`. `SequencingGate` keys its `Dictionary<string, TaskCompletionSource>` with the default case-sensitive comparer, so the lookup misses and creates a new TCS under `"sh-1038"` that nothing will ever complete. With no cancellation token passed, the last worker awaits it forever, `Task.WhenAll` never finishes, and the program stalls after 59 of 60 shipments (no progress line after "50/60").

{% endraw %}
