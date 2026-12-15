---
layout: default
title: "Haiku 5.5, ClrVoyant, debugger first, run 2: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 43628) stops at 50/60

## Phase 1 — debugger only (no source or data read)

### What I did
- `debug_attach(43628)` → session `s1`, state Running.
- `get_output` returned empty text: output of an attached process is not relayed, so the printed lines are known only from the task description.
- `debug_status` twice, ~13 ms apart: `cpuTimeMs` 343 both times → the process is **waiting, not spinning**.
- `pause` + `wait_for_any_stop` → stop `stopId 1`, reported on thread 9980 (`.NET Timer`, idle). This was not the interesting thread.
- `get_callstack` on all 11 threads.
- `list_tasks`, `get_async_graph` (all and `WaitingForActivation`), `get_async_callstack`, `get_task`, `get_variables` on the relevant async state machines and their fields.

### Threads (stopId 1)
- Thread **42156** (main, unnamed) — stack: `Program.<Main>()` → `TaskAwaiter.HandleNonSuccessAndDebuggerNotification` → `Task.InternalWait` → `ManualResetEventSlim.Wait` → `Monitor.Wait`. **Main is blocked on a Task that has not completed.**
- Threads 20736, 30928, 31576, 32884, 33064, 44164: thread-pool workers, idle in `LowLevelLifoSemaphore.WaitForSignal`.
- Thread 34916: `.NET TP Gate`, idle.
- Threads 46192, 46696: no managed frames returned (possibly native / not inspectable).

### Async chain from Main (all at stopId 1)
`Program.<Main>` (WaitingForActivation, awaiting 0x2647a9681a8)
→ `Dispatcher.RunAsync` → `DispatchSummary` task 0x2647a9681a8 (WaitingForActivation, awaiting 0x2647a98bdf8)
→ `Task.WhenAllPromise` 0x2647a98bdf8 (WaitingForActivation, continuation → RunAsync)
→ `Dispatcher.WorkAsync` 0x2647a967888 (WaitingForActivation, awaiting 0x2647a9826f0) — this is one of the 4 workers (`workers` = `Task[4]`; the other three `WorkAsync` instances are RanToCompletion)
→ `ShipmentPipeline.ShipAsync` 0x2647a9826f0 (WaitingForActivation, awaiting plain Task 0x2647a9826b0)
→ plain `System.Threading.Tasks.Task` 0x2647a9826b0 (WaitingForActivation; `notAStateMachine`; no action, no scheduler; its only continuation is `ShipAsync` above).

Evidence: `get_async_graph` (status filter WaitingForActivation) lists exactly these nodes plus `ReplenishmentFeed.RunAsync` (awaiting a `DelayPromiseWithCancellation` — a periodic timer loop, not the blocker) and `ReadAllAsync` (`notSuspended`).

### Values (stopId 1)
- `Dispatcher.WorkAsync` locals (variablesReference 42): `total = 60`, `dispatched = 47`, `retries = 0`, `request = null`, `reader` = `BoundedChannelReader<ShipmentRequest>`.
- `Dispatcher.RunAsync` (variablesReference 43): `requests` = `List<ShipmentRequest>`, `workers` = `Task[4]`.
- `ShipmentPipeline.ShipAsync` locals (variablesReference 181): `request` = `{Dispatch.Model.ShipmentRequest}` at 0x2647a949540, `predecessor` = **"sh-1038"**, `retries = 0`.
- The request object (variablesReference 186): `Id = "SH-1051"`, `Customer = "customer-32"`, `Carrier = "fastfreight"`, `After = "sh-1038"`, `Lines` = `List<ShipmentLine>`.
- `ShipmentPipeline` fields: `<sequencing>P` = `SequencingGate`, `<stock>P` = `StockLedger`, `<carriers>P` = `CarrierSlots`, `<booking>P` = `BookingClient`.
- `SequencingGate` fields: `_lock` (object), `_booked` = `Dictionary<string, TaskCompletionSource>`.
- `_booked`: `_count = 60`, `_version = 60`, `_freeCount = 0`. So the gate has one TaskCompletionSource registered per request.

