---
layout: default
title: "Haiku 5.5, dotnet-dump, dump first, run 3: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 28216) stopped at 50/60

## Phase 1: from the memory dump only

No source (`.cs`, `.csproj`) or data (`data/`) file was opened in this phase.

Dump taken with `dotnet-dump collect -p 28216 --type Full -o dispatch-1.dmp` (the process was not stopped or killed). All analysis below was run with `dotnet-dump analyze dispatch-1.dmp -c ... -c exit`. Runtime: .NET 10.0.14 (from the module paths in the dump).

### What the dump shows

1. **The process is alive and idle, not spinning or deadlocked on a monitor.**
   - `tasklist` (run before the dump): `Dispatch.exe`, PID 28216, present.
   - `threads`: 11 managed threads. Every thread except the main one is parked: finalizer, timer thread, and thread-pool workers in `WorkerThreadStart` / `GetQueuedCompletionStatus`.
   - `threadpool`: "Workers Running: 0", "Workers Idle: 6", "CPU utilization: 14%".
   - `syncblk`: 4 sync blocks, none with a monitor owner.

2. **The main thread (OS 0x3520, managed thread 0) is waiting for the dispatch work to finish.**
   - `clrstack -a` on thread 0: `Program.<Main>(String[])` calls `TaskAwaiter.HandleNonSuccessAndDebuggerNotification`, which blocks in `Task.SpinThenBlockingWait` (`Monitor.Wait`).
   - Its state machine (`Program+<<Main>$>d__0`, `<>1__state` = 0) holds `<replenishment>5__6` (a background `Task`) and `<requests>5__4`.

3. **The async await chain (`dumpasync`):**
   `Program.<Main>` → `Dispatcher.<RunAsync>d__6` (state 1, suspended on `Task.WhenAll`) → `Task+WhenAllPromise` with `_remainingToComplete` = **1** → `Dispatcher.<WorkAsync>d__7` (state 0) → `ShipmentPipeline.<ShipAsync>d__6` (state 0) → awaiting a plain `Task` (`0x…57a5d8`, `m_stateFlags` = 0x2000440, i.e. not completed) that is the continuation source for that `ShipAsync`.
   - So exactly one of the dispatch workers is still running; it is blocked in `ShipAsync`.

4. **The request being shipped and what it waits for:**
   - `ShipAsync` field `request` (object `0x…549350`): `Id` = `SH-1051`, `After` = `sh-1038`. Read with `dumpobj` and `do` on the string objects.
   - `ShipAsync` field `predecessor` (`<predecessor>5__1`) = `sh-1038`.

5. **The task it waits on belongs to `SequencingGate`:**
   - `gcroot 0x…57a5d8`: root path is `Program.<Main>` → `Dispatcher` → `ShipmentPipeline` → `SequencingGate` (`0x…5664e0`) → `Dictionary<String, TaskCompletionSource>` (`0x…566518`) → `Entry[]` (`0x…587048`) → TCS `0x…57a5c0` → Task `0x…57a5d8`.
   - Dictionary `_count` = 60. The entry for key `0x…549328` (string value `sh-1038`) holds TCS `0x…57a5c0`, the awaited one, and is pending.

6. **The predecessor `SH-1038` was booked and completed, but under a different key:**
   - The Dictionary's comparer is `System.Collections.Generic.NonRandomizedStringEqualityComparer+OrdinalComparer` (`dumpobj` on `_comparer` `0x…401020`), which is **case-sensitive**.
   - Entry with key object `0x…529990` (string `SH-1038`, the `Id` of one request) holds TCS `0x…581cf0`. Its task `0x…581d08` has `m_stateFlags` = `0x7000440`, which has the bit `0x1000000` set. The stuck wait's task (`0x2000440`) does not. I believe `0x1000000` is the RanToCompletion flag, but I have not checked that against SOS, so treat it as unverified.
   - So: the gate holds two different entries, `SH-1038` (completed) and `sh-1038` (pending). The waiter asks for `sh-1038`; the booker stored `SH-1038`. Ordinal comparison never matches them, so the wait never completes.

7. **Counting the requests in the heap:**
   - `dumpheap -type Dispatch.Model.ShipmentRequest -stat`: 60 live objects.
   - Their `Id`s are `SH-1001` … `SH-1060` (all uppercase; read with `do` on each `Id` string). `SH-1051` is the stuck one. 59 requests are booked and completed.
   - `Dispatcher._dispatched` = 59; `Dispatcher._lines` = 115; `Dispatcher._retries` = 9.
   - Booked-dictionary count 60 = 59 booked `SH-…` entries + 1 pending `sh-1038` waiter entry. This matches the count of requests dispatched.

