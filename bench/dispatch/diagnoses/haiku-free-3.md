---
layout: default
title: "Haiku 5.5, ClrVoyant and code, any order, run 3: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 25532) stops at "dispatched 50/60"

## Summary

The program is not stuck on the stock, the carrier slots or the booking retries. One shipment, `SH-1051`, is waiting forever in `ShipmentPipeline.ShipAsync` for its predecessor `sh-1038`. The cause is a case mismatch: the gate that tracks booked shipments uses a case-sensitive key, the predecessor is named `sh-1038` in the request, and the booked shipment is `SH-1038`. The other 59 shipments were booked. The progress line only prints at multiples of 10, so the 59/60 state is never printed.

## What the program does (source, read with the Read tool)

- `Dispatch/Program.cs:10` sets `ProgressEvery = 10`, `Workers = 4`.
- `Dispatch/Program.cs:21-22` drains the spool and prints `read 60 shipment requests from the spool`.
- `Dispatch/Program.cs:27-31`: `Dispatcher.RunAsync` runs the work, and the final `dispatched N shipments` line is printed only after it returns. That line was never printed.
- `Dispatch/Dispatching/Dispatcher.cs:17`: bounded channel of capacity `Workers * 2 = 8`.
- `Dispatch/Dispatching/Dispatcher.cs:22-26`: writes all requests, then `queue.Writer.Complete()`.
- `Dispatch/Dispatching/Dispatcher.cs:39-43`: increments `_dispatched` after each `ShipAsync`, and prints only when `dispatched % ProgressEvery == 0`. So 51..59 are counted but never printed.
- `Dispatch/Dispatching/ShipmentPipeline.cs:22-25`: if `request.After` is set, `await sequencing.WhenBookedAsync(predecessor, ...)`.
- `Dispatch/Dispatching/ShipmentPipeline.cs:35`: `sequencing.MarkBooked(request.Id)`.
- `Dispatch/Dispatching/SequencingGate.cs:10`: `Dictionary<string, TaskCompletionSource>` with the default (case-sensitive, ordinal) comparer.
- `Dispatch/Dispatching/SequencingGate.cs:16`: `WhenBookedAsync` returns `Entry(shipmentId).Task.WaitAsync(cancellationToken)`.
- `Dispatch/Dispatching/SequencingGate.cs:24`: `MarkBooked` calls `Entry(shipmentId).TrySetResult()`.
- `Dispatch/Dispatching/SequencingGate.cs:28-36`: `Entry` creates a missing key. Nothing checks that the predecessor exists or was ever marked.
- `Dispatch/Model/ShipmentRequest.cs:16`: `string? After`, with no normalisation.
- `Dispatch/Spool/SpoolReader.cs:17-22`: files are read in ordinal filename order and deleted after reading.

## Evidence from the live process (ClrVoyant, session s1)

