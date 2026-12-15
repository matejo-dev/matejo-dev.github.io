---
layout: default
title: "Haiku 5.5, ClrVoyant, debugger first, run 1: diagnosis"
---
{% raw %}
# Diagnosis of Dispatch (pid 31384) — the run stopped at "dispatched 50/60"

## Phase 1 — debugger only (no source or data read)

### Cause as I understand it from the debugger

The process is not busy. `Dispatcher.WorkAsync` is blocked on request **SH-1051**, inside `ShipmentPipeline.ShipAsync`, waiting for its predecessor **`sh-1038`** to be booked. The task it waits on is a `TaskCompletionSource` task that nothing completes. The booking task of the real `SH-1038` *did* complete. So the predecessor was booked, but the signal the successor waits on went to a different key: the successor looks up the predecessor with a lowercase string, and the registry stores keys in uppercase. Under the case-sensitive comparer, the lookup misses and a fresh, never-signalled TCS is created.

Working hypothesis: **the predecessor reference `"sh-1038"` (lowercase) does not match the registered key `"SH-1038"` (uppercase) in `SequencingGate._booked`, so the await never completes.** This is inferred from runtime values; the code that performs the lookup has not been read.

### Evidence (call → value)

1. `debug_attach(31384)` → session `s1`, state Running.
2. `debug_status` at 16:12:14.81 and 16:12:15.61 → `cpuTimeMs` 468 both times. Flat CPU means the process is waiting, not spinning.
3. `pause` → `wait_for_any_stop` → stop on thread **4500**, `stopId` 1. `get_callstack(4500)` → empty.
4. `get_threads` → 11 threads: 2 `.NET TP Worker` threads parked in the thread pool, 1 `.NET Timer`, 1 `.NET TP Gate`, and unnamed threads 4500, 28080, 39392.
5. `get_callstack(39392)` → `Program.<Main>()` → `TaskAwaiter.HandleNonSuccessAndDebuggerNotification` → `Task.InternalWait` → `ManualResetEventSlim.Wait` → `Monitor.Wait`. This thread is blocked in a synchronous wait inside `Main`. I did not identify which task it waits on.
6. `list_tasks` → 701 tasks total, 9 of them `WaitingForActivation` (reported via `get_async_graph(status=WaitingForActivation)`).
7. The non-timer chain, from `get_async_graph` (stopId 1):
   - `Program.<Main>` state machine `0x2171496ad28` → awaits `Dispatcher.RunAsync` (`0x2171496acd8`, a `DispatchSummary` task).
   - `Dispatcher.RunAsync` → awaits a `WhenAll` promise (`0x21714992430`).
   - `WhenAll` → `Dispatcher.WorkAsync` state machine `0x2171496a3b8`.
   - `WorkAsync` (`get_variables` ref 14): `request` = `0x21714949580`, `total` = 60, `dispatched` = **47**, `retries` = 0.
   - `WorkAsync` → awaits `ShipmentPipeline.ShipAsync` state machine `0x217149869a8`.
   - `ShipAsync` (`get_variables` 202): `request` = `0x21714949580` (same object), `predecessor` = `"sh-1038"` at `0x21714949558`, `retries` = 0.
   - `ShipAsync` request (`get_variables` 214): `Id` = `"SH-1051"`, `Customer` = `"customer-32"`, `Carrier` = `"fastfreight"`, `After` = `"sh-1038"` (same string object as `predecessor`).
   - `ShipAsync` → awaits Task **`0x21714986968`**. `get_task` → `WaitingForActivation`, no state machine of its own, continuation = `ShipAsync`.