8. **Channel state (`BoundedChannel<ShipmentRequest>`):**
   - `_doneWriting` is non-null (an `Exception` object, HResult `-2146233088`, message string `0x…2489c9d0`). The writer has completed.
   - `_items` deque `_size` = 0. Nothing is left to read from the channel.
   - So the reader side is not the blocker: the 60 requests were written, and 59 were read and dispatched.

9. **Printed output is consistent with 59 dispatched:** the progress line is printed every 10, and the last print was "dispatched 50/60". Nothing after 50 is printed, which fits 59 done with `SH-1051` never finishing (it is not the 60th print).

10. **Other background work:** `ReplenishmentFeed.<RunAsync>d__4` is alive in `Task.Delay` (`DelayPromiseWithCancellation`). The `StockLedger._replenished` TCS is pending. Nothing in the chain above waits on it. It is not what `ShipAsync` is blocked on.

### Working diagnosis

Request `SH-1051` has `After = "sh-1038"` (lowercase). Its predecessor `SH-1038` was dispatched and booked under the id `"SH-1038"` (uppercase). `SequencingGate` keys its booking dictionary with an ordinal, case-sensitive comparer. `SH-1051`'s wait on `"sh-1038"` therefore finds no matching key that will ever be completed. It creates a new pending TCS under the lowercase key and blocks forever. The other 58 dispatch workers have finished; the one remaining worker is stuck in `ShipAsync`, so `WhenAll` never completes and the program prints nothing more.

### What I could not see from the dump