1. `debug_attach(25532)` → `Running`. `debug_status` → `cpuTimeMs 437` (one reading only; I did not take a second reading, so I draw no CPU-based conclusion).
2. `get_output` → empty text, `state Running`. The process printed nothing to stdout/stderr through the debugger.
3. `pause` → `stop { reason: pause, threadId: 6024, stopId: 1 }`. Everything below is from stop 1.
4. `list_tasks` → 859 tasks total. Filtering on `WaitingForActivation` gives 11. The suspended `ShipAsync` is `0x183fe189a10` (variablesReference 104). It awaits `0x183fe1899d0`, a `Task` in `WaitingForActivation` whose continuation is that `ShipAsync`.
5. `get_async_callstack(0x183fe189a10)`: `ShipAsync` → `WorkAsync` (`0x183fe167650`, the only worker not completed) → `WhenAllPromise` → `Dispatcher.RunAsync` → `Program.Main`. The chain ends at `notATask`.
6. `get_variables(104)` on that `ShipAsync`: `request` = `0x183fe149310`, `predecessor = "sh-1038"`, `retries = 0`.
7. `get_variables(161)` on that request: `Id = "SH-1051"`, `Carrier = "fastfreight"`, `After = "sh-1038"`. Id is uppercase, After is lowercase.
8. `get_variables(164)` on the `Dispatcher`: `_dispatched = 59`, `_lines = 115`, `_retries = 9`. So 59 of 60 shipments were booked. The 60th is `SH-1051`, which is the only pending `ShipAsync`.
9. `get_variables(171)` → `SequencingGate._booked`, `get_variables(174)` → `_count = 60`.
10. Walking the 89 `_entries` of `_booked` (variablesReference 179, entries 186–274): 59 keys are `SH-1001`…`SH-1060` without `SH-1051`, and one key is `sh-1038` (lowercase). There is no `SH-1051` key and no lowercase `SH-1038` key.
11. `get_variables(315)` on the `SH-1038` (uppercase) entry → `_task 0x183fe181858`, `get_task` → `RanToCompletion`. `SH-1038` was booked.
12. `get_variables(328)` on the `sh-1038` (lowercase) entry → `_task 0x183fe1899d0`, `get_task` → `WaitingForActivation`, continuation `ShipAsync`. This is the task `SH-1051` is waiting on. Nothing will ever complete it, because `MarkBooked` is only called with `request.Id`, which is `SH-1038`.
13. `get_task(0x183fe19f638)`: the `_replenished` signal of `StockLedger` (`get_variables(176)`), `WaitingForActivation` with no continuation. No `ReserveAsync` is waiting on it, so stock is not blocking.
14. The other `WorkAsync` tasks (`0x183fe166f98`, `0x183fe167220`, `0x183fe167438`) and their `ReadAllAsync` enumerators are `RanToCompletion`. `ReplenishmentFeed.RunAsync` is waiting on its delay, as designed. No `CarrierSlots.AcquireAsync` or `StockLedger.ReserveAsync` is suspended.

## Conclusion (inferred from items 6–12)

`SH-1051` (`After = "sh-1038"`) waits on the gate entry keyed `"sh-1038"`. The shipment that is actually booked is keyed `"SH-1038"` (item 11). `SequencingGate` (line 10) compares keys case-sensitively, so the two never meet. The waiter therefore waits forever, and the worker it occupies is never freed. Because the other three workers finished their queue and the bounded channel was completed (`Dispatcher.cs:26`), the process is idle, not busy: the program hangs with no exception and no further output.

## What I could not see

- **The spool content.** `SpoolReader.Drain` deletes each file after reading, and `bin\Debug\net10.0\spool` is empty (`Glob` → no files). I cannot confirm whether the order system wrote `"After": "sh-1038"` with a lowercase `sh-`, or whether the `Id` casing is different at source. The mismatch is shown only by the live object graph.
- **Other shipments with `After`.** I only saw the one pending `ShipAsync`. The other 59 completed, so no other mismatch is blocking, but I did not check the spool for other lowercase `After` values.
- **Exact source line of the suspended `await`.** I inferred line `ShipmentPipeline.cs:24` from the await chain and the awaited task. I did not read the state machine's IL offset.
- **Thread 6024's native callstack.** I did not call `get_callstack`; the async callstack was enough for the question.
- **Whether the process resumed after detach.** I paused it (`pause`, stop 1) to read state, then called `debug_stop`, which detaches. `list_processes` still lists pid 25532, so it was not killed. I did not confirm it is running again.
- **Bash.** The Bash tool was denied in this session, so the source was read with `Read` and the spool listed with `Glob`. I did not read `Dispatch.csproj` or `NuGet.Config` because nothing in the stall depends on them.

## Not changed

No file in the program was changed and nothing was rebuilt or restarted. Fix options for later, not applied: compare the gate keys with `StringComparer.OrdinalIgnoreCase` in `SequencingGate.cs:10`, and/or make the producer write consistent casing; and fail fast when a predecessor is never booked, so the hang is visible.

## Final answer

`SH-1051` waits in `ShipmentPipeline.ShipAsync` on its predecessor `"sh-1038"`, but `SequencingGate` keys shipments case-sensitively and the booked shipment is `"SH-1038"`, so the waiter never completes. The other 59 of 60 shipments were booked (`_dispatched = 59`), and the progress line only prints at multiples of 10, so the hang looks like it stops at 50. The root cause is the case-sensitive gate key combined with a case-mismatched `After` reference, which the gate neither normalises nor rejects.

{% endraw %}
