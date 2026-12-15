---
layout: default
title: "Haiku 5.5, dotnet-dump, dump first, run 1: diagnosis"
---
{% raw %}
# Diagnosis of pid 23272 (Dispatch) — stalled after "dispatched 50/60"

## Phase 1 — from the memory dump only (no source or data files opened)

### Artifacts collected

- `dispatch-1.dmp` — full dump, taken with `dotnet-dump collect -p 23272 --type Full`. The process was not stopped or restarted.
- All analysis with `dotnet-dump analyze dispatch-1.dmp -c ... -c exit` (SOS commands).
- Note on tooling: some Bash and PowerShell calls were refused by the permission mode. Only the commands listed below ran.

### Conclusion in one paragraph

The process is not busy: the managed main thread is blocked in `Task.Wait` (from `Program.<Main>`), and the thread pool is idle. The chain of waiting async operations ends in one `ShipmentPipeline.ShipAsync` for request **`SH-1051`**. That operation is waiting on a `TaskCompletionSource` that is stored in `SequencingGate`'s dictionary under the key **`sh-1038`** (lowercase). The dictionary is case-sensitive (`OrdinalComparer`). Request `SH-1038` completed under its own key `SH-1038`, so nothing ever completes the lowercase key. The stalled request's own key `SH-1051` is also absent from the gate. The hang is therefore a case-sensitive lookup miss in the sequencing gate, on a predecessor id that appears in the data with a different case.

### Evidence

1. **Process is alive, not spinning.**
   - `threads` / `clrthreads`: 11 managed threads. Main thread is OSID 0x422C (managed thread 0). Thread-pool workers and the finalizer are in `GetQueuedCompletionStatus` / `LowLevelLifoSemaphore.WaitForSignal`, i.e. idle.
   - `clrstack -all` for thread 0: `Program.<Main>` → `TaskAwaiter.HandleNonSuccessAndDebuggerNotification` → `Task.InternalWait` → `Monitor.Wait`. The main thread is blocked on a `Task.Wait`.
   - Thread 0x7 (`ReplenishmentFeed.RunAsync`, a timer-based loop) is waiting on `TimerQueue`. It is a background loop, not the cause.

2. **Async chain (`dumpasync`).**
   - `dumpasync` STACK 2 (the pipeline chain): `Task` 0x203bd5885d0 (leaf) → `ShipmentPipeline+<ShipAsync>d__6` (box 0x203bd588610, state 0 = awaiting) → `Dispatcher+<WorkAsync>d__7` (state 0) → `WhenAllPromise` → `Dispatcher+<RunAsync>d__6` (state 1) → `Program+<<Main>$>d__0` → `SetOnInvokeMres`.
   - `gcroot 0x203bd5885d0` (also from `Program.<Main>`): `Dispatcher` (0x203bd566908) → `ShipmentPipeline` (0x203bd566828) → `SequencingGate` (0x203bd5664f8) → `Dictionary<string, TaskCompletionSource>` `_booked` (0x203bd566530) → `_entries` array → `TaskCompletionSource` 0x203bd5885b8 → `_task` = 0x203bd5885d0.
   - The leaf task has `m_stateFlags` 33555520 (0x2000440): WaitingForActivation, no RanToCompletion. It has not completed.

3. **Which request is stuck.**
   - `ShipAsync` state machine (0x203bd588548): `<>1__state` = 0, `<retries>5__2` = 0, `<predecessor>5__1` = string 0x203bd549368 = `"sh-1038"`, `request` = 0x203bd549390.
   - `ShipmentRequest` 0x203bd549390: `<Id>` = 0x203bd549000 = `"SH-1051"`, `<Customer>` = `"fastfreight"`, `<After>` = 0x203bd549368 = `"sh-1038"`.
   - Across the 60 `ShipAsync` state machines (`dumpheap -mt`, 60 instances), 59 have `<>1__state` = -2 (completed) and exactly one has state 0 — the `SH-1051` one above. So one request is pending, and it is the only pending one.

