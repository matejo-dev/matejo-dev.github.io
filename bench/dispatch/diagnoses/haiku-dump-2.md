---
layout: default
title: "Haiku 5.5, dotnet-dump, dump first, run 2: diagnosis"
---
{% raw %}
# Diagnosis of Dispatch (pid 24880) — stalled after 50/60

## Phase 1 — dump-only analysis (no source or data files opened)

Artifacts taken from the live process (not restarted or killed):

- `dump1.dmp` — `dotnet-dump collect -p 24880 --type Full`
- `dump2.dmp` — same, 20 seconds later

Commands run: `dotnet-dump analyze <dump> -c ...` with `clrthreads`, `clrstack -all`,
`clrstack -a` (after `setthread 0`), `dumpasync`, `threadpool`, `dumpheap -stat`, `dumpheap -type ...`,
`dumpobj`, `do`, `dumparray -details`, `gcroot`.

### What the process is doing

1. **Not CPU-bound, not crashed.** `threadpool` (dump2): `Workers Running: 0`, `Workers Idle: 2`, `CPU utilization: 4%`.
   The process is alive (`tasklist`, 34 MB working set).
2. **The main thread is blocked in a synchronous wait with no timeout.** `clrstack -a` on OS thread `0x978C`
   (managed thread 0, the main thread): `Program.<Main>(String[])` → `TaskAwaiter.HandleNonSuccessAndDebuggerNotification`
   → `Task.InternalWait(Int32 millisecondsTimeout = 0xffffffff, ...)` → `ManualResetEventSlim.Wait` → `Monitor.Wait`.
   So `Main` is waiting for a `Task` (`0x1dd65967fc0`) to complete, with an infinite timeout (-1).
3. **The work is an async chain that is parked.** `dumpasync` (dump2) shows:
   - `Program+<<Main>$>d__0` awaits `Dispatcher+<RunAsync>d__6` (heap object `0x1dd65967f70`, state 1).
   - `Dispatcher.RunAsync` awaits a `Task+WhenAllPromise` over four `Dispatcher+<WorkAsync>d__7` instances
     (`dumpheap -type Dispatcher+<WorkAsync>` → count 4).
   - One `WorkAsync` awaits `ShipmentPipeline+<ShipAsync>d__6` (heap `0x1dd65987c30`, `<>1__state = 0`).
   - `ShipAsync` awaits `Task 0x1dd65987cb8`, whose continuation is the `ShipAsync` state machine itself.
     The awaited task was still incomplete, since `ShipAsync` has not resumed.
   - The other three `WorkAsync` instances (heap objects `0x1dd65967220`, `0x1dd65967650`, `0x1dd65967018`) have no thread
     and no visible continuation beyond the parked state; I did not resolve their awaits.
4. **Everything is idle; nothing is running.** No managed thread is inside any `Dispatch.*` method. The only threads
   with managed frames besides the main thread are thread-pool workers in `WaitOneNoCheck`/`GetQueuedCompletionStatus`,
   and `ReplenishmentFeed.RunAsync` in a `Task.Delay` (`DelayPromiseWithCancellation`). None is related to a lock held.

### Which request is stuck, and on what

5. **The stuck request is `SH-1051`.** `dumpobj 01dd65987c30` (ShipAsync state machine) → `request` = `0x1dd65949310`.
   `dumpobj 0x1dd65949310` → `<Id>` = `0x1dd65948f80` = `"SH-1051"` (`do`).
6. **It waits on predecessor `"sh-1038"` (lowercase).** The same request's `<After>` field = `0x1dd659492e8`,
   which `do` prints as `"sh-1038"`. ShipAsync's `<predecessor>5__1` field holds the same string.
7. **That exact string is a key in the sequencing gate's dictionary.** `SequencingGate` (`0x1dd65966480`) has
   field `_booked` = `Dictionary<string, TaskCompletionSource>` (`0x1dd659664b8`, `_count = 60`).
   Its comparer is `NonRandomizedStringEqualityComparer+OrdinalComparer` (wrapped default, `do 0x1dd65801020`):
   **case-sensitive**. `gcroot 0x1dd659492e8` reports the root path
   `… SequencingGate → Dictionary → Dictionary+Entry[] (0x1dd659850d0) → System.String (0x1dd659492e8)`,
   i.e. the string object referenced by the **key** slot of the entries array.
