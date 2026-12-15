---
layout: default
title: "Haiku 5.5, ClrVoyant and code, any order, run 1: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 33868) stopped at "dispatched 50/60"

## Summary

The process is not deadlocked on threads or stock. One shipment, `SH-1051`, waits forever for a predecessor it names as `sh-1038` (lowercase). The predecessor's real Id is `SH-1038`. `SequencingGate` keys its entries with a case-sensitive string comparer, so the completion for `SH-1038` never reaches the waiter registered under `sh-1038`. Every other shipment (59 of 60) finished. The progress line shows 50 only because it prints every 10th dispatch.

## Evidence

All calls were made against session `s1` (attached to pid 33868, then detached with `debug_stop`, `terminate=false`).

### 1. The process was alive and idle

- `debug_attach(33868)` returned `state: Running`.
- `debug_status` gave `cpuTimeMs: 375` (verified now). `get_output` returned an empty text with `lastOutputAt` not reported after the header, so nothing new was printed after the five progress lines.
- After `pause`, `wait_for_any_stop` returned `stopId: 1` on thread `4696` (".NET TP Gate"). The gate thread is not user code.

### 2. Only one worker is still in flight

- `list_tasks` with status `WaitingForActivation` returned 11 tasks. Among them, the only `ShipmentPipeline.ShipAsync` state machine that is not finished is at address `0x23e3d58a6e8`, with `continuation` = `Dispatcher.WorkAsync`.
- The other three `Dispatcher.WorkAsync` tasks (`0x23e3d567258`, `0x23e3d5674c8`, `0x23e3d5676e0`) are `RanToCompletion`. The fourth (`0x23e3d5678f8`) is the worker that is waiting, via `ShipAsync`.
- `get_threads` lists 10 threads, all pool or timer/gate threads. The stuck continuation has no thread of its own, since it is suspended in an async state machine. The five `.NET TP Worker` threads I checked with `get_callstack` are all parked in `WorkerThreadStart` (`LowLevelLifoSemaphore.Wait`), i.e. idle.

### 3. The stuck shipment and its predecessor reference

- `get_variables` on the `ShipAsync` state machine (`variablesReference 203`): `request` (ref 210), `predecessor = "sh-1038"` (lowercase).
- `get_variables` on `request` (ref 210): `Id = "SH-1051"`, `Carrier = "fastfreight"`, `After = "sh-1038"`.
- `get_variables` on the state machine (ref 219): `<>1__state = 0`, and `<>u__1` is a `TaskAwaiter`. State 0 with the first awaiter is the `await sequencing.WhenBookedAsync(predecessor, ...)` at `ShipmentPipeline.cs:107`. It is suspended there and has not reached `stock.ReserveAsync` (line 110) or the carrier slot (line 113). It holds no stock and no carrier slot.

### 4. The predecessor exists with a different case

- `get_variables` on the `ShipmentRequest` list (`_items`, ref 338) gives 60 entries (`_size = 60`).
  - Index `0` (ref 339): `Id = "SH-1001"`, `After = null`. The ids are sequential.
  - Index `37` (ref 376): `Id = "SH-1038"`, `Customer = "customer-29"`, `Carrier = "parcelway"`, `After = null`.
  - Index `50` (ref 210): `Id = "SH-1051"`, `After = "sh-1038"`. This is the stuck request, the same object as in section 3.
- So a request with the exact id `SH-1038` is in the batch, and its only possible completion signal is `MarkBooked("SH-1038")` (`ShipmentPipeline.cs:118`, which passes `request.Id`).

### 5. The gate's dictionary is case-sensitive and holds the waiter's key