- **Why the spool has `sh-1038` in lowercase and `SH-1038` in uppercase.** Whether the case difference comes from the input data, from a parser, or from the code that builds `After`. The dump only shows the strings, not where they came from.
- **Whether the dictionary's entry for `sh-1038` was created by the waiter (`GetOrAdd`-like), or inserted by the `SequencingGate` on a lookup.** The dump shows the key object and the value, not the method that inserted it.
- **Whether other requests have `After` values with the same mismatch.** Only `SH-1051` has an `After` string that is not null: I checked the `After` field of all 60 `ShipmentRequest` objects, and the only non-null value is `sh-1038` on the object at `0x…549350`. The 59 others have `After` = null.
- **The meaning of `m_stateFlags` bit 0x1000000** (believed RanToCompletion, unverified).
- **Whether the worker's `<dispatched>` local (47, in `WorkAsync`) reconciles with `Dispatcher._dispatched` (59).** The `WorkAsync` value is a hoisted local of the one remaining worker; it may count only that worker's share. I have not verified that.
- **Whether the stuck-worker count is 1 by design or by accident**: `_remainingToComplete` = 1 shows that only one worker is still running, but I cannot see the other workers' code paths from the dump.
- **Any runtime error that was logged.** The process prints to the console only; no exception is held by a live thread (the `Exception` object above belongs to the channel's completion, not to a faulted task).

## Phase 2: checked against the source

Read: `Dispatch/Dispatching/SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `DispatchOptions.cs`, `Dispatch/Spool/SpoolReader.cs`, `Dispatch/Model/ShipmentRequest.cs`, `Dispatch/Program.cs`, and the run's `program-output.txt` and `prompt.txt`. Grepped all `*.cs` for `After`, `WhenBookedAsync`, `MarkBooked`, case-conversion, `IgnoreCase` and `Timeout`. Not read: `Carriers/BookingClient.cs`, `Stock/*`, `Dispatch.csproj`. No spool or data file exists in this folder (see "Could not verify").

### Confirmed

1. **The two sides use the raw strings.** `ShipmentPipeline.ShipAsync` waits on `request.After` unchanged (`ShipmentPipeline.cs:22-24`) and books under `request.Id` unchanged (`ShipmentPipeline.cs:35`). The grep found no case conversion of either value anywhere in the program.
2. **The gate's dictionary is case-sensitive.** `SequencingGate.cs:10` declares `Dictionary<string, TaskCompletionSource>` with no comparer. The dump's comparer, `NonRandomizedStringEqualityComparer+OrdinalComparer`, is the default string comparer, so `"SH-1038"` and `"sh-1038"` are different keys.
3. **The waiter created the pending entry.** `Entry()` (`SequencingGate.cs:28-36`) creates the entry for whichever side asks first. The dump's pending entry has as key the `After` string object (`0x…549328`), and the completed entry has as key the `Id` string object (`0x…529990`). That matches the code path in which `WhenBookedAsync("sh-1038")` ran before any `MarkBooked`, and it is the most direct link between dump and code.
4. **Count and progress line match.** `_booked` count 60 = 59 `MarkBooked` entries + 1 waiter entry. `_dispatched` = 59, because `Dispatcher.cs:39` increments only after `ShipAsync` returns. The progress line prints only when `dispatched % ProgressEvery == 0` (`Dispatcher.cs:40`, `ProgressEvery = 10` from `Program.cs:10`), so 51–59 print nothing and 60 never comes. The last line is `50/60`.
5. **The `<dispatched>` local is not a contradiction.** `WorkAsync` assigns `dispatched` after `ShipAsync` returns (`Dispatcher.cs:36-39`). The hoisted local in the suspended worker, 47, is the value that worker last wrote before it dequeued `SH-1051`. The other 12 were booked by the other workers. I had flagged this as unreconciled in Phase 1; it is now explained.
6. **Three workers exited normally.** `Workers = 4` (`Program.cs:10`). `queue.Writer.Complete()` (`Dispatcher.cs:26`) ends the other workers' `await foreach`, so only one worker is left: `_remainingToComplete` = 1 is consistent.
7. **Channel state matches.** All 60 writes happen before `Complete()`, and the reader has drained the queue, so `_doneWriting` non-null and `_size` = 0 are as expected.

### Contradicted: an error in Phase 1

Phase 1 ("What I could not see") says that only `SH-1051` has a non-null `After`, and that the other 59 have `After` = null. **That is wrong.** Re-dumping the `After` fields showed seven non-null values: `SH-1051` → `sh-1038`, plus six uppercase values (`SH-1004`, `SH-1019`, `SH-1021`, `SH-1026`, `SH-1041`, `SH-1053`). Those six predecessors were booked under the same key, so their waiters completed and did not hang. I did not map each of these six `After` values to its owning request's `Id`. The Phase 1 claim should be read as corrected by this paragraph. Phase 1 itself is not edited.

### Added by the source

- **Nothing validates `After`.** `SpoolReader.cs:19-21` checks only for null. `PropertyNameCaseInsensitive = true` (`SpoolReader.cs:12`) applies to JSON property names, not to values, so a lowercase `After` passes through untouched. No code checks that `After` names an `Id` in the batch.
- **Nothing times the wait.** `RunAsync` is called without a token (`Program.cs:27`), and `WhenBookedAsync` passes the default token into `Task.WaitAsync` (`SequencingGate.cs:16`). Nothing cancels the wait, so the hang produces no exception and no log line. That is why the console just stops.
- **The codebase already has a convention that the gate breaks.** `CarrierSlots.cs:8` keys its dictionary with `StringComparer.OrdinalIgnoreCase`. The gate uses the default comparer, so it is the odd one out in this program.

### Could not verify

- **The spool file for `SH-1051`, and the text of its `After` as written.** `SpoolReader.Drain` deletes every file after reading it (`SpoolReader.cs:22`), and the run folder has no `spool/` or `data/` directory (Glob: no match). So I cannot tell whether `sh-1038` came from the order system's file or from another writer. From the code, the program never changes the case of `After`, so the lowercase must already be in the file. That last step is inferred from reading all `After` uses, not observed.
- **Whether the mixed case is intended.** Nothing in the folder documents a case rule for ids. All `Id`s are uppercase `SH-`, so the lowercase `After` looks like a data error, but I have not seen the producer.
- **`Carriers/BookingClient.cs` and `Stock/*`** were not read. The grep found no `After`, `MarkBooked` or `WhenBooked` in them.
- **Behaviour under a fix** was not run: I did not rebuild or run the program, per the rules.

### What I would change (not implemented)

Both defects are independent of this data, so fix both. (a) Make the key comparison explicit and consistent with `CarrierSlots`: `new(StringComparer.OrdinalIgnoreCase)` on `SequencingGate._booked`. That fixes this run. (b) Normalise ids once at the spool boundary (`SpoolReader` or the `ShipmentRequest` construction), so the rest of the code never sees two spellings. (c) Fail fast when a non-null `After` names no request in the batch, and bound `WhenBookedAsync` with a timeout, so a bad predecessor produces an error instead of a silent stall. Fix (a) is the smallest change; (b) and (c) are the structural ones.

## Final answer

Dispatch stops because shipment `SH-1051` declares `After = "sh-1038"` (lowercase), while its predecessor is booked as `SH-1038`. `SequencingGate` keys its booking dictionary with the default case-sensitive comparer and nothing normalises ids, so the wait on `sh-1038` never completes and the one worker holding `SH-1051` blocks forever. There is no timeout and no check that `After` names a request in the batch, so the hang is silent.

{% endraw %}
