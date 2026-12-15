---
layout: default
title: "Haiku 5.5, ClrVoyant, debugger first, run 3: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 46696) stopped at 50/60

## Phase 1: debugger only

Only the clrvoyant MCP tools were used. No source file (.cs, .csproj) or data file was opened. Evidence is cited by call and value. All stack and task reads are from stop 1 (`pause`, thread 12560).

### How the process was observed

- `debug_attach(46696)` gave state Running.
- `debug_status` twice, about one second apart: `cpuTimeMs` stayed at 468. The process is idle, not spinning.
- `pause` then stop 1 on thread 12560 (".NET TP Gate"). That thread is idle in `WaitHandle.WaitOneNoCheck` (ThreadPool gate). Threads inspected: this one only. The other 10 threads (ThreadPool workers, timer, three unnamed) were not inspected.
- The console output in the task description reached "dispatched 50/60" and then stopped. `get_output` returned empty text and no captured output.

### The async chain that is blocked

`list_tasks` filtered to `WaitingForActivation` gave 11 tasks. The relevant chain, from `get_async_callstack` on `0x203f9185280` (stopId 1):

1. `Program.Main` awaits `Dispatcher.RunAsync` (`0x203f9168268` → `0x203f9168218`).
2. `Dispatcher.RunAsync` awaits a `WhenAll` task (`0x203f918bbe0`).
3. `Dispatcher.WorkAsync` (`0x203f9167258`) awaits `ShipmentPipeline.ShipAsync` (`0x203f9185280`).
4. `ShipmentPipeline.ShipAsync` is in state `<>1__state = 0` (not yet resumed). Its `request` is `SH-1051` (`Id "SH-1051"`, customer `customer-32`, carrier `fastfreight`). Its `<predecessor>5__1` is `"sh-1038"`. `retries` is 0. Its `<>u__1` `TaskAwaiter` has `m_task = 0x203f9185240`.
5. `0x203f9185240` is a plain `Task` with `m_stateFlags` 33555520 (includes `WaitingForActivation` = 0x2000000). It has no state machine and no result. Its only continuation is the `ShipAsync` box for SH-1051 (`m_continuationObject = 0x203f9185280`).

`ShipAsync` therefore waits on a Task that nothing has completed.

### Which TaskCompletionSource owns that Task

`SequencingGate` (object `0x203f91646d0`, from `ShipmentPipeline` field `<sequencing>P`) has `_booked`, a `Dictionary<string, TaskCompletionSource>` with `_count = 60`. Entry index 48 (`_entries[48]`, `next = -1`) has:

- `key = "sh-1038"` (lowercase), `value` = TCS at `0x203f9185228`.
- That TCS's `_task` = `0x203f9185240`, the same Task `ShipAsync` awaits.

So: SH-1051 waits for the sequencing signal of its predecessor `sh-1038`. The signal (TCS of `sh-1038`) has never been completed.

### Key spelling in `_booked`

Keys I expanded: `"SH-1002"` (index 0), `"SH-1031"` (index 36), `"SH-1040"`, `"SH-1052"` (index 49), all uppercase. `"sh-1038"` (index 48) is lowercase. I did not scan all 60 keys, so I cannot say whether an uppercase `"SH-1038"` also exists.

### Other state read

- `StockLedger` (`0x203f91608c8`): `_onHand` holds 8 SKUs, all `40`: CHAIR-01, CHAIR-02, DESK-10, DESK-12, LAMP-03, LAMP-05, SHELF-20, SHELF-22. Stock is not depleted now.
- `StockLedger._replenished` is a TCS whose Task (`0x203f9177c20`) is `WaitingForActivation`. `ReplenishmentFeed.RunAsync` (`0x203f9163128`) is in a `Task.Delay` (`DelayPromiseWithCancellation`). This feed is not on the chain that blocks SH-1051.
- `Dispatcher` (`0x203f9164ae0`) fields: `_dispatched = 59`, `_lines = 115`, `_retries = 9`.
- `Dispatcher.WorkAsync` locals: `total = 60`, `dispatched = 48`, `retries = 0`, `request = SH-1051`.
- `list_tasks` status `Faulted`: 9 tasks, all `BookingClient.BookAsync` state machines. Count matches `_retries = 9`.
- One faulted `BookAsync` (`0x203f916c0a0`) has `m_exceptionsHolder` → `ExceptionDispatchInfo` → `_exception` = `Dispatch.Carriers.TransientBookingException`, `_message = "northline asked to retry SH-1006"`, `HResult = -2146233088`. I did not read the other eight exceptions.
- `list_tasks` status `Canceled` and `WaitingForChildrenToComplete`: 0 tasks each.
- `BookingClient` (`0x203f9164930`) and `CarrierSlots` (`0x203f9164800`, `_slots` = Dictionary<string, SemaphoreSlim>) were reached but I did not expand their slot states.

