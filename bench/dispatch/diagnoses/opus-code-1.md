---
layout: default
title: "Opus 5.5, code only, run 1: diagnosis"
---
{% raw %}
# Why `Dispatch` stops making progress

## Summary

Each shipment goes through up to three waits, and none of them has a timeout or a fallback:

1. waiting for its predecessor to be booked (`SequencingGate`),
2. waiting for stock (`StockLedger`),
3. waiting for a carrier booking slot (`CarrierSlots`).

Two of these waits depend only on the request's own data. If that data can never be satisfied,
the request waits forever, and the worker running it is stuck with it. `Dispatcher.RunAsync`
then never finishes `Task.WhenAll(workers)`, so the program never prints its final line and
never exits. Nothing reports which request is stuck or why.

I could not tell **which** request or condition caused the failing run. The 60 requests are gone:
the program deletes each spool file when it reads it, and the spool folder is now empty.

## Evidence

### 1. The input of the failing run no longer exists

- `Dispatch/Spool/SpoolReader.cs:17-22` reads every `*.json` in the spool folder and calls
  `File.Delete(file)` on each one ("the spool is a hand-off, not an archive").
- `Program.cs:7`: the default spool folder is `Dispatch/bin/Debug/net10.0/spool`.
- Running `timeout 60 dotnet Dispatch/bin/Debug/net10.0/Dispatch.dll` before I added anything
  printed `read 0 shipment requests from the spool` and then
  `dispatched 0 shipments, 0 lines, 0 booking retries`. The folder exists but is empty.
  No other copy of the requests is in this folder: I listed every file, and `obj/` is not there
  either.

### 2. What the reported output tells us

- `Dispatcher.cs:39-43` prints progress only when the count is a multiple of `ProgressEvery`
  (10, set in `Program.cs:10`). The final summary line (`Program.cs:31`) is printed only after
  `Task.WhenAll(workers)` returns (`Dispatcher.cs:28`).
- So the reported output means that at least 50 and at most 59 shipments completed, and that at
  least one worker never returned. This is an inference from the code; the failing run's process
  state is not available.

### 3. The waits that can last forever

| Wait | Code | When it can never end |
|---|---|---|
| Predecessor booked | `ShipmentPipeline.cs:22-25`, `SequencingGate.cs:12-18` | `After` names a shipment that is never booked by this process: it is not in this batch (for example, it was dispatched in an earlier run, since the gate exists only in memory), its id differs in case (the dictionary uses the default case-sensitive comparer, `SequencingGate.cs:10`), or its own shipment is stuck. |
| Stock | `StockLedger.cs:15-34` | A line can never be covered. Stock is capped at 40 per SKU (`ReplenishmentFeed.cs:9`, `StockLedger.cs:42`), so a quantity above 40 never fits. Only 8 SKUs are ever replenished, with exact case (`ReplenishmentFeed.cs:6-7`; `_onHand` is case-sensitive, `StockLedger.cs:12`), so any other SKU spelling stays at 0. The loop just waits for the next replenishment again. |
| Carrier slot | `CarrierSlots.cs:10-23` | Not on its own: the slot is always released by `using` (`ShipmentPipeline.cs:30-33`). Booking cannot loop forever either, because only attempt 1 fails (`BookingClient.cs:16`) and there are at most 4 attempts (`ShipmentPipeline.cs:17,48`). |

`Dispatcher.RunAsync` is called with no cancellation token (`Program.cs:27`, default
`CancellationToken` in `Dispatcher.cs:15`). Every `WaitAsync(cancellationToken)` therefore
waits without limit.

### 4. Reproductions (hand-made inputs)

For each run I put a few small JSON requests into the default spool folder and used the command
the task gives. The program deleted them again, so the spool folder is empty as before.

| Run | Input | Result |
|---|---|---|
| Control | `V-1` (CHAIR-01 × 2), `V-2` (DESK-10 × 40, carrier `dhl`, `After: V-1`) | Finished: `dispatched 2 shipments, 2 lines, 1 booking retries`. Sequencing, a quantity at the cap, and carrier case all work. |
| Unknown predecessor | `T-1`, `T-2` (`After: T-1`), `T-3` (`After` = an id not in the batch) | `read 3 shipment requests from the spool`, then nothing. Killed by `timeout` (exit 124). |
| Quantity above cap | `U-1` (valid), `U-2` (DESK-10 × 41) | `read 2 ...`, then nothing. Exit 124. |
| SKU in the wrong case | `W-1` (`desk-10` × 1) | `read 1 ...`, then nothing. Exit 124. |

Each of the three bad inputs gives the reported symptom: one stuck request, no error, and no
final line. With 60 requests, the same input would print progress up to `50/60` and then
nothing. I did not run a 60-request version.

### 5. Other ways the same input can stop the run (from the code only, not reproduced)

- **Forward reference.** Workers take requests in file-name order (`SpoolReader.cs:17`,
  channel in `Dispatcher.cs:17-25`). A worker waiting for a predecessor stops reading the
  channel. If all 4 workers hold requests whose predecessors are still queued, nobody can ever
  take those predecessors.
- **Malformed request.** System.Text.Json leaves missing constructor parameters null. A null
  `Carrier` or `Lines` throws inside `ShipAsync`, and the exception ends that worker's loop
  silently. The exception only shows when `WhenAll` returns. If that request was someone's
  predecessor, `MarkBooked` (`ShipmentPipeline.cs:35`) never runs and the dependent request
  waits forever. If all 4 workers die this way, `WriteAsync` (`Dispatcher.cs:24`) blocks on the
  full channel forever.

### 6. What would identify the actual culprit

You need a copy of the 60 requests from their source (the order systems or a backup). Check
each request for:

- an `After` that does not match, with exact case, an `Id` in the same batch,
- a line quantity above 40,
- a SKU that is not one of the 8 exact strings in `ReplenishmentFeed.cs:6-7`,
- a missing field.

Also follow every chain of `After` links: a request stuck on any of these makes every request
after it wait too.

## Final answer

`Dispatch` waits forever whenever a request asks for something that can never happen: a
predecessor (`After`) this process never books, or stock that is never replenished (quantity
above the 40-unit cap, or a SKU the feed does not supply in that exact case). These waits have
no timeout, no validation and no error report, so one such request holds its worker forever and
`Task.WhenAll` in `Dispatcher.RunAsync` never returns; I reproduced the stall with each of
these inputs. Which of them the 60-request run contained cannot be determined here, because
`SpoolReader` deletes every spool file it reads and the spool is now empty.

{% endraw %}