- `get_variables` on `ShipmentPipeline` (ref 209) gives the `SequencingGate` at ref 214. Its `_booked` dictionary (ref 220) has `_count = 60`, `_comparer = NonRandomizedStringEqualityComparer+OrdinalComparer`, `_freeCount = 0`.
- `_count = 60` fits with: 59 bookings that completed (every request except `SH-1051`, each adding its exact Id as a key via `MarkBooked`), plus exactly one key created only by a waiter, `"sh-1038"`. That count is inferred, not read: I did not expand the 89-slot `_entries` array to read the keys.
- Source, `Dispatch/Dispatching/SequencingGate.cs`:
  - line 56: `Dictionary<string, TaskCompletionSource>` with no comparer, so the default is ordinal and case-sensitive (this matches the `OrdinalComparer` seen in the debugger).
  - lines 58-64, `WhenBookedAsync`: calls `Entry(shipmentId)` with `"sh-1038"` and waits on that TCS.
  - lines 66-72, `MarkBooked`: calls `Entry(shipmentId).TrySetResult()` with `"SH-1038"`. This completes a different TCS.
  - lines 74-82, `Entry`: creates a new TCS for each distinct string. The `sh-1038` TCS is never completed, so the waiter never resumes.

### 6. Dispatch counters and the misleading progress line

- `get_variables` on the `Dispatcher` (`RunAsync` frame, ref 15 → ref 332): `_dispatched = 59`, `_lines = 115`, `_retries = 9`.
- Source, `Dispatch/Dispatching/Dispatcher.cs:40-42`: progress is printed only when `dispatched % options.ProgressEvery == 0`, with `ProgressEvery = 10` (`Program.cs:147`). The last printed line is therefore `50/60`, while 59 had finished.
- `Dispatcher.cs:22-28`: all 60 requests were written and `Writer.Complete()` was called. The three finished workers exited because the channel was drained, and `RunAsync` is awaiting `Task.WhenAll` (`Dispatcher.cs:28`). `Program.cs:164-166` awaits `RunAsync`, so `stop.Cancel()` and the final summary line never run.

### 7. Things that do not explain the hang (checked)

- Stock: `StockLedger.ReserveAsync` (`StockLedger.cs:57-76`) has no reservation in the `ShipAsync` state machine for `SH-1051`, since execution never reached it. All other `StockLedger.ReserveAsync` tasks are `RanToCompletion`.
- Carrier slots: no `CarrierSlots` wait is pending. `ShipAsync` state 0 is at the first await (section 3).
- Replenishment: `ReplenishmentFeed.RunAsync` is `WaitingForActivation` on `Task.Delay`, as designed (`ReplenishmentFeed.cs:104-117`), so it is not the blocker.
- Faulted `BookAsync` tasks (two of them, `0x23e3d570080` and `0x23e3d5724e0`): these are the expected transient refusal (`BookingClient.cs:171-174`) that `ShipmentPipeline.BookAsync` retries (`ShipmentPipeline.cs:131-133`). They completed and are not the blocker.

## Root cause

`SequencingGate` identifies a shipment by an ordinal, case-sensitive string, but the `After` reference in the input (`"sh-1038"`) does not match the predecessor's Id (`"SH-1038"`). The waiter for `SH-1051` therefore waits on a key that is never completed, so its worker is stuck forever, and `Dispatcher.RunAsync` never finishes.

## What I could not see

- I did not read the dictionary's key strings directly. The `sh-1038` waiter key is inferred from `_count = 60` and the 59 completed bookings.
- I did not check the `After` values of the other 57 requests. Only `SH-1038`, `SH-1051` and `SH-1001` were read. The run shows exactly one hang, so either there is no other mismatched reference or the others resolve correctly.
- The spool files are not in this folder. `SpoolReader.Drain` deletes each file once read (`SpoolReader.cs:22`), and the spool sits under `bin\Debug\net10.0\spool`, which I did not open. So I cannot tell whether the order system wrote `sh-1038` or whether the program altered the Id. The in-memory data shows the mismatch exists in the input as read.
- I did not inspect the two faulted `BookAsync` tasks in depth beyond confirming they are the retry path.
- Liveness after detach: `list_processes` (dotnetOnly) still listed pid 33868 as `Dispatch` after `debug_stop`. Shell commands (`tasklist`, PowerShell) were refused by the permission mode, so I could not cross-check the process that way.
- No code was changed and nothing was rebuilt, as required.

## Final answer

`SequencingGate` keys shipments by an ordinal, case-sensitive string. `SH-1051` waits for its `After` reference `"sh-1038"`, but the predecessor is `SH-1038`, so the completion never reaches the waiter. That waiter's worker stays suspended, `Dispatcher.RunAsync` never finishes, and the progress line stops at 50 (the last multiple of 10, with 59 done).

{% endraw %}