8. `ShipAsync`'s `this` (`ShipmentPipeline`, ref 213) → `SequencingGate` `0x217149671c8`, `StockLedger` `0x217149633f0`, `CarrierSlots` `0x217149672f8`, `BookingClient` `0x21714969460`.
9. `SequencingGate` (ref 217) → `_booked`: `Dictionary<string, TaskCompletionSource>` at `0x21714967200`, `_count` = **60**, comparer `NonRandomizedStringEqualityComparer+OrdinalComparer` (case-sensitive ordinal).
10. `_booked` entries (`get_variables` on `_entries`, refs 237 onward) → keys are uppercase, e.g. entry 0 = `"SH-1004"`, entry 35 = `"SH-1038"` with value TCS `0x217149879c8`.
11. TCS `0x217149879c8` → `_task` = `0x217149879e0`. `get_task(0x217149879e0)` → **`RanToCompletion`**. The predecessor `SH-1038` was booked successfully.
12. The task `ShipAsync` waits on, `0x21714986968`, is **not** `0x217149879e0`. It is a TCS task that is still `WaitingForActivation`.
13. `StockLedger._replenished` (ref 227) → TCS task `0x21714977c20`, `WaitingForActivation`. Not awaited by `ShipAsync`, so I rule it out as the direct cause.
14. Faulted `BookingClient.BookAsync` tasks (`0x2171496e788`, `0x21714972638`, `0x2171497c798`) with `m_isHandled` = true. Their exceptions are `Dispatch.Carriers.TransientBookingException`: "parcelway asked to retry SH-1024" and "northline asked to retry SH-1006". The third exception was not read. These belong to other requests and are not obviously linked to the hang.
15. `ReplenishmentFeed.RunAsync` is awaiting a `Task.Delay` (`0x21714977c60`). It is a normal periodic loop and not part of the wait.
16. `get_output` → empty string, state Running. The debuggee's output is not relayed to this session, so I could not read the console side.

### What I could not see

- The lookup code in `SequencingGate` and the `ShipAsync` code, so I cannot say which method creates the replacement TCS or how.
- Whether any other key in `_booked` is lowercase. I confirmed `SH-1038` is uppercase but did not scan all 60 entries. The count of 60 matches the 60 requests, so I have no sign of a stray lowercase key.
- Why `After` is lowercase (`sh-1038`) while `Id` is uppercase (`SH-1051`). The origin of this value is in the data, which I have not read.
- The discrepancy between the printed `dispatched 50/60` and the `dispatched` local = 47 in `WorkAsync`. Either the printed counter is a different variable, or the local is stale. Not resolved.
- What thread 39392 is blocked on inside `Program.<Main>()`.
- The third faulted booking's exception.
- Whether the same key mismatch would stall every request whose `After` is lowercase, or only this one.

## Phase 2 — checked against source and data

