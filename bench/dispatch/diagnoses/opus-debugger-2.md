---
layout: default
title: "Opus 5.5, ClrVoyant, debugger first, run 2: diagnosis"
---
{% raw %}
# Dispatch (pid 15004) hang — diagnosis

## Phase 1 — debugger only (no source or data read)

All observations come from one pause: stopId 1, clrvoyant session s1 (attached, not launched).

### It waits; it does not spin
- `debug_status` called twice, about 1 s apart: `cpuTimeMs` was 375 both times, so the process does no work. It is blocked waiting.

### Who waits on what
- Main thread 39020: `Program.<Main>` → `TaskAwaiter.HandleNonSuccessAndDebuggerNotification` → `Task.InternalWait` → `ManualResetEventSlim.Wait` → `Monitor.Wait`. The synchronous entry point is blocked on the async Main task.
- All 5 thread-pool workers sit idle in `LowLevelLifoSemaphore.WaitForSignal`. No managed code is running.
- `get_async_graph(status=WaitingForActivation)` returns 9 nodes. The pending chain is:
  `Main` (0x167ac167868) ← awaits `Dispatcher.RunAsync` (0x167ac167818) ← awaits `WhenAllPromise` (0x167ac18a8e0) ← continuation of `Dispatcher.WorkAsync` (0x167ac166ee0) ← awaits `ShipmentPipeline.ShipAsync` (0x167ac18b150) ← awaits a plain `Task` (0x167ac18b110).
- `WhenAllPromise._remainingToComplete = 1`. `RunAsync.workers` is a `Task[4]`, so 3 workers have finished and 1 is stuck.
- The leaf Task 0x167ac18b110 has `m_action = null` and `m_taskScheduler = null`. This is the shape of a promise-style Task, as made by a `TaskCompletionSource`. `m_stateFlags = 33555520` (0x2000440), which has no completion bit set: it is still pending. Its only continuation is the `ShipAsync` box.
- Also pending: `ReplenishmentFeed.RunAsync` (0x167ac162740), which awaits a `DelayPromiseWithCancellation`. This looks like a periodic background loop. Nothing in the main chain waits on it.

### The stuck shipment
- `ShipAsync` state machine (var ref 30):
  - `request.Id = "SH-1051"` (customer-32, carrier fastfreight)
  - `request.After = "sh-1038"`
  - hoisted local `predecessor = "sh-1038"`, `retries = 0`
- The same `WorkAsync` state machine shows `total = 60` and local `dispatched = 47`. The `Dispatcher` fields show `_dispatched = 59`, `_lines = 115` and `_retries = 9`. So 59 of 60 shipments are done, and the one left is SH-1051. The console stopped at "50/60" because the next progress line would be printed at 60.

### The sequencing gate
- `ShipmentPipeline.<sequencing>P` is a `SequencingGate` with a `_booked: Dictionary<string, TaskCompletionSource>`.
- `_booked._comparer` is `NonRandomizedStringEqualityComparer+OrdinalComparer`, so key lookup is **ordinal and case-sensitive**.
- `_booked._count = 60`, `_version = 60`, `_freeCount = 0`. That means 60 insertions and no removals.
- The entries I read all have upper-case keys, for example `SH-1031`, `SH-1036`, `SH-1038`, `SH-1040`, `SH-1046`, `SH-1048`, `SH-1053`, `SH-1054`, `SH-1057` and `SH-1060`.
- Entry `"SH-1038"`: its TCS `_task` is at 0x167ac183b28, with `m_stateFlags = 117441600` (0x7000440). The RanToCompletion bit 0x1000000 is set. **The predecessor upper-case SH-1038 was booked and its gate was signalled.**
- The Task that SH-1051 awaits (0x167ac18b110) is **not** SH-1038's Task (0x167ac183b28), and it is still pending.

### Diagnosis (inferred from the above)
SH-1051 declares its predecessor as `"sh-1038"`, in lower case. The gate keys bookings by the upper-case id `"SH-1038"` and compares keys with a case-sensitive ordinal comparer. The lookup for `"sh-1038"` therefore misses the completed SH-1038 entry. SH-1051 ends up awaiting a different promise that nothing will ever complete, because no shipment with id `"sh-1038"` exists to complete it. Its worker never finishes, `Task.WhenAll` over the 4 workers never completes, and `Main` blocks forever. There is no timeout. The cancellation token did not fire, and the program is a quiet hang (0 CPU), not a crash.

