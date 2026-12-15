---
layout: default
title: "Haiku 5.5, ClrVoyant and code, any order, run 2: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch (pid 39180) stopped after "dispatched 50/60"

## Observed state

Attached with `debug_attach(39180)` (session `s1`), paused with `pause`, stop `threadId 1428`, `stopId 1`. Detached with `debug_stop(terminate=false)`; `list_processes` afterwards still lists pid 39180 (`Dispatch`, isDotNet true).

- `get_output` at attach: empty. `program-output.txt` contains exactly the five progress lines from the report. `stderr.txt` is empty.
- The progress line is printed only when the count is a multiple of 10 (`Dispatcher.cs:40-42`, `ProgressEvery = 10` from `Program.cs:10`). So "dispatched 50/60" does not mean 50 were done.
- `get_variables(208)` on the `Dispatcher` instance (the `this` of a suspended `WorkAsync`): `_dispatched = 59`, `_lines = 115`, `_retries = 9`. **59 of 60 shipments are complete.** One is blocked.

## The blocked shipment

- `get_async_callstack(0x28dea9893d8, stopId 1)` gives the logical chain:
  `Program.Main` (awaiting `Dispatcher.RunAsync`, `Program.cs:27`) → `Dispatcher.RunAsync` (awaiting `Task.WhenAll`, `Dispatcher.cs:28`) → one `Dispatcher.WorkAsync` (awaiting `pipeline.ShipAsync`, `Dispatcher.cs:36`) → `ShipmentPipeline.ShipAsync` (awaiting `sequencing.WhenBookedAsync`, `ShipmentPipeline.cs:24`) → a plain `Task` (`0x28dea9893d8`, status `WaitingForActivation`, `awaiting: []`, `notAStateMachine`). That last task is the `Task.WaitAsync` of a `TaskCompletionSource` in `SequencingGate.WhenBookedAsync` (`SequencingGate.cs:16`).
- `get_variables(202)` on the `ShipAsync` state machine: `request` = `SH-1051` (`get_variables(205)`: `Id = "SH-1051"`, `Carrier = "fastfreight"`, `After = "sh-1038"`), `retries = 0`.
- `get_variables(204)` → `_booked` in `SequencingGate` (`get_variables(218)`, `get_variables(221)`): `_count = 60`, `_comparer = NonRandomizedStringEqualityComparer+OrdinalComparer`.
- `list_tasks(status=WaitingForActivation)`: 11 tasks, and the only shipment-related one is the gate wait above. The `ShipAsync` stays suspended at the gate, so stock reservation (`ShipmentPipeline.cs:27`) and carrier slot (`:30`) are not reached. This is inferred from the await chain, not read from those lines.
- The three other `WorkAsync` tasks in the task dump are `RanToCompletion`, consistent with the channel being completed and drained (`Dispatcher.cs:26`). The one remaining worker is the one holding `SH-1051`.

## Cause

`ShipmentPipeline.ShipAsync` waits for `request.After` ("sh-1038", lowercase). `SequencingGate` keys its dictionary with a default, case-sensitive string comparer (`SequencingGate.cs:10`: `new Dictionary<string, TaskCompletionSource>()`, no comparer; the debugger shows `OrdinalComparer`). Completion happens in `MarkBooked(request.Id)` (`ShipmentPipeline.cs:35`), which uses the id as written in the spool. The waiter therefore creates an entry under `"sh-1038"` that no completion can ever reach, if the predecessor was booked as `"SH-1038"`.

Strong evidence that the waiter's key is the only pending gate entry: it is the only `WaitingForActivation` task among the gate's entries (the list above). Every other entry, including the one that `MarkBooked` would complete, has finished. One stuck waiter is the only remaining blocked shipment, which fits `_dispatched = 59`.

Contrast: `CarrierSlots.cs:8` uses `StringComparer.OrdinalIgnoreCase` for the same kind of key. The gate does not, so the two components disagree on how a shipment id is compared.

## What I could not see

- **Whether `SH-1038` exists in the input, or how it is spelled.** `SpoolReader.cs:22` deletes each file after reading it, and `Drain` returns only the in-memory list. Neither the spool directory nor the request list survives. I could not confirm the casing from the input, only the consequence in memory.
- **The gate's entry list.** I did not expand the 89 `Entry` structs of `_booked` to read each key and whether it is completed. That would have confirmed `"sh-1038"` (pending) and `"SH-1038"` (completed) as keys directly. `evaluate` could not run here: there is no managed frame to evaluate in (`get_callstack` on the threads returned only native waits).
- **Whether `SH-1038` was in fact booked.** If it does not exist at all, the stall has the same mechanics, but the fix is different (a missing predecessor, not a casing mismatch).
- **CPU use.** `debug_status` was read once (`cpuTimeMs = 375`), so I did not confirm that the process is idle. The stack shows it waiting on a `TaskCompletionSource` with no runnable work.
- **Liveness after detach.** `list_processes` shows the process, but I did not check it is still responding. The PowerShell check was denied.

## Secondary hazard (not the observed cause)

Even with matching keys, the pipeline can deadlock. A waiting shipment holds one of the 4 workers (`Program.cs:10`) while it waits (`ShipmentPipeline.cs:24`). The channel is FIFO (`Dispatcher.cs:17`, capacity 8), so if enough dependent shipments are queued ahead of their predecessors, every worker can sit at the gate with nobody left to book the predecessors. That is a latent risk in the design, not what happened here.

## Final answer

The run hangs on the last shipment, `SH-1051`, which is waiting on `After = "sh-1038"` in `SequencingGate`. The gate's dictionary is case-sensitive (`SequencingGate.cs:10`), so a predecessor booked under `"SH-1038"` never completes the `"sh-1038"` entry. Make the gate compare ids the way `CarrierSlots` does (`OrdinalIgnoreCase`), and check that every `After` names a shipment in the batch.

{% endraw %}