Files read: `Dispatch/Dispatching/SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `DispatchOptions.cs`, `Program.cs`, `Spool/SpoolReader.cs`, `Model/ShipmentRequest.cs`, `Carriers/BookingClient.cs`, `Carriers/CarrierSlots.cs`, `Stock/StockLedger.cs`, `Stock/ReplenishmentFeed.cs`, and the run output `program-output.txt` (`stderr.txt` is empty). I did not open `prompt.txt` or `result.json`.

### Confirmed

- **The mismatch is in the code.** `SequencingGate._booked` is a `Dictionary<string, TaskCompletionSource>` with the default comparer, which is ordinal and case-sensitive. That matches the `OrdinalComparer` I saw in Phase 1 (`get_variables` on `_booked`, ref 224/225, comparer at `0x21714801020`).
- **A lookup miss creates a never-signalled TCS.** `SequencingGate.Entry` (lines 28–36) inserts a new `TaskCompletionSource` when the key is absent. `WhenBookedAsync` (line 16) returns that TCS's task, wrapped with `WaitAsync`. This is the plain `Task` the debugger showed as `WaitingForActivation` at `0x21714986968`, with `ShipAsync` as its continuation.
- **Case is set on the two sides differently.** `MarkBooked(request.Id)` stores the key as the request's `Id`, which is `SH-1038` (uppercase, the key I saw at `_booked` entry 35). The waiter uses `request.After` (`ShipmentPipeline.cs` line 22–24), which was `"sh-1038"` in the debugger. The data is not normalised anywhere: `ShipmentRequest` is a plain record and `SpoolReader` only sets `PropertyNameCaseInsensitive`, which affects property names, not values.
- **The stuck request holds nothing.** `ShipAsync` waits (line 24) before `ReserveAsync` (line 27) and before the carrier slot (line 30). So `SH-1051` holds no stock and no `CarrierSlots` semaphore. The semaphores I saw completed in Phase 1 are consistent with that.
- **The "dispatched 50/60" line is not the current count.** `Dispatcher.WorkAsync` prints only when `dispatched % ProgressEvery == 0`, and `ProgressEvery` is 10 (`Program.cs` line 10). The printed value is the last multiple of ten, not the counter. The `dispatched` local I read as 47 is per worker: `Interlocked.Increment` returns the shared value, which the worker stores in its own local. `Workers` is 4 (`Program.cs` line 10), and the Phase 1 task list had four `WorkAsync` states, three `RanToCompletion` and one stuck.
- **Faulted `BookAsync` tasks are normal.** `BookingClient.BookAsync` throws `TransientBookingException` on attempt 1 when `StableHash(Id) % 6 == 0`. `ShipAsync`'s `BookAsync` loop catches it and retries (lines 41–52). The three faulted tasks I saw (`SH-1024`, `SH-1006` and one unread) are handled retries, not the cause.
- **The replenishment feed is a normal periodic loop.** `ReplenishmentFeed.RunAsync` sleeps 150 ms between `Replenish` calls and runs until `stop.Cancel()`, which happens only after `Dispatcher.RunAsync` returns. It explains the `Task.Delay` I saw awaited and the `_replenished` TCS waiting, but it does not block anything.

### Contradicted or corrected

- **My Phase 1 reasoning on the dictionary count was wrong.** I wrote that `_count` = 60 matched the 60 requests, so there could be no stray lowercase key. But `Entry` adds a key for each waiter as well as for each `MarkBooked`. The consistent reading is: 59 uppercase keys (one per completed `MarkBooked`) plus the one lowercase `"sh-1038"` added by the stuck waiter = 60. That supports the mismatch, but I have not scanned all 60 entries to confirm it.
- **"Dispatched 47" versus "50/60" is explained** (see above). It is not a discrepancy in the program.

### Added by the source

- **Only one request is blocked.** The other three `WorkAsync` states ran to completion and the channel drained, so 59 requests were dispatched (inferred from the task states and the count above, not read from `_dispatched`). `SH-1051` is the only pending `ShipAsync`, and no other `ShipAsync` waits on an uppercase `SH-1051` key. The process therefore never reaches `Task.WhenAll`, the summary, or `stop.Cancel()`.
- **Nothing detects a predecessor that never arrives.** A waiter for an id that is never booked, whether by a typo or because its own booking failed, waits forever. `MarkBooked` runs only after a successful booking (line 35), so a non-transient exception in `BookAsync` would leave every dependent shipment waiting in the same way. I did not see that case in this run.
- **The case inconsistency has a precedent in the same program.** `CarrierSlots` deliberately uses `StringComparer.OrdinalIgnoreCase` for carrier names (line 8). `SequencingGate` does not, so the two classes disagree on whether identifiers are case-sensitive.

### What is still open

- **The origin of `"sh-1038"` in the data.** `SpoolReader` deletes each file after reading it, and no `spool` folder is present now. So I could not read the request file, and I cannot say whether the order system wrote `sh-1038` or whether something upstream lowercased it. The value I saw came from the debugger (`After` at `0x21714949558`).
- **Thread 39392.** Its stack has `Program.<Main>()` in a synchronous `Task` wait (`TaskAwaiter.HandleNonSuccessAndDebuggerNotification` → `Monitor.Wait`). `Program.cs` has no explicit blocking call, so this is probably the compiler-generated `GetResult` on an `await`, not a separate defect. I did not identify the task it waits on, so this stays open.
- **Whether other requests in the batch use lowercase `After` values.** Only `SH-1051` was blocked, so none of the others with an `After` value is stuck, but I did not check the rest of the batch against the dictionary.

## Final answer

`SequencingGate` keys its waiters by the predecessor's id using a case-sensitive dictionary, but `request.After` names that predecessor in lowercase (`sh-1038`) while the booked key is uppercase (`SH-1038`). The lookup misses, `Entry` creates a fresh TaskCompletionSource that nothing will ever signal, and `SH-1051`'s `ShipAsync` waits forever, so `Dispatcher.WorkAsync` never finishes and `Task.WhenAll` never completes. The printed "50/60" is only the last multiple of ten; the 59 other requests had already been dispatched.

{% endraw %}
