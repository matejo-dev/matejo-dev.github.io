---
layout: default
title: "Opus 5.5, code only, run 2: diagnosis"
---
{% raw %}
# Diagnosis: `Dispatch` stops after "dispatched 50/60"

## 0. Limits of this diagnosis (read first)

**The 60 requests that produced the reported hang are not in this folder, so they could not be examined or replayed.**

- `Dispatch/bin/Debug/net10.0/spool/` exists and is empty. `ls -la --time-style=full-iso` shows the directory
  with mtime `17:19:02.834`, the same moment as every other build file. Its mtime never changed afterwards,
  so files were not deleted from it after setup. It was empty from the start.
- Running the program exactly as allowed (`timeout 60 dotnet Dispatch/bin/Debug/net10.0/Dispatch.dll`) prints
  `read 0 shipment requests from the spool` / `dispatched 0 shipments, 0 lines, 0 booking retries` and exits.
  This is consistent with an empty spool.
- `SpoolReader.Drain` deletes every file it reads (`File.Delete(file)`, `Spool/SpoolReader.cs:22`; the
  doc comment says "the spool is a hand-off, not an archive"). The run that printed the reported output
  therefore destroyed its own input. The data cannot be recovered from this folder.
- The permissions for this session allowed only that one command. Building synthetic spools to replay each
  scenario was refused, so the mechanisms below are established by reading the code, not by running them.

The conclusion is therefore in two parts. The **mechanism** is proven from the code and from the observed output.
The **specific triggering request** among the 60 cannot be identified without the data. Section 4 lists the
candidates and what would tell them apart.

## 1. The program is blocked, not crashed

- The output stops and the process "does not end by itself". The final line, `dispatched N shipments …`
  (`Program.cs:31`), is never printed. So `Dispatcher.RunAsync` never returns: `await Task.WhenAll(workers)`
  (`Dispatching/Dispatcher.cs:28`) never completes.
- If a worker had thrown, its task would fault. Once the other workers drained the channel, `WhenAll` would
  complete with that exception, and the top-level `await` would crash the process with a stack trace. The process
  neither ends nor crashes, so **at least one worker is suspended forever inside `ShipmentPipeline.ShipAsync`**.
- Workers process one request at a time (`await foreach … await pipeline.ShipAsync`, `Dispatcher.cs:34-36`). The
  counter has reached ≥ 50 but not 60. So between 1 and 10 requests never finish, and each one pins its worker.

## 2. Where a worker can block forever

`ShipAsync` (`Dispatching/ShipmentPipeline.cs:20-37`) has four awaits. Two of them always terminate:

| Await | Can it wait forever? | Evidence |
|---|---|---|
| `booking.BookAsync` + retry delay | No | `Task.Delay(25 ms)`, and the only failure is on `attempt == 1` (`Carriers/BookingClient.cs:15-16`). Attempt 2 always succeeds, well within `MaxAttempts = 4`. |
| `carriers.AcquireAsync` | No | A slot is held only around `BookAsync`, which terminates, and the `using` always releases it (`ShipmentPipeline.cs:30-33`, `CarrierSlots.cs:29-35`). No path leaks a slot. |
| `sequencing.WhenBookedAsync(predecessor)` | **Yes** | It completes only when `MarkBooked(predecessor)` runs (`SequencingGate.cs:12-26`). It has no timeout, and `RunAsync` gets no cancellation token (`Program.cs:27` passes none). |
| `stock.ReserveAsync(lines)` | **Yes** | It loops until *every* line fits in stock at once (`Stock/StockLedger.cs:17-33`). It has no timeout and no cancellation. |

So the stuck request(s) are waiting either for a predecessor that is never booked or for stock that never
becomes sufficient. The code admits no third possibility.

## 3. When each of those waits becomes permanent

### 3a. Stock wait: a request the feed can never satisfy

- The feed tops up only these 8 SKUs: `CHAIR-01, CHAIR-02, DESK-10, DESK-12, LAMP-03, LAMP-05, SHELF-20, SHELF-22`.
  It adds 6 every 150 ms and **caps on-hand stock at 40** (`Stock/ReplenishmentFeed.cs:6-9,17`; cap applied in
  `StockLedger.Replenish`, `StockLedger.cs:42`).