8. **The keys I read are uppercase.** `do` on the first 10 entries of `Entry[]` (addresses from `dumparray -details`)
   gave `SH-1003, SH-1002, SH-1001, SH-1004, SH-1005, SH-1009, SH-1010, SH-1011, SH-1019, SH-1012`.
   None of these is `SH-1038` or `sh-1038`. I did **not** read the other 50 entries.

### Progress counters

9. `Dispatcher` (`0x1dd65966890`): `_dispatched = 59`, `_lines = 115`, `_retries = 9`. The console printed 50/60, which is
   consistent with counting one by one. `_dispatched = 59` against 60 requests read means exactly one request was still
   outstanding at dump time, and that is `SH-1051`.
10. **No progress in 20 s.** `dump1.dmp` shows the same `_dispatched = 59`, `_lines = 115`, `_retries = 9`, and the same
    object addresses (`0x1dd65966890`, `0x1dd659667b0`, `0x1dd65987c30`) as `dump2.dmp`.

### Working diagnosis (from the dump)

`SH-1051` is awaiting the completion of a `TaskCompletionSource` that is stored in `SequencingGate._booked` under the key
**`"sh-1038"`**. The gate keys completions by the exact, case-sensitive string. The only completion for the predecessor
I can see is an entry keyed `"SH-…"`. So the `"sh-1038"` entry is never completed, and `SH-1051` waits forever. The main
thread is parked on `Task.Wait()` (infinite) for the whole run, so the process hangs without an exception.

Note on the mechanism: this is a **logical deadlock**, not a lock deadlock. No monitor or lock is held by a stuck thread
(I did not find a `Monitor` owner in the dump). The stall is an await on a task that will never be completed.

### What I could not see in Phase 1

- Whether `sh-1038` was created by the gate itself on lookup-miss (get-or-create) or came from another code path.
  I did not verify the TCS value's state directly, only that the `ShipAsync` await has not resumed.
- The contents of the other 50 `_booked` entries, in particular whether `SH-1038` itself is present.
- Where `sh-1038` comes from: the input data, a parser, or the request construction. Not inspected in Phase 1.
- The `BookingClient+<BookAsync>` state machines (68 on the heap) and whether any carrier call is still in flight.
  Their states were not read.
- The `_retries = 9` semantics.
- The three other `WorkAsync` awaits (only their presence is confirmed).
- Whether the process has any other stuck `ShipAsync` (dumpasync showed one chain only).

## Phase 2 — source and data check

Files read: `Dispatch/Dispatching/SequencingGate.cs`, `ShipmentPipeline.cs`, `Dispatcher.cs`, `Spool/SpoolReader.cs`,
`Model/ShipmentRequest.cs`, `Carriers/BookingClient.cs`, `Program.cs`, `program-output.txt`.
Searched `*.cs` for `ToLower|ToUpper|IgnoreCase|StringComparer|Normalize|Trim`.
Data: no `data/` folder exists in this run folder, and no `spool/` folder exists under `Dispatch/bin/Debug/net10.0/`.
The spool reader deletes each file after reading it (`SpoolReader.cs:22`), so the original request files are gone.

### Confirmed

- **The wait is get-or-create, with no existence check.** `SequencingGate.cs:28-36`: `Entry(shipmentId)` inserts a new
  `TaskCompletionSource` for any id it has not seen. `WhenBookedAsync` (`:12-18`) calls it with the predecessor id, so a
  waiter for `"sh-1038"` creates the entry `"sh-1038"`. This matches the dump: `"sh-1038"` is a key in `_booked`, held
  from `Entry[]` (`gcroot`, Phase 1 item 7).
- **Completion is keyed by the booked request's exact `Id`.** `MarkBooked(request.Id)` (`ShipmentPipeline.cs:35`) calls
  `TrySetResult` on `Entry(request.Id)`. Only a booking whose `Id` is exactly `"sh-1038"` can complete that waiter.
  The keys I read in the dump are all uppercase `SH-10xx` (Phase 1 item 8), so this points to a case mismatch.
- **Case sensitivity is the default.** `_booked` is `new()`, which is `EqualityComparer<string>.Default`, ordinal and
  case-sensitive. The dump shows `OrdinalComparer` (Phase 1 item 7), which agrees.
