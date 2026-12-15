---
layout: default
title: "Haiku 5.5, code only, run 1: diagnosis"
---
{% raw %}
# Diagnosis: Dispatch stops after "dispatched 50/60"

## Basis of this diagnosis

- **Verified now:** I read every source file under `Dispatch/` (`Program.cs`, `Dispatching/*.cs`, `Carriers/*.cs`, `Spool/SpoolReader.cs`, `Stock/*.cs`, `Model/ShipmentRequest.cs`, `Dispatch.csproj`). Line references below are to those files.
- **Not verified:** I did **not** run the program. Shell tools (Bash and PowerShell) were denied in this session, so I could not run `timeout 60 dotnet Dispatch/bin/Debug/net10.0/Dispatch.dll`. Every runtime claim below is inferred from the code, not observed.
- **Not available:** the folder has no `spool/` directory, and `SpoolReader.cs:22` deletes each spool file after reading it. The 60 requests that the reported run read are therefore not in this folder, so I cannot say which shipments caused the hang in that run.

## What the output does and does not tell us

- The progress line is printed only when the count is a multiple of 10 (`Dispatching/Dispatcher.cs:40-42`). The last line "dispatched 50/60" therefore means the true count is somewhere between 50 and 59, not necessarily 50.
- The final summary line (`Program.cs:31`) is never printed, so `Dispatcher.RunAsync` never returns. It is stuck at `await Task.WhenAll(workers)` (`Dispatcher.cs:28`), which waits for every worker to finish.
- So the program hangs with at least one worker that never finishes.

## Mechanism

1. **Requests are queued in spool order through a small FIFO.** `SpoolReader.cs:17` sorts file names ordinally. `Dispatcher.cs:17` creates a bounded channel of capacity 8 (`Workers * 2`, `Program.cs:10` sets `Workers = 4`). The writer loop (`Dispatcher.cs:22-26`) writes every request in order, and workers take them from the front.

2. **A shipment with `After` holds its worker while it waits.** `ShipmentPipeline.cs:22-25` awaits `sequencing.WhenBookedAsync(predecessor)` before reserving stock or taking a carrier slot. The worker that picked up the shipment is occupied for the whole wait.

3. **That wait has no timeout and no check that the predecessor exists.** `SequencingGate.cs:12-18` returns a task that completes only when `MarkBooked` runs for that ID (`SequencingGate.cs:20-26`). `MarkBooked` is called only after the predecessor has passed through the whole pipeline (`ShipmentPipeline.cs:35`). If the predecessor is never dispatched, the wait lasts forever. Three cases produce this:
   - **(a) Dangling reference:** `After` names an ID that is not in the spool (typo, missing half of a split delivery, or a file not yet written).
   - **(b) Forward reference with all workers blocked:** `After` names a shipment that comes later in spool order. That shipment is queued behind the waiting worker. If all 4 workers are blocked this way, nobody can pull the predecessor, the channel fills (`Dispatcher.cs:24` blocks), and the program freezes completely.
   - **(c) Cycle:** shipment A waits on B and B waits on A. Possible by the code, not checked against data.

4. **Stock reservation can also block forever.** `ShipmentPipeline.cs:27` calls `ReserveAsync` before booking. `StockLedger.cs:15-33` returns only when every line of the shipment fits in stock on hand. Stock on hand is capped at 40 (`Stock/ReplenishmentFeed.cs:9` `Ceiling = 40`, `StockLedger.cs:42` `Math.Min`). Only the 8 SKUs in `ReplenishmentFeed.cs:6-7` are ever replenished. So a line with `Quantity > 40`, or with a SKU outside that list, can never be reserved and waits forever. The replenishment loop keeps running (`ReplenishmentFeed.cs:15-19`), so nothing reports the wait.

5. **Nothing detects or reports a stuck shipment.** There is no timeout, no progress watchdog, and no validation of `After` or of line quantities before dispatch. The hang is silent.

## Consequence of one stuck shipment versus several

- One stuck shipment (cases a, c, or the stock case) parks one worker. The other three workers keep draining the queue. The program then prints progress up to the last multiple of 10 among the completed shipments and stops there, never finishing. A run that stops after "dispatched 50/60" could therefore have 1 to 10 shipments missing.
- A full freeze (4 blocked workers) needs case (b): four shipments, each waiting on a later shipment that sits behind them in the queue.

## What the code rules out

If every `After` names a shipment that **exists** and **comes earlier** in spool order, and every line can be reserved, the gate cannot freeze the program. Reason: the earliest unbooked shipment `U` has every predecessor already booked, so its gate wait returns at once. Its stock and carrier steps then finish, because carrier slots are released after each booking (`CarrierSlots.cs:33`). Every later shipment waits only on earlier ones, so the earliest unbooked one always progresses. This is an argument from the code, not a run.

`BookingClient.cs:16-19` only throws on attempt 1, so booking retries always succeed and do not cause a hang.

## Which trigger is in the reported run

Cannot be determined from this folder. To settle it, check the original 60 requests (copies from the order systems, since the program has already deleted the spool files):
- For each request with a non-null `After`: does that ID exist among the 60, and does it come earlier in ordinal file-name order?
- For each line: is `Quantity` at most 40, and is the SKU one of the eight in `ReplenishmentFeed.cs:6-7`?

Any failure of these checks is a sufficient cause of the hang. If all checks pass, this mechanism does not explain the hang and the cause lies elsewhere.

## Predicted repro (not run)

Write 60 spool files, S001 to S060, with `After` = S055, S056, S057, S058 on S051, S052, S053, S054 and no other dependencies. Predicted: 4 workers block on S051 to S054, the channel holds S055 to S060, and the output is "dispatched 10/60" through "dispatched 50/60" followed by no further output. Predicted count at the hang: exactly 50. Running this would confirm case (b).

## Fix direction (not implemented)

- Validate the spool before dispatch: every `After` must name a shipment in the batch that comes earlier, and every line must be satisfiable against the feed. Fail with the offending ID.
- Do not park a worker on a gate. Either release the worker and requeue the deferred shipment, or dispatch in topological order.
- Make `Dispatcher` detect "no progress for N seconds" and report which shipments are waiting.

## Side finding (not the cause of this hang)

`StockLedger.cs:22` checks each line against stock on its own, but `StockLedger.cs:24-27` subtracts all lines. If one shipment has two lines for the same SKU, the check does not add them together. Example: 6 on hand, two lines of 4 for that SKU. Both pass the check and the ledger ends at -2. The effect is a negative stock figure, not a permanent hang.

## Final answer

The dispatcher waits for all four workers to finish, but a worker can wait forever: a shipment with `After` blocks its worker until the named predecessor is booked (`ShipmentPipeline.cs:22-25`, `SequencingGate.cs:12-18`), and a line that can never be reserved blocks its worker in `StockLedger.ReserveAsync` (`StockLedger.cs:15-33`). Nothing times out or checks the spool, so a dangling or forward `After`, or an unreservable line (quantity over 40 or an unknown SKU), silently stops the run, and the progress line prints only at multiples of 10, so the last line shown is 50. The specific shipment in the reported run cannot be identified here, and I have not run the program to confirm this.

{% endraw %}