### Diagnosis (from the debugger alone)
- The process is not busy: it is blocked on a Task graph, not CPU-bound.
- Three of four dispatch workers have finished. The fourth worker is stuck inside `ShipAsync` for `SH-1051`, which is sequenced **after** `sh-1038`. It awaits a plain Task that `SequencingGate` completes when `sh-1038` is booked.
- That completion signal has not arrived. The most likely reason is that `sh-1038` never completed its booking, or completed it without setting its `TaskCompletionSource`. Nothing in the gate itself is stuck; it is a missing `SetResult` / `TrySetResult`.
- Because `WorkAsync` (worker 4) never returns, `WhenAll` never completes, `Dispatcher.RunAsync` never returns, and `Main` waits forever. This explains why output stops at 50/60 with no exception.
- Three `BookingClient.BookAsync` state machines are `Faulted` (tasks at 0x2647a96c400, 0x2647a971ab0, 0x2647a972430, 0x2647a97b8d8 — four in the list). A faulted booking, if it belongs to `sh-1038`, would be a plausible reason the gate was never signalled. **Not verified.**

### What I could not see
- **Which `_booked` entry belongs to `sh-1038`.** The dictionary's `_entries` array has 89 slots and the entries are opaque in `get_variables`; I did not walk all 60 to find the key `"sh-1038"` and read its TaskCompletionSource state.
- **Whether `sh-1038` was ever started, finished, or faulted.** I did not enumerate the `ShipAsync` / `BookAsync` instances by request id. The faulted `BookAsync` tasks' state machines came back as `StateMachine: null` on the Task fields view, so I could not read their request or exception.
- **Exception objects.** `get_exception_info` was not called on any thread; no thread is in a faulted state.
- **The printed counter vs. the local.** The program printed `dispatched 50/60`, but the `WorkAsync` local `dispatched` is **47**. The discrepancy is not explained by the debugger; it may come from a different counter (shared field, or a log line written after a batch) — **unknown**.
- **Threads 46192 and 46696** returned no managed stack.
- **Live output.** `get_output` does not capture an attached process, so I have no stdout/stderr beyond the task description.
- The process is still **paused** at stopId 1 and attached. It has not been resumed or detached yet.

---

## Phase 2 — source and data check