### Working diagnosis (from the debugger alone)

The dispatcher is not spinning or deadlocked on a thread. It is waiting for a logical signal. `SH-1051` cannot be shipped until its predecessor `sh-1038` is marked as booked, and the TCS for `sh-1038` has never been completed. Nine `BookAsync` calls faulted with `TransientBookingException` (the one I read is for SH-1006, "northline asked to retry"), and `_retries = 9`. The most likely explanation is that the booking for `sh-1038` (or a request it depends on) failed transiently, the failure path never completed its TCS, and the dispatcher awaits it forever. Confidence in the mechanism: medium. Confidence that the TCS is the thing blocked: high (verified by object identity: `_task` equals the awaited Task).

A possible contributing factor to check in Phase 2: the key `"sh-1038"` is lowercase while others are uppercase. If the completion path normalises or uppercases the id, a `Complete` call would miss this entry silently. This is a guess until the source is read.

### What I could not see

- The state machine of `sh-1038`'s own `ShipAsync` (completed or not). I did not find it among the 48+ `RanToCompletion` `ShipAsync` tasks, and I did not scan for it.
- Whether the `BookAsync` faults belong to `sh-1038`, or which request each one belongs to. Only SH-1006 is named.
- The reason for the console count (50) versus `Dispatcher._dispatched` (59) versus `WorkAsync.dispatched` (48). These three counters disagree.
- The other 9 threads' stacks.
- Whether the TCS was ever completed and then replaced (the dictionary holds one entry per key).

Next step: Phase 2, read the source and data and check the points above.

## Phase 2: source and data check

### What I read