4. **The gate's keys (`_booked`, 60 entries).**
   - `_booked._comparer` is `OrdinalComparer` (case-sensitive), verified by `dumpobj` on the comparer object: the dictionary holds `OrdinalComparer`, not `OrdinalIgnoreCaseComparer`.
   - Reading all 60 keys with `dumpobj` on each `Entry.key`: the keys are `SH-1001` … `SH-1060` **except `SH-1051`**, plus one extra key **`sh-1038`** (lowercase).
   - The key object for `sh-1038` is the same string object (0x203bd549368) as `SH-1051`'s `<After>`. So the entry was created from the waiter's predecessor value, not from a request id.

5. **The predecessor did complete, under its own key.**
   - The entry for key `SH-1038` holds TCS 0x203bd57c0a8, whose `_task` is 0x203bd57c0c0.
   - That task's `m_stateFlags` is 117441600 (0x7000440). It includes the RanToCompletion bit (0x1000000), so `SH-1038` completed successfully (flag values are general knowledge of `TaskStateFlags`, not checked against this runtime build).
   - The TCS that `SH-1051` awaits (key `sh-1038`, 0x203bd5885b8) has the pending task 0x203bd5885d0 described above.

6. **Other things I checked and excluded.**
   - Carrier slots: the three `SemaphoreSlim` instances in `CarrierSlots._slots` each have `m_currentCount` = 2, `m_maxCount` = 2, `m_waitCount` = 0. No slot is leaked and nothing waits on a slot.
   - Stock: all 15 `StockLedger.ReserveAsync` boxes are completed (`m_result` set, state machine cleared). The `_replenished` TCS is not what the stalled request waits on.
   - Transient exceptions: 9 `TransientBookingException` objects. Their messages are handled retries, e.g. `"northline asked to retry SH-1006"`, `"northline asked to retry SH-1015"`. Some `ShipAsync` machines have `<retries>5__2` = 1. The retry path itself works.
   - Progress line: the program prints only every tenth dispatch. "dispatched 50/60" is therefore just the last printed multiple. The heap shows 59 completed `ShipAsync` machines, so the program is one request short of done.

### Working explanation (from the dump)

`SequencingGate` keeps one `TaskCompletionSource` per request id, in a case-sensitive dictionary. A request that has an `<After>` predecessor awaits the TCS under the key equal to its `After` value. Request `SH-1051` has `After = "sh-1038"` (lowercase), while the predecessor's own key is `"SH-1038"`. The waiter therefore awaits an entry that is created under the lowercase spelling and never completed, and `SH-1051`'s own key is never added to the gate. The dispatcher's `WhenAll` never finishes, the main thread stays in `Task.Wait`, and the process prints nothing more.

### What the dump does NOT show (could not see)

- The spool file contents: whether the data really contains `"sh-1038"` lowercase in `After`, or whether a lowercase value is introduced by the loader or by code. Only the heap value is visible.
- The gate's code: which operation creates the lowercase `sh-1038` entry (the waiter's `After` lookup or some registration step), and whether `SH-1051`'s own key is meant to be added before or after waiting. Heap evidence only.
- Whether `SH-1038` completed through the normal success path or through another path. Its task is RanToCompletion; the path is not visible.
- Whether other requests depend on `SH-1051` (their `After` = `SH-1051`). Not checked; if any exist, they are also blocked.
- The exact runtime version semantics of `TaskStateFlags` bits. Used from general knowledge.
- The arguments of `Main` (`args`) and the program's configured spool path. Not checked in Phase 1.
- The state of all `TaskCompletionSource` tasks other than the two above.

## Phase 2 — checked against source and data