### What I could not see
- **The code path in the gate.** I did not see whether the gate creates the waiter's TCS on a miss without storing it, or stores it in some other place. The dictionary has exactly 60 insertions, and every key I read is upper case. That suggests no `"sh-1038"` key was ever added. I read only 16 of the 60 entries, so I cannot rule out one lower-case key among the others.
- **What holds the Task 0x167ac18b110.** The tools gave me no way to find which object references it, so the link between it and "the gate's promise for sh-1038" is an inference.
- **Where the lower-case id comes from**, whether from the spool data or from a transformation in code. I also could not see whether other requests had mixed-case `After` values that happened to work.
- **Why 9 retries happened** (`_retries = 9`), and whether `ReplenishmentFeed` or the stock and carrier components play any part. Nothing in the pending chain points to them.
- I did not evaluate any expression. All values were read with `get_variables` and the async graph.

## Phase 2 — checked against source and data

Files read: `Dispatching/SequencingGate.cs`, `Dispatching/ShipmentPipeline.cs`, `Dispatching/Dispatcher.cs`, `Spool/SpoolReader.cs`, `Model/ShipmentRequest.cs` and `Program.cs`. I did not read the stock and carrier components, because the pending chain never reached them.

### Confirmed
- `SequencingGate._booked` is `new Dictionary<string, TaskCompletionSource>()`, with no comparer (`SequencingGate.cs:10`). That makes it the default ordinal, case-sensitive comparer, which matches the `OrdinalComparer` I saw.
- `ShipAsync` awaits `sequencing.WhenBookedAsync(request.After)` with the raw `After` string (`ShipmentPipeline.cs:22-24`). A booking calls `MarkBooked(request.Id)` with the raw `Id` (`:35`). Nothing normalizes either string. SH-1051's `After = "sh-1038"` and SH-1038's `Id = "SH-1038"` are therefore two different keys.
- `Dispatcher.RunAsync` waits on `Task.WhenAll(workers)` with 4 workers (`Dispatcher.cs:28`, `Program.cs:10`). Progress is printed every 10 shipments, so with 59 of 60 done the last line is "50/60".
- No timeout exists. `Program.cs:27` calls `RunAsync(requests)` with no token, so the `cancellationToken` passed to `WhenBookedAsync` is `default` and cannot fire.

### Contradicted / corrected
- In Phase 1 I leaned toward "no `sh-1038` key was ever added". The source shows the opposite. `Entry()` (`SequencingGate.cs:28-36`) creates **and stores** a new TCS on a miss, because a waiter is allowed to register before the booking. The dictionary therefore holds a lower-case `"sh-1038"` entry, and Task 0x167ac18b110 is that entry's Task. The count now adds up: 59 booked ids (every shipment except SH-1051) plus `"sh-1038"` gives `_count = 60`. I only read 16 of the 60 entries, which is why I never saw that key. The mechanism is the same as in Phase 1, only the bookkeeping detail changes. The waiter's promise sits in the gate under a key that no shipment will ever book.

### Added
- The design is the reason this fails silently rather than loudly. Because "either side may come first", an unknown predecessor id cannot be told apart from one that has not been booked yet. A typo, a wrong case, or a predecessor missing from the batch all wait forever.
- The data could not be checked. `SpoolReader.Drain` deletes every spool file once read (`SpoolReader.cs:22`), and no `spool/` or `data/` directory exists any more under this folder. I could not confirm from the files that the spool really contained `"after": "sh-1038"` against `"id": "SH-1038"`, but the deserialized object in memory shows exactly that. `PropertyNameCaseInsensitive = true` affects JSON property names only, not values.
- Even if the dispatch had finished, `Program.cs:28-29` cancels and awaits `ReplenishmentFeed`. That is unrelated to the hang: the feed was only waiting in a cancellable `Task.Delay`.

## Final answer
Shipment SH-1051 declares its predecessor as `"sh-1038"` in lower case, while the predecessor books itself under `"SH-1038"`. `SequencingGate` keys its dictionary with the default case-sensitive ordinal comparer, so SH-1051 waits on a separate promise for `"sh-1038"` that no booking ever completes. That last worker never finishes, so `Task.WhenAll` in `Dispatcher.RunAsync` and therefore `Main` wait forever, with no timeout or cancellation to end the wait.

{% endraw %}