### Sources and data read
- `Dispatch\Dispatching\SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `Program.cs`, `Carriers\BookingClient.cs`, `Spool\SpoolReader.cs`, `Model\ShipmentRequest.cs`.
- `program-output.txt` (same five progress lines as the task description) and `stderr.txt` (empty).
- **There is no `data/` folder in this run.** `SpoolReader.Drain` deletes each spool file after reading it (`SpoolReader.cs:22`), so the original spool files are gone. The request data was checked only through the live process (see below).

### Confirmed
- **Stuck shipment and its wait.** `ShipmentPipeline.ShipAsync` waits on `sequencing.WhenBookedAsync(request.After)` before reserving stock (`ShipmentPipeline.cs:22-25`). The `predecessor` local (`"sh-1038"`) and `request.Id = "SH-1051"` from Phase 1 are exactly this code path.
- **The gate is keyed by exact string.** `SequencingGate._booked` is a `Dictionary<string, TaskCompletionSource>` with the default comparer (`SequencingGate.cs:10`), which is ordinal and case-sensitive. `WhenBookedAsync` and `MarkBooked` look up by the same string. Nothing normalises case.
- **The signal is only sent on success.** `MarkBooked(request.Id)` runs at the end of `ShipAsync` (`ShipmentPipeline.cs:35`), after a successful booking. The Phase 1 graph (one pending `ShipAsync` awaiting a plain Task with no continuation other than that method) matches a wait that is never completed.
- **Id of the predecessor is uppercase.** The live request list (`Dispatcher.RunAsync` `requests`, `_items` at variablesReference 296, read at stopId 1) holds the requests in order `SH-1001` … `SH-1060`. I checked indices 0, 1, 37, 50, 51 and 59: `SH-1001`, `SH-1002`, `SH-1038`, `SH-1051`, `SH-1052`, `SH-1060`. `SH-1038` has `After = null`.
- **The count explains itself.** `SequencingGate._booked` holds `_count = 60`. Each of the 59 requests that completed called `MarkBooked`, which created 59 entries. `WhenBookedAsync("sh-1038")` created one more entry under a key no request ever marks. 59 + 1 = 60.
- **59 of 60 finished.** `Dispatcher._dispatched = 59`, `_lines = 115`, `_retries = 9` (read from the Dispatcher object at variablesReference 183, stopId 1). Only `SH-1051` is missing.

### Contradicted or corrected from Phase 1
- **"Faulted `BookAsync` tasks are the likely cause": rejected.** `BookingClient.BookAsync` throws `TransientBookingException` only on attempt 1 for ids whose hash is divisible by 6 (`BookingClient.cs:16-19`). `ShipmentPipeline.BookAsync` catches it and retries up to four attempts (`ShipmentPipeline.cs:48-50`). Those faults are the expected, handled transients. They are not the wait.
- **"Printed 50/60 and local `dispatched = 47` means the run is at 47–50": corrected.** The printed value is the last multiple of 10 reached by the shared counter; with 59 completed, the next print would be at 60, so 50 is the last line printed. The 47 I read was the local of the one stuck `WorkAsync` frame, which holds the value its own last `Interlocked.Increment` returned. It is not the total.
- **Thread stacks and async graph**: consistent with the source. Nothing was in a busy loop; the 343 ms CPU reading was idle.

### Added by Phase 2
- **Root cause in the data.** `SH-1051` declares `After = "sh-1038"` (lowercase). The shipment it names is `SH-1038` (uppercase). No request with id `sh-1038` exists, so no `MarkBooked("sh-1038")` ever runs, and `SH-1051` waits forever.
- **Why nothing reports it.** Nothing checks that `After` refers to a request in the batch; `SpoolReader.Drain` only deserialises. The gate has no timeout. `Dispatcher.RunAsync` awaits `Task.WhenAll(workers)` (`Dispatcher.cs:28`), so one blocked worker keeps the whole run waiting, while the other three workers have already drained the channel. Nothing throws, so the process prints nothing further.
- **Same class of hazard, not triggered in this run.** `MarkBooked` runs only on success. If a shipment fails with a non-transient exception in `ReserveAsync`, `AcquireAsync` or `BookAsync`, every shipment that lists it as `After` waits forever in the same way. The earlier code path does not signal failure to the gate.

### Not verified
- **Where the lowercase `sh-1038` came from.** The spool file is deleted after reading, and there is no `data/` folder, so I could not inspect the original `After` value. Whether the order system writes lowercase ids, or whether the file was hand-edited, is unknown.
- **Whether other `After` values are wrong.** I only followed the one blocked chain. The other 59 shipments finished, so this run has no other unresolved dependency. I did not check every `After` in the list.
- **The dangling `After` is inferred from the entry count and the id list, not read from the gate's keys.** I did not walk the 89 entries of `_booked` to find the `"sh-1038"` key itself. The counts above fit the explanation exactly, but they are not a direct read of the key.
- **Process state.** `debug_stop(terminate=false)` returned `stopped`, and `list_processes` still shows pid 43628 running. I did not confirm that the process resumed from the pause.

## Final answer

`SH-1051` declares `After = "sh-1038"` in lowercase, but the request it names is `SH-1038`. `SequencingGate` keys its completion sources with a case-sensitive dictionary, so the wait for `"sh-1038"` is never signalled. Nothing validates that `After` refers to a shipment in the batch and the wait has no timeout, so the worker, `Dispatcher.WhenAll` and `Main` block silently after 59 of 60 shipments.

{% endraw %}