- **The stuck await is the first one in `ShipAsync`.** `ShipmentPipeline.cs:22-25` is the `WhenBookedAsync` await.
  The state machine's `<>1__state = 0` (Phase 1 item 3) fits suspension at that first await, which is before
  `stock.ReserveAsync` (`:27`), `carriers.AcquireAsync` (`:30`) and `BookAsync` (`:32`). So `SH-1051` holds no stock and
  no carrier slot while it waits. My mapping of `<>1__state` to a source line is inferred from the compiler's numbering.
- **Exactly one request is outstanding.** `Dispatcher.cs:39` increments `_dispatched` once per completed `ShipAsync`.
  `_dispatched = 59` out of 60 read (Phase 1 item 9) means one request is still in `ShipAsync`. That is `SH-1051`.
- **Retry count reconciles with the heap.** `Dispatcher._retries` is the sum of `ShipAsync`'s retry counts. Each retry
  is one extra `BookingClient.BookAsync` call (`ShipmentPipeline.cs:45`), and each call allocates one
  `BookAsync` state machine. The dump has 68 `BookingClient+<BookAsync>d__0` objects (`dumpheap -type BookingClient`).
  59 completed requests plus 9 retries gives 68, which matches (`BookingClient.cs:16` makes the first attempt fail
  for `hash % 6 == 0`).
- **Main is blocked on the whole run.** `Program.cs:27` awaits `Dispatcher.RunAsync(requests)` with no cancellation
  token, and `Dispatcher.RunAsync` defaults to `CancellationToken.None` (`Dispatcher.cs:15`). Nothing times out. The
  `Program.<Main>` frame with `TaskAwaiter.HandleNonSuccessAndDebuggerNotification` in Phase 1 is the top-level
  `await` wrapper for this line.
- **There is no lock deadlock.** `WhenBookedAsync` returns the task after leaving `lock (_lock)` (`:14-17`). The stuck
  thread holds no monitor, which fits the Phase 1 claim.
- **The 60 entries reconcile with 59 + 1.** Each `MarkBooked` adds one entry for a completed request, which gives 59
  uppercase entries. The one extra entry is the placeholder `"sh-1038"`. This is inferred from the counts, not read
  from the entries (Phase 1 did not read the other 50).

### Contradicted

- Nothing in Phase 1 is contradicted by the source. Two Phase 1 items were guesses and are now partly settled: the
  placeholder mechanism (confirmed by `Entry`) and the `BookAsync` count (confirmed by the retry arithmetic).

### Added by the source

- **Where the lowercase id can come from, in the code.** `SpoolReader.cs:12` sets `PropertyNameCaseInsensitive = true`.
  That option only affects property names. String values, including `"After"`, pass through unchanged. So a lowercase
  `After` value in the JSON reaches the gate as-is. Nothing in the code lowercases or normalises ids.
- **The design lets a bad reference hang silently.** A predecessor id that is never booked, whether misspelled, in the
  wrong case, or absent from the spool, never fails. The gate creates a waiter, nothing checks that the predecessor
  exists, and no timeout or cancellation is used. The symptom is exactly a stall after the last progress line.
- **Unrelated to the stall but worth knowing.** `CarrierSlots.cs:8` uses `StringComparer.OrdinalIgnoreCase`, and it is
  keyed by carrier name, not shipment id. The gate uses case-sensitive keys for shipment ids. So the two classes of
  key follow different rules. That is a design choice, not the cause here.

### Not confirmed

- Whether `SH-1038` exists in the spool, and whether a booking for it completed. The spool files are deleted, so
  this cannot be checked from disk. The dump shows 59 uppercase keys, but I did not read the other 50 entries.
- Where the lowercase `"sh-1038"` came from: the order system that wrote the file, or a manual edit. Nothing in this
  folder shows it.
- Whether a carrier slot could leak under some other failure. The 59 completed requests show the `using` release
  works on the normal path. I did not look at the exception paths.

## Final answer

Shipment `SH-1051` declares `After = "sh-1038"`, but the gate keys completions by the exact, case-sensitive id, and no booking will ever complete the lowercase key, so `SH-1051` waits forever. `SequencingGate.WhenBookedAsync` creates a waiter for any predecessor string without checking that it exists, and nothing applies a timeout, so `Dispatcher.RunAsync` and `Program.Main` hang with no exception. The origin of the lowercase reference could not be checked, because the spool files are deleted after they are read.

{% endraw %}
