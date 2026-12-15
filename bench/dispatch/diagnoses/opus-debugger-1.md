---
layout: default
title: "Opus 5.5, ClrVoyant, debugger first, run 1: diagnosis"
---
{% raw %}
# Dispatch (pid 24400) stops making progress: diagnosis

## Phase 1: debugger only (clrvoyant, attached to pid 24400, no source read)

All observations come from a single stop (`stopId` 1), taken with `pause` after `debug_attach(24400)`.
At the end I detached with `debug_stop(terminate=false)`, so the process keeps running.

### Summary

The process is not crashed and not spinning. It is waiting forever on an async wait that nothing will ever complete.
One shipment, `SH-1051`, declares that it must ship after its predecessor `"sh-1038"`, written in **lowercase**.
The sequencing gate stores its entries in a `Dictionary<string, TaskCompletionSource>` with an **ordinal (case-sensitive)** comparer.
Shipment `SH-1038` finished and completed its entry under the key `"SH-1038"`.
`SH-1051` looked up `"sh-1038"`, found no entry, created a new `TaskCompletionSource`, and awaits it.
Nobody will ever complete that one. The worker running `SH-1051` never returns, so `Task.WhenAll` over the workers never completes, and so `Main` never returns.

### Evidence

1. **Idle, not busy.** Two `debug_status` calls about 0.1 s apart both returned `cpuTimeMs: 437`, which is flat.
   The process is waiting, not looping. (A short sample; it would not rule out a very slow poll.)
2. **The main thread blocks on async Main.** In `get_callstack`, thread 27120 shows
   `Program.<Main>() → TaskAwaiter.HandleNonSuccessAndDebuggerNotification → Task.InternalWait → … → Monitor.Wait`.
   The thread-pool worker I sampled (1124) is idle in `WorkerThreadStart / GetQueuedCompletionStatus`.
   No thread runs application code.
3. **The await chain** (`get_async_graph`, status `WaitingForActivation`, 9 nodes):
   - `Program.<Main>$` (0x2764d9681f8) awaits `Dispatcher.RunAsync` (0x2764d9681a8),
   - which awaits a `Task+WhenAllPromise` (0x2764d98d7b0),
   - whose only pending child is one `Dispatcher.WorkAsync` (0x2764d9671e8),
   - which awaits `ShipmentPipeline.ShipAsync` (0x2764d986280),
   - which awaits a plain promise `Task` (0x2764d986240: `m_action = null`, `m_taskScheduler = null`, `m_stateFlags = 33555520` = 0x2000440, meaning WaitingForActivation and not completed).
   - Unrelated to the chain: `ReplenishmentFeed.RunAsync` (0x2764d9630d8) awaits a `DelayPromiseWithCancellation`. It is a periodic background loop with no continuation, so nothing waits on it.
   - `ChannelReader.ReadAllAsync` (0x2764d967198) is `notSuspended`.
   - Only one `WorkAsync` is still pending. `DispatchOptions.Workers = 4`, so the other three workers have finished (inferred: they are absent from the pending graph).
4. **What the stuck `ShipAsync` waits for.** I read its locals with `get_variables` on the Task reference:
   - `request.Id = "SH-1051"`, `Customer = "customer-32"`, `Carrier = "fastfreight"`
   - `request.After = "sh-1038"` (string at address 0x2764d949548)
   - local `predecessor = "sh-1038"` (the same address, 0x2764d949548), `retries = 0`.
5. **The sequencing gate's state.** The `ShipmentPipeline` field `<sequencing>P` holds a `SequencingGate`, which has `_lock` and `_booked`. `_booked` is a `Dictionary<string, TaskCompletionSource>` with:
   - `_count = 60`, `_comparer = NonRandomizedStringEqualityComparer+OrdinalComparer`, which is case-sensitive.
   - I enumerated all 60 entries. The keys are `SH-1001` … `SH-1060` **except `SH-1051`**, plus one key **`"sh-1038"`**. That key is the very same string object as `request.After` (0x2764d949548), so it was inserted by `SH-1051`'s wait.
   - The entry `"SH-1038"` holds a TCS whose `_task` (0x2764d982040) has `m_stateFlags = 117441600` (0x7000040): RanToCompletion, so it is done.
   - The entry `"sh-1038"` holds a TCS (0x2764d986228) whose `_task` is **0x2764d986240**. That is exactly the Task the stuck `ShipAsync` awaits, and it is not completed.
6. **Counters agree.** The `Dispatcher` fields read `_dispatched = 59`, `_lines = 115`, `_retries = 9`. The stuck worker's `WorkAsync` locals read `total = 60`, `dispatched = 48` (its own view), and `request` = the same `SH-1051` object (0x2764d949570).
   59 of 60 shipments are dispatched. Progress prints every 10 (`ProgressEvery = 10`), so the last line printed was 50/60. 60/60 can never be reached.

