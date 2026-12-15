---
layout: default
title: "Haiku 5.5, code only, run 2: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch stops after "dispatched 50/60"

## Status of this diagnosis

This is a static diagnosis from reading the source. I did **not** run the program in this session: the shell tools (Bash, PowerShell) were denied for writing and running in this session, and the spool that the 60 requests came from is empty (see Evidence, item E6). Everything below marked "inferred" is derived from the code, not observed at runtime.

## Cause

The pipeline blocks a worker while the shipment it waits for is still queued behind it. There are only 4 workers, and requests are handed out strictly in spool order. Once all 4 workers hold requests whose `After` predecessor has not yet been booked and sits later in the queue, nothing can free a worker, so no predecessor is ever booked and the program waits forever.

The mechanism is:

1. `SpoolReader` returns requests sorted by file name (ordinal), and `Dispatcher` writes them into a FIFO channel in that order (E1, E2).
2. `ShipmentPipeline.ShipAsync` waits on `SequencingGate.WhenBookedAsync(request.After)` before doing anything else, while the worker that took the request is still occupied by it (E3, E4).
3. The gate only opens when `MarkBooked` is called for that predecessor id, which happens only after the predecessor itself has been taken by a worker and completed (E4, E5).
4. If a request's `After` names a shipment later in the spool, that shipment cannot be taken until a worker is free. If all 4 workers are blocked this way, the deadlock is permanent.

The progress output fits this: the counter reached a multiple of 10 at 50 and no later progress line was printed. The true stuck count is between 50 and 59, because progress lines are only printed at multiples of 10. The remaining requests are the blocked workers' requests plus the requests still queued in the channel.

Two other conditions produce the same symptom through the same structure (a worker blocked forever while holding a slot in the pool). They need malformed data rather than just a bad ordering, so they are less likely, but they cannot be excluded from the output alone:

- **A missing predecessor:** an `After` value that matches no file in the spool. The gate never opens. This is the same mechanism as above.
- **An unreservable stock line:** a line with `Quantity` greater than the replenishment ceiling (40), or a SKU that is not one of the 8 the feed supplies. `StockLedger.ReserveAsync` then waits forever (E8, E9).

## Evidence

- **E1. Output and run conditions (verified by reading `prompt.txt`).** The output stops at `dispatched 50/60`, and the program never prints its final summary line.
- **E2. Ordering (verified by reading `Spool/SpoolReader.cs:17`).** Files are enumerated with `.Order(StringComparer.Ordinal)`, so requests are dispatched in file-name order, not in `After` dependency order. `Dispatching/Dispatcher.cs:22-26` writes them into the channel in that same order and then calls `Complete()`.
- **E3. Worker held while waiting (verified by reading `Dispatching/ShipmentPipeline.cs:20-25`).** The `After` wait happens inside `ShipAsync`, which runs on the worker task (`Dispatcher.cs:34-36`). The worker is not released while it waits. `Dispatcher.cs:18-20` creates exactly `options.Workers` = 4 workers (`Program.cs:10`).
- **E4. Gate semantics (verified by reading `Dispatching/SequencingGate.cs:12-36`).** `WhenBookedAsync` blocks until `MarkBooked(id)` is called. `MarkBooked` is called only at the end of a successful `ShipAsync` (`ShipmentPipeline.cs:35`), so a predecessor that has not been taken by a worker can never open the gate.
- **E5. Channel capacity (verified by reading `Dispatcher.cs:17`).** The channel has capacity `Workers * 2` = 8. Its FIFO order means a request at a later spool position cannot be taken before earlier ones, and nothing re-orders it to a free worker.
- **E6. The data is gone (verified by listing `bin/Debug/net10.0/spool`, which is empty).** `SpoolReader.cs:22` deletes each file after reading it, so the original 60 requests and their `After` values cannot be inspected. This is why I cannot say which record triggered the hang.
- **E7. Other components do not hang on their own (verified by reading the code).** `CarrierSlots.cs:29-35` releases its slot on dispose, and the slot is held only around `BookAsync` (`ShipmentPipeline.cs:30-33`). `BookingClient.cs:15-19` takes 25 ms and fails transiently only on attempt 1, and `ShipmentPipeline.cs:17,48-50` caps retries at 4 with a bounded delay. So booking and carrier slots cannot be the blocking point.
- **E8. Unreservable quantity (verified by reading `Stock/ReplenishmentFeed.cs:9,17` and `Stock/StockLedger.cs:42`).** The ceiling is 40 and `Replenish` caps stock at `Math.Min(ceiling, ...)`, so a line with `Quantity` > 40 can never be satisfied. `StockLedger.cs:22` requires all lines to be satisfied at once.
- **E9. Unknown SKU (verified by reading `Stock/ReplenishmentFeed.cs:6-7` and `StockLedger.cs:22`).** The feed only ever supplies the 8 SKUs listed, and `GetValueOrDefault` returns 0 for any other SKU. A line for any other SKU can never be satisfied.
- **E10. Stock waits are not permanent for valid data (verified by reading `ReplenishmentFeed.cs:15-18`).** The feed adds 6 units per SKU every 150 ms, so a valid line waits only briefly. Only the malformed cases in E8 and E9 wait forever.

## What would settle it

Check the 60 source records (the order-system files, not the deleted spool). Find:

1. Any record whose `After` names a shipment that sorts after it in ordinal file-name order, or a shipment that does not exist. Either one matches the cause above.
2. Any record with a line `Quantity` > 40, or a SKU outside the 8 listed in `ReplenishmentFeed.cs:6-7`. Either one matches the stock case.

If (1) is present, the deadlock explains the hang. If only (2) is present, the stock wait explains it instead.

## Not verified

- I did not run the program, so the deadlock has not been reproduced. The claim that it deadlocks with a forward `After` is derived from the code, not observed.
- I did not determine which record caused the hang.

## Final answer

Dispatch blocks a worker inside `ShipmentPipeline.ShipAsync` until the `After` predecessor is booked, while requests are handed out in file-name order to only 4 workers. When the four workers are all waiting on predecessors that are still queued behind them, no worker is free to book those predecessors, so the program hangs permanently after about 50 shipments. This is inferred from the code and not reproduced at runtime; the original spool data was deleted during the read and the cause has not been confirmed against the actual records.

{% endraw %}