Source: `Dispatch/Dispatching/SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `DispatchOptions.cs`; `Dispatch/Carriers/BookingClient.cs`, `CarrierSlots.cs`; `Dispatch/Stock/StockLedger.cs`, `ReplenishmentFeed.cs`; `Dispatch/Spool/SpoolReader.cs`; `Dispatch/Model/ShipmentRequest.cs`; `Dispatch/Program.cs`. Output: `program-output.txt` (same five progress lines as the task description), `stderr.txt` (empty).

Data: there is no `data/` folder and no spool directory under `bin/Debug/net10.0/`. `SpoolReader.Drain` deletes each spool file after reading it, so the request data itself is not available. I did not open `result.json` or `prompt.txt`.

### Confirmed by the source

- **The stuck await is the sequencing wait.** `ShipAsync` first awaits `sequencing.WhenBookedAsync(predecessor)` (`ShipmentPipeline.cs:22-25`), before stock or carrier slots. Its state 0 and `predecessor = "sh-1038"` from Phase 1 match that position exactly.
- **The awaited Task is the gate's TCS Task.** `WhenBookedAsync` returns `Entry(id).Task.WaitAsync(ct)` (`SequencingGate.cs:12-18`). With a non-cancellable token (`RunAsync(requests)` uses the default token), that returns the same Task, and the debugger showed the same object address (`_task` = `0x203f9185240`).
- **The gate's dictionary is case-sensitive.** `_booked` is a `Dictionary<string, TaskCompletionSource>` with the default comparer (`SequencingGate.cs:10`). The waiter registers under `request.After` as typed (`"sh-1038"`). The signal is sent by `MarkBooked(request.Id)` (`ShipmentPipeline.cs:35`), with `Id` as typed. Neither side normalises case.
- **Only a successful booking sends the signal.** `MarkBooked` runs after `BookAsync` returns, which is after the carrier slot is released (`ShipmentPipeline.cs:30-35`). A request that finishes normally signals under its own `Id`.
- **The 9 faulted `BookAsync` tasks are designed retries.** `BookingClient.BookAsync` throws `TransientBookingException` only on `attempt == 1` when `StableHash(Id) % 6 == 0` (`BookingClient.cs:16-19`). `ShipAsync` retries up to `MaxAttempts = 4` (`ShipmentPipeline.cs:17, 48-50`). So the faults were caught and recovered. `Dispatcher._retries = 9` is exactly that count.
- **The three counters reconcile.** `Dispatcher._dispatched = 59` is the number of completed `ShipAsync` calls, which is 60 minus the blocked one. The console prints only when `dispatched % ProgressEvery == 0` (`Dispatcher.cs:39-43`), so the last line is `50/60` and the next would be `60/60`. The `dispatched = 48` in `WorkAsync` is a per-worker local, not the global count.
- **The `_booked` count fits the mismatch.** `_count = 60` equals 59 signal keys (the Ids of the completed requests) plus one waiter key for `"sh-1038"` that nobody signals. This is count arithmetic, not a direct read of the keys.
- **Stock is not the blocker.** `ReserveAsync` runs after the sequencing wait (`ShipmentPipeline.cs:27`), so the blocked request never reached it. The 8 SKUs at 40 in Phase 1 are not the reason it stopped.
- **The hang is silent.** `Dispatcher.RunAsync` ends with `Task.WhenAll(workers)` (`Dispatcher.cs:28`). The blocked worker never finishes, so `WhenAll` never completes. `WhenBookedAsync` has no timeout and no check that the predecessor exists in the batch. The idle CPU in Phase 1 (468 ms, flat) is consistent with that.

### Contradicted by the source

- **My Phase 1 working diagnosis is wrong on the mechanism.** I said the `sh-1038` booking failed transiently and its TCS was never completed. The source shows the transient faults are retried, and no `ShipAsync` is Faulted. `sh-1038` completed normally and signalled under its own `Id`. The problem is that the signal and the wait use different strings.
- **I had the direction of the casing mismatch backwards.** I guessed the completion path normalised or uppercased the id. It does not normalise anything. The waiter uses the raw lowercase `After` string, and the signal uses the raw `Id`.

### Added by the source

- **Root cause: the id is spelled differently in two fields.** `SH-1051` has `After = "sh-1038"`, and the request it depends on was signalled under `Id` = `"SH-1038"` (inferred; the uppercase key was not read, and the spool is gone). `SequencingGate` is case-sensitive, so the waiter for `"sh-1038"` never sees the signal. `CarrierSlots` uses `StringComparer.OrdinalIgnoreCase` for carrier names (`CarrierSlots.cs:8`), so the codebase uses case-insensitive matching for one kind of key and case-sensitive matching for shipment ids. That inconsistency is the likely origin.
- **Why only one request hangs.** Every other `After` in the batch matched its predecessor's `Id` exactly, since the other 59 completed. Only `SH-1051` has the mismatch (inferred from the completed count).

### Could not confirm

- The actual `Id` and `After` strings in the spool. The files were deleted on read, so I cannot check whether the producer wrote `SH-1038` and `sh-1038` or whether the casing was introduced in the spool hand-off.
- Whether an uppercase `"SH-1038"` key exists in `_booked`. I did not scan the 60 entries; the count arithmetic supports it.

### Fix direction (not applied; no files changed, no rebuild)

Normalise shipment ids once, at the spool boundary (`SpoolReader` or the `ShipmentRequest` constructor), so `Id` and `After` share one form. Then fail fast when an `After` names no request in the batch, instead of waiting forever. Changing only the comparer in `SequencingGate` would hide the mismatch rather than remove it.

## Final answer

Request `SH-1051` declares `After = "sh-1038"` (lowercase), but the request it depends on signals completion under a differently cased `Id` (inferred to be `"SH-1038"`). `SequencingGate` keys its signals with a case-sensitive dictionary, so the wait for `"sh-1038"` never completes, and `Dispatcher.RunAsync`'s `Task.WhenAll` then never returns, leaving the process idle at 59 dispatched. The 9 `BookAsync` transient faults are a red herring: they are retried successfully (`_retries = 9`).

{% endraw %}
