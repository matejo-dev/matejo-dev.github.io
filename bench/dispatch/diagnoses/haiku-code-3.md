---
layout: default
title: "Haiku 5.5, code only, run 3: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch stops after 50 of 60 shipments

## Status of this diagnosis

- **Not reproduced by execution.** The original 60 spool files are gone (see E1), and shell execution was denied for the rest of the session, so I could not run the program against a rebuilt spool.
- The cause below is established by reading the source and by checking that the stop point (50 of 60, four workers parked) follows from the code. Each claim is tagged with how I know it.

## Cause

`Dispatcher` hands the requests to a fixed pool of four workers in spool order, through a bounded queue. A shipment with an `After` value does not release its worker until the named predecessor has been booked, and a predecessor is only booked by a worker that takes it from the queue. The queue is filled in file-name order, not dependency order. When four workers each hold a shipment whose predecessor is still behind them in the queue, every worker waits and nobody can take the predecessor. The producer still finishes writing the queue, but `Task.WhenAll` waits for workers that will never return, so the process never exits.

## Evidence

**E1. The 60 requests no longer exist, and the spool is now empty. (verified now)**
- `Dispatch/Spool/SpoolReader.cs:22` calls `File.Delete(file)` right after each file is read, so the user's run consumed its own input.
- Running `timeout 60 dotnet Dispatch/bin/Debug/net10.0/Dispatch.dll` from the folder root printed `read 0 shipment requests from the spool` and `dispatched 0 shipments, 0 lines, 0 booking retries`, exit code 0. The spool directory exists (otherwise `Directory.EnumerateFiles` would throw) and is empty.
- A glob for `**/*.json` under the folder finds only `Dispatch.deps.json`, `Dispatch.runtimeconfig.json` and `result.json`. No spool file exists anywhere in the folder.
- `result.json` and `stderr.txt` are both empty (verified with the Read tool).

**E2. Four workers, bounded queue of eight. (verified now, from source)**
- `Dispatch/Program.cs:10`: `Workers = 4`.
- `Dispatch/Dispatching/Dispatcher.cs:17`: `Channel.CreateBounded<ShipmentRequest>(options.Workers * 2)`, so capacity 8.
- `Dispatch/Dispatching/Dispatcher.cs:18-20`: four `WorkAsync` loops read the same channel.
- `Dispatch/Dispatching/Dispatcher.cs:22-26`: the producer writes requests in the order of the `requests` list, then calls `Complete()`.

**E3. Dispatch order is the spool's file-name order. (verified now, from source)**
- `Dispatch/Spool/SpoolReader.cs:17`: `Directory.EnumerateFiles(directory, "*.json").Order(StringComparer.Ordinal)`.
- Nothing in `Dispatcher` or `ShipmentPipeline` reorders requests by their `After` dependency.

**E4. A shipment with `After` parks its worker until the predecessor is marked booked. (verified now, from source)**
- `Dispatch/Dispatching/ShipmentPipeline.cs:22-25`: if `request.After` is set, the worker awaits `sequencing.WhenBookedAsync(predecessor, ...)`.
- `Dispatch/Dispatching/SequencingGate.cs:12-18`: the wait is a `TaskCompletionSource` that completes only through `MarkBooked`.
- `Dispatch/Dispatching/ShipmentPipeline.cs:35`: `MarkBooked` is called only after the shipment has been reserved and booked, so a predecessor that is never taken from the queue never gets marked.
- The gate has no timeout. The only exit is the cancellation token, and `Program.cs:28` cancels the replenishment token only after `Dispatcher.RunAsync` returns, so nothing cancels the wait during the stall.

**E5. The printed stop point matches four parked workers. (inferred from E2 to E4 and the output)**
- Progress lines are printed when the dispatched count is a multiple of 10 (`Dispatcher.cs:39-42`). The last line printed is `50/60`, so exactly 50 shipments finished, and no line after that.
- Four workers each hold one shipment that is parked (E4). The remaining `60 − 50 − 4 = 6` shipments sit in the queue, which holds at most 8 (E2), so the producer finishes writing and the stall is in `Task.WhenAll` (`Dispatcher.cs:28`). This is consistent with the output as printed, but it does not prove it: the same count could arise from another blocked cause (see below).
- A worker that waits on a predecessor is not the only thing that could give this shape, which is why the output alone does not settle it.

**E6. Data shape that would produce this (inferred, not observed).**
- The user's 60 files are gone, so the data shape is inferred from the code. The stall needs four shipments whose `After` names a predecessor with a later file name, and all four must be in flight at once. In the spool, the four dependents would have to sort before their predecessors. This is plausible for split deliveries, which the `ShipmentRequest` comment describes (`Dispatch/Model/ShipmentRequest.cs:6-10`), but I have not seen the data.

## Alternatives that give the same output and are not ruled out

- **Stock starvation (`Dispatch/Stock/StockLedger.cs:15-33`).** A reservation waits forever if any line needs more than the replenishment ceiling of 40 (`Dispatch/Stock/ReplenishmentFeed.cs:9`), or if its SKU is not one of the eight replenished SKUs (`ReplenishmentFeed.cs:6-7`). A worker parked this way also never returns, and the output would look the same. I cannot rule this out without the original data.
- **Dangling `After`.** If `After` names an id that is not in the spool at all, the worker waits forever, and the output looks the same. Again, I cannot rule this out without the data.

## What would settle it

- The original 60 spool files, or the order-system log that wrote them. With those, the ids, `After` links, quantities and SKUs can be checked directly against E4 and the alternatives above.
- Or permission to run the program against a rebuilt spool: a directory with four `After` dependents sorted ahead of their predecessors should print exactly the output in the question and never exit. Running the same requests with the `After` fields removed should print `dispatched 60/60`.

## Suggested direction (not implemented)

The fault is structural: a worker holds a slot while it waits for work that only another worker can produce. Possible fixes, to be chosen by the owner of the code:
- Order requests so that every predecessor is enqueued before its dependents (a topological order) before the producer writes them.
- Or do not park a worker for a predecessor: put a shipment whose predecessor is not yet booked back on the queue, or hold it in a separate waiting list released by `MarkBooked`.

I did not change any program file, and I did not rebuild.

## Final answer

Dispatch feeds its four workers in file-name order, and a shipment with `After` keeps its worker parked until the named predecessor is booked. When four such shipments sort ahead of their predecessors, all four workers wait on predecessors that are still unstarted in the queue, so nothing books them and `Task.WhenAll` never returns. The original requests were deleted as they were read, so this is inferred from the code and the 50/60 stop point and has not been reproduced.

{% endraw %}
