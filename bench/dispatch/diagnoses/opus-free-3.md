---
layout: default
title: "Opus 5.5, ClrVoyant and code, any order, run 3: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 46640) stops after "dispatched 50/60"

## Summary

The process is not crashed and not spinning: 59 of 60 shipments are dispatched, and the last
one, `SH-1051`, waits forever in the sequencing gate for its predecessor. The request names
its predecessor as `"sh-1038"` (lower case), while the shipment was booked as `"SH-1038"`.
`SequencingGate` keys its dictionary with the default case-sensitive (ordinal) comparer, so the
waiter registered a second entry, `"sh-1038"`, that nothing will ever complete.
`Task.WhenAll(workers)` in `Dispatcher.RunAsync` therefore never finishes, and nothing more is
printed (60 is not reached, and the final summary line is never written).

## Evidence

All runtime observations come from session `s1` (debug_attach to pid 46640), stop `stopId 1`
(a `pause`). The process was detached with `debug_stop(terminate=false)` and left running.

### 1. The process is idle (waiting), not busy
- `debug_status` twice before pausing: `cpuTimeMs` = 390 at 20:36:38.618 and 390 at
  20:36:39.408. Flat CPU over ~0.8 s means it is waiting, not looping.

### 2. Only one shipment is still in flight, and it waits in the sequencing gate
`get_async_graph(status=WaitingForActivation)` returned 9 nodes:
- `Program.Main` (0x27a485681f8) awaits `Dispatcher.RunAsync` (0x27a485681a8), which awaits a
  `WhenAllPromise` (0x27a4858d1c0) — `Program.cs:27`, `Dispatcher.cs:28`.
- Only **one** `Dispatcher.WorkAsync` state machine is still alive (0x27a48567458); the other
  three workers have completed (the channel was drained).
- That worker awaits `ShipmentPipeline.ShipAsync` (0x27a485847e0), which awaits a plain `Task`
  0x27a485847a0 (`awaitingEmptyReason: notAStateMachine`), i.e. a `TaskCompletionSource` task.
- The remaining node is `ReplenishmentFeed.RunAsync` waiting on its 150 ms `Task.Delay` — normal,
  it loops until `stop.Cancel()` (`ReplenishmentFeed.cs:15-18`).

`get_variables` on the `ShipAsync` state machine (ref 7):
- `request.Id = "SH-1051"`, `Carrier = "fastfreight"`, `After = "sh-1038"` (string at 0x27a48549530)
- hoisted `predecessor = "sh-1038"` (same address 0x27a48549530), `retries = 0`

A hoisted `predecessor` with `retries` still 0 places the await at
`ShipmentPipeline.cs:24` (`await sequencing.WhenBookedAsync(predecessor, ...)`), before stock,
carrier slot and booking. With the default `CancellationToken` (`Program.cs:27` passes none),
`Task.WaitAsync` returns the TCS task itself, which is why the awaited task is the raw TCS task.

`get_variables` on the `Dispatcher` (ref 14): `_dispatched = 59`, `_lines = 115`,
`_retries = 9`. The stalled worker's own last local `dispatched = 47` (it last printed nothing,
since only multiples of 10 print — `Dispatcher.cs:40`). 59 < 60 means the "60/60" line can never
print and `Task.WhenAll` at `Dispatcher.cs:28` never completes.

### 3. The gate holds two different keys for the same shipment
`SequencingGate._booked` (ref 22): `_count = 60`, `_comparer =
NonRandomizedStringEqualityComparer+OrdinalComparer` (case-sensitive).

- `_entries[36]`: key `"SH-1038"` (0x27a48529b98) → TCS 0x27a48581f60, task 0x27a48581f78,
  `m_stateFlags = 117441600` = `0x07000040` → **RanToCompletion** bit (`0x01000000`) set.
  `MarkBooked("SH-1038")` ran (`SequencingGate.cs:24`).
- `_entries[47]`: key `"sh-1038"` — **the same string object** (0x27a48549530) as
  `request.After` → TCS 0x27a48584788, task 0x27a485847a0, `m_stateFlags = 33555520` =
  `0x02000440` → not completed; `m_continuationObject` = SH-1051's `ShipAsync` box 0x27a485847e0.

Key count check: 59 dispatched shipments each called `MarkBooked(request.Id)` → 59 upper-case
keys; plus `"sh-1038"` = 60 = `_count`. (SH-1051 has no entry of its own yet since it never
reaches `MarkBooked`.)

### 4. Why the key mismatch is not caught
- `SequencingGate.cs:10`: `new Dictionary<string, TaskCompletionSource>()` — default ordinal,
  case-sensitive comparer.
- `SequencingGate.cs:28-36`: `Entry()` silently creates a new pending entry for an unknown id. The
  class comment (lines 3-6) says "either side may come first", so an id that never gets booked —
  because of a typo, different casing, or a shipment absent from this batch — produces a waiter
  that waits forever, with no timeout and no validation.
- Contrast: `CarrierSlots.cs:8` uses `StringComparer.OrdinalIgnoreCase` for carrier names, so the
  codebase already treats external identifiers as case-insensitive in one place but not here.
- `SpoolReader.cs:19` deserializes `After` verbatim (no normalization); `ShipmentRequest.cs:7-9`
  documents `After` as naming another shipment, with no casing rule.

### Ruled out
- **Stock starvation**: SH-1051 has not reached `ReserveAsync` (see §2), and its single line is
  `SHELF-20 × 4` (refs 17/110/111), a SKU the feed replenishes (`ReplenishmentFeed.cs:7`) and
  well under the ceiling of 40 (`ReplenishmentFeed.cs:9`). No other `ReserveAsync` is pending.
- **Carrier slot leak**: no `CarrierSlots.AcquireAsync` / `SemaphoreSlim` wait appears in the
  async graph.
- **Booking retry loop**: no `BookAsync` or `Task.Delay` from `ShipmentPipeline` is pending.
- **Channel / producer stall**: the producer loop has finished (only the `WhenAll` await remains
  in `RunAsync`) and three of four workers have exited.

## What I could not see
- **The spool files**: `SpoolReader.Drain` deletes each file after reading it
  (`SpoolReader.cs:22`), and no `spool` directory remains in this folder. I could not see the
  raw JSON, so I cannot say whether the lower-case `"sh-1038"` came from the order system as
  written or from some other transformation; the in-memory value is all I have.
- I did not read all 60 dictionary entries — only indices 34–39 and 44–59. The key-count
  argument (§3) relies on every other key being a distinct booked id; I did not verify that no
  other lower-case key exists, though the async graph shows no other waiter.
- I did not read the 59 earlier requests, so I cannot say whether other requests also used
  lower-case `After` values that happened to work (they would not: any mismatch would block the
  same way, and there is only one blocked shipment).
- Console output of an attached process is not captured; the printed lines are from the task
  statement.

## Final answer
Shipment `SH-1051` declares its predecessor as `"sh-1038"` (lower case), but the predecessor was
booked under `"SH-1038"`, and `SequencingGate` stores its waiters in a case-sensitive
`Dictionary<string, TaskCompletionSource>` (`SequencingGate.cs:10`), so `WhenBookedAsync` created
a separate entry that no `MarkBooked` will ever complete. The last worker therefore awaits forever
at `ShipmentPipeline.cs:24`, only 59/60 shipments are dispatched, and `Task.WhenAll(workers)` in
`Dispatcher.cs:28` never returns.

{% endraw %}