Files read: `Dispatch/Dispatching/SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `Program.cs`, `Model/ShipmentRequest.cs`, `Stock/StockLedger.cs`, `Carriers/CarrierSlots.cs`, `Carriers/BookingClient.cs`, `Spool/SpoolReader.cs`; `program-output.txt`, `prompt.txt`; the `bin/Debug/net10.0/spool` folder (empty). Nothing was built or edited.

### Confirmed

- **Stuck point.** `ShipmentPipeline.ShipAsync` line 24 does `await sequencing.WhenBookedAsync(predecessor, ...)` before reserving stock. That is the `ShipAsync` state 0 seen in the dump, and `SH-1051` is the request it was given.
- **Case-sensitive key.** `SequencingGate._booked` is `new Dictionary<string, TaskCompletionSource>()` with no comparer, so keys are compared ordinally. The heap's `OrdinalComparer` for that dictionary matches this.
- **Lookup creates the lowercase entry.** `WhenBookedAsync` calls `Entry(shipmentId)`, which creates a TCS under whatever string it is given. So the waiter itself created the `"sh-1038"` entry, from `SH-1051`'s `After`. This matches the heap: the entry key is the same string object as `<After>`.
- **Predecessor completed under its own key.** `ShipAsync` line 35 calls `MarkBooked(request.Id)` only after a successful booking. `SH-1038` therefore set the `"SH-1038"` entry, which matches the heap's RanToCompletion-looking flags on that task (`0x7000440`, see below). Nothing ever calls `MarkBooked("sh-1038")`.
- **SH-1051 has no key of its own.** It never reached `MarkBooked`, because it is blocked on line 24. This explains the missing `SH-1051` key in the heap.
- **Nothing else blocks.** The heap has 59 completed `ShipAsync` machines and one pending. `CarrierSlots` releases its slot in `Slot.Dispose` (the heap's semaphores are back at 2/2), and every `StockLedger.ReserveAsync` completed. The 9 `TransientBookingException`s are the deliberate first-attempt refusals in `BookingClient.BookAsync` (`StableHash(Id) % 6 == 0`), and `ShipAsync` retries them. So the other requests all finished, and the progress line "50/60" is just the last printed multiple of `ProgressEvery = 10`.
- **Why the process never exits.** `Program.cs` awaits `Dispatcher.RunAsync`, which awaits `Task.WhenAll(workers)`. One worker is parked forever on the stuck request, so `WhenAll` never completes. There is no timeout and no check for unresolved `After` references.

### Contradicted or corrected

- **Phase 1 mislabelled the replenishment loop.** I wrote "Thread 0x7 (`ReplenishmentFeed.RunAsync`)". The dump does not give that loop an OS thread: it is a `Task.Delay` loop (`DelayPromiseWithCancellation`) whose thread is not identified. The conclusion (it is a background loop, not the cause) stands.
- **Phase 1's open question about who creates the `sh-1038` entry is answered.** It is `WhenBookedAsync`, not a separate registration step.
- **Phase 1's open question about `SH-1051`'s own key is answered.** It is absent because the request is still blocked before `MarkBooked`, not because the key was removed.

### Added from the source

- **Inconsistent id handling in the same program.** `CarrierSlots` uses `StringComparer.OrdinalIgnoreCase` for carrier names, while `SequencingGate` uses the default ordinal comparer for shipment ids. Same kind of string key, two different rules. The heap showed the carrier dictionary with `OrdinalIgnoreCaseComparer`, consistent with that.
- **A predecessor that never gets booked hangs silently.** `SequencingGate` accepts "either side may come first", so any `After` value, whether a typo, a missing shipment, or a different case, is accepted and waits forever. Nothing validates that `After` names a request in the batch.
- **No other dependents.** Only one `ShipAsync` is pending, so no other request is waiting on `SH-1051`.

### Could not check

- **Where the lowercase `sh-1038` came from.** The spool folder is empty, because `SpoolReader.Drain` deletes each file after reading, and the source does not change the case of any value. The dump proves the input contained `"sh-1038"` as `After` of `SH-1051` (inferred: nothing in the code produces it). So the lowercase spelling is in the input data, not in the code. Confirming it needs the original spool files.
- **`TaskStateFlags` bit meanings.** I used general knowledge (RanToCompletion `0x1000000`, WaitingForActivation `0x2000000`, Faulted `0x200000`, Canceled `0x400000`). The reading "pending = `0x2000440`, succeeded = `0x7000440`" is consistent with it, but I did not check it against this runtime build (10.0.14).

## Final answer

`SequencingGate` keys shipments by their raw id in a case-sensitive dictionary. Request `SH-1051` names `After = "sh-1038"` (lowercase), so it waits on a TaskCompletionSource that only `MarkBooked("SH-1038")` could complete, and nothing ever does. That one worker blocks forever and `Task.WhenAll` never returns, so the run stalls silently after 50/60 progress lines.

{% endraw %}