### Interpretation (inferred, not observed directly)

- A shipment is "booked" by completing the TCS under its own `Id`.
  A shipment with `After = X` waits on the TCS under key `X`, and creates that TCS if it is missing. This shape is inferred from the dictionary's content (keys inserted by waiters, `SH-1051` absent because it never completed), not read from code.
- The mismatch is purely in letter case: `"sh-1038"` vs `"SH-1038"`, under an ordinal comparer.
  Whether the bug lies in the data (a lowercase reference in the spool) or in the code (an ordinal comparer, or no normalisation of `After`) cannot be decided from the debugger alone.
- The wait has no timeout and no cancellation that fires, so the hang is permanent.

### What I could not see

- I did not see the source of `SequencingGate`, `ShipAsync` or `WorkAsync`, so the wait/complete protocol above is inferred.
- I did not see the spool file, so I don't know whether `"sh-1038"` is literally in the data or produced by some transformation.
- I did not check the `cancellationToken` values, so I don't know whether a cancellation source exists that could ever end the wait.
- I did not inspect the other thread-pool workers' stacks (1124 was idle; the async graph shows no other pending work).
- I did not inspect what `_retries = 9` refers to (stock or carrier retries). It looks unrelated to the hang.
- `get_output` was not used. Program output for an attached process may not be relayed, and the printed lines came from the task description.

## Phase 2: checked against source and data

### Confirmed

- **The gate protocol is what Phase 1 inferred.** `Dispatch/Dispatching/SequencingGate.cs`:
  - `_booked` is `new Dictionary<string, TaskCompletionSource>()` with no comparer, so the default ordinal comparer applies. Keys are case-sensitive.
  - `WhenBookedAsync(id)` and `MarkBooked(id)` both go through `Entry(id)`, which creates the TCS if the key is missing (`RunContinuationsAsynchronously`, matching the 0x40 bit in the flags).
  - A waiter on a misspelled id therefore creates an orphan entry, and nothing ever completes it.
- **The pipeline waits without a timeout.** `ShipmentPipeline.ShipAsync` (`Dispatch/Dispatching/ShipmentPipeline.cs:22-24`) does `await sequencing.WhenBookedAsync(predecessor, cancellationToken)` on the raw `request.After`, with no normalisation. Only after it has booked does it call `MarkBooked(request.Id)`. This explains why `SH-1051` is missing from the dictionary.
- **No cancellation can end the wait.** `Program.cs:27` calls `Dispatcher.RunAsync(requests)` without a token, so `cancellationToken` is `default` all the way down. The `stop` token only governs `ReplenishmentFeed`, and it is cancelled only *after* the dispatcher returns. This also confirms that the `ReplenishmentFeed` delay loop is a bystander.
- **The hang propagates as described.** `Dispatcher.RunAsync` does `await Task.WhenAll(workers)` (`Dispatcher.cs:28`), and progress is printed only when `dispatched % ProgressEvery == 0` (`Dispatcher.cs:40`). With 59 dispatched, the last line is 50/60.
- **Workers = 4 and ProgressEvery = 10** are set in `Program.cs:10`, as read from `DispatchOptions` in Phase 1.

### Added

- **The lowercase value comes from the input, not from the code.** `SpoolReader.Drain` deserialises each file with `System.Text.Json`. `PropertyNameCaseInsensitive = true` affects property *names* only, not values, and no code transforms `After`. So the spool file for `SH-1051` literally contained the value `"sh-1038"` for `after`.
- **The program has no defence against a bad reference.** It does not validate that `After` names an existing request in the batch. A reference to an id that is absent, or spelled differently, hangs forever in exactly the same way. Letter case is just the instance seen here.

### Could not check

- **The data itself.** There is no `data/` folder in this directory, and no `spool` folder was found. `SpoolReader` deletes every file it reads ("the spool is a hand-off, not an archive"), so the original JSON for `SH-1051` is gone. The claim that the file contained lowercase `sh-1038` rests on the heap value plus the absence of any transforming code, not on the file.

### Contradicted

- Nothing in Phase 1 was contradicted.

## Final answer

Shipment `SH-1051` arrived from the spool with `After = "sh-1038"` (lowercase). `SequencingGate` keys its `Dictionary<string, TaskCompletionSource>` with the default case-sensitive ordinal comparer and creates an entry on lookup, so the wait went to a fresh, orphaned `TaskCompletionSource` instead of the completed `"SH-1038"` entry. No timeout and no live cancellation token can end that await, so one worker never finishes, `Task.WhenAll` in `Dispatcher.RunAsync` never completes, and the program stalls at 59/60 (last printed line 50/60).

{% endraw %}