- Near the end of the run few other requests are consuming stock, so every feed SKU climbs back to 40 within about
  one second. A request that stays blocked in `ReserveAsync` after that must have a line that can *never* fit:
  - a `quantity` greater than 40, or
  - a SKU the feed does not deliver. The ledger dictionary uses the default case-sensitive comparer
    (`StockLedger.cs:12`), so `chair-01` or `CHAIR-01 ` counts as a different SKU. (Contrast: `CarrierSlots`
    deliberately uses `OrdinalIgnoreCase`, `CarrierSlots.cs:8`. The ledger does not.)

### 3b. Predecessor wait: `After` names a shipment that is never booked in this run

- `SequencingGate` is an in-memory dictionary keyed by exact, case-sensitive id (`SequencingGate.cs:10`). Only
  `ShipAsync` of a request *in this run* calls `MarkBooked` (`ShipmentPipeline.cs:35`).
- So a request waits forever if its `After` value is any of the following:
  - the id of a shipment that is **not in this batch**. This is structurally likely: the spool is deleted as it is
    read (`SpoolReader.cs:22`), so the first part of a split delivery can arrive in an earlier drain. That earlier
    process booked it, but its gate entry died with the process.
  - an id that differs only in casing or whitespace,
  - the request's own id, or part of a cycle,
  - a predecessor that is itself stuck (3a or 3b), which makes the dependent chain stuck as well.

### 3c. Worker exhaustion (the same wait, triggered by order rather than by a missing predecessor)

- Only 4 workers exist (`Program.cs:10`). A worker waiting in `WhenBookedAsync` **occupies its worker while waiting**,
  and the predecessor can only be booked by another worker.
- Files are processed in ordinal filename order (`SpoolReader.cs:17`), which is not necessarily dependency order. For
  unpadded numbers, ordinal order even puts `…-10` before `…-9`. If 4 requests whose predecessors are still queued
  behind them are dequeued at the same time, all 4 workers wait. Nothing else can dequeue, and the run freezes for good.
- A single out-of-order request is *not* enough: the other three workers eventually reach the predecessor.

## 4. What the reported output does and does not tell apart

- Every scenario above matches "progress until somewhere in 50–59, then silence". The counter keeps advancing
  silently for the remaining requests that are not stuck. A progress line is printed only at multiples of 10
  (`Dispatcher.cs:40`), so 51–59 never show.
- 3a and 3b (one or a few unsatisfiable requests) fit the symptom most naturally: the stall appears only at the very
  end, once every other request is done. 3c freezes all four workers at once, which could happen at any point in the
  run, not specifically at the end.
- To identify the actual trigger, the 60 input files are needed. A copy must be kept, because the program deletes
  them. Check, for each request, whether `after` names an id present in the same batch (exact match), whether any
  line has `quantity > 40`, and whether every `sku` is exactly one of the 8 feed SKUs.

## 5. Root cause (the defect in the program, independent of which request triggered it)

`ShipmentPipeline.ShipAsync` performs two **unbounded, uncancellable waits on conditions that the input can make
impossible**: "predecessor booked in this process" and "all lines in stock under a 40-unit cap". It performs them
while occupying one of only four workers, and `Dispatcher` waits for every worker before it returns.
Nothing validates a request up front, and nothing times out or reports which request is waiting on what. So one
unsatisfiable request silently stalls the whole run. A dependency that can be satisfied but is out of order can
also exhaust the worker pool.

## Final answer

The process is not crashed but blocked: at least one worker is suspended forever in `ShipmentPipeline.ShipAsync`,
either in `SequencingGate.WhenBookedAsync` (its `After` predecessor is never booked in this run, for example
because it was drained and booked in an earlier run, is mistyped, or is queued behind four waiting workers) or in
`StockLedger.ReserveAsync` (a line the feed can never cover: quantity above the 40 ceiling, or a SKU not exactly
among the 8 fed). Both waits have no timeout, no cancellation and no up-front validation, and `Dispatcher` awaits every
worker, so the run never reaches its final line. Which of the 60 requests triggered it cannot be determined here,
because the spool directory in this folder is empty and the program deletes its input files as it reads them.

{% endraw %}
