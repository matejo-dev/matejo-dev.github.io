---
layout: default
title: "Opus 5.5, code only, run 3: diagnosis"
---
{% raw %}
# Dispatch: why it stops at "dispatched 50/60"

## Status of the investigation (read this first)

- **The program could not be reproduced.** The 60 requests from the reported run no longer exist.
  `SpoolReader.Drain` deletes every spool file as soon as it has read it
  (`Dispatch/Spool/SpoolReader.cs:19-22`), so the run that hung consumed its own input. A listing of
  the whole folder shows no `spool` directory under `Dispatch/bin/Debug/net10.0/` (or anywhere else)
  and no JSON request file; a search for the SKU names and for an `"after"` field finds them only
  in the source code. Run now, the program would fail at once in `Directory.EnumerateFiles` on a
  missing directory instead of hanging (general .NET behaviour, not observed).
- **I did not run the program.** Both shell tools were refused in this session, so nothing below
  comes from running it. Every claim comes from reading the source in `Dispatch/`.
- So the analysis shows **which mechanisms can produce this exact output** and which ones the code
  rules out. It **cannot name the request that triggered the hang**, because that request is gone.
  The section "What would settle it" lists the check that would.

## What the output does and does not say

`Dispatcher.WorkAsync` prints a line only when the shared counter reaches a multiple of
`ProgressEvery = 10` (`Dispatcher.cs:39-43`, `Program.cs:10`). Getting "50/60" and then nothing
means that between **50 and 59** shipments finished, so **1 to 10** shipments never finished. The
output does not show that the whole program froze at shipment 50. It shows only that at least one
shipment never completes. The process stays alive because `Program.cs:27` awaits
`Dispatcher.RunAsync`, which awaits `Task.WhenAll(workers)` (`Dispatcher.cs:28`). That call
returns only when all four workers have finished, and a worker stuck on one shipment never
finishes.

## The structural cause: every wait in the pipeline is unbounded and silent

A shipment goes through three waits in `ShipmentPipeline.ShipAsync` (`ShipmentPipeline.cs:20-37`):

| Step | Code | Ends only when | Timeout / give-up |
|---|---|---|---|
| Wait for the predecessor | `SequencingGate.WhenBookedAsync` (`SequencingGate.cs:12-18`) | some worker calls `MarkBooked` with the exact same id string | none |
| Reserve stock | `StockLedger.ReserveAsync` (`StockLedger.cs:15-34`) | **every** line fits in the stock on hand at the same moment | none, it loops forever |
| Carrier slot + booking | `CarrierSlots.AcquireAsync`, `BookAsync` | a slot is free; booking succeeds | slots are always released (`using` plus an idempotent `Dispose`, `CarrierSlots.cs:25-36`); only attempt 1 can fail (`BookingClient.cs:16`) |

The only cancellation token is `default` (`Program.cs:27` passes none; `Dispatcher.RunAsync`
defaults it), so no wait can ever be cancelled. Nothing logs a shipment that is waiting. A shipment
that can never satisfy step 1 or step 2 therefore holds its worker forever, without a word. It
also never reaches `sequencing.MarkBooked(request.Id)` (`ShipmentPipeline.cs:35`), so any
shipment that names it in `After` gets stuck behind it.

The code rules out the third step as the cause:
- Carrier slots: the semaphore is released in every path (`using` block, `ShipmentPipeline.cs:30-33`).
  The carrier lookup ignores case (`CarrierSlots.cs:8`), so a carrier name spelled with different
  case does not create a separate pool that runs out.
- Booking: `BookingClient` throws only when `attempt == 1` (`BookingClient.cs:16`). With
  `MaxAttempts = 4`, the retry always succeeds on attempt 2 (`ShipmentPipeline.cs:41-52`).
- Lost wake-ups: `StockLedger` reads and swaps `_replenished` under the same lock
  (`StockLedger.cs:20-31`, `38-47`). `SequencingGate` creates the completion source on whichever
  side comes first, under a lock (`SequencingGate.cs:12-36`). Neither has a race that loses a
  signal.
- Replenishment keeps running: `ReplenishmentFeed.RunAsync` is cancelled only after the
  dispatcher returns (`Program.cs:25-29`), so stock keeps arriving (6 per SKU every 150 ms, up to
  40) for as long as the hang lasts.

## The triggers the code allows (one or more of them was in the lost spool)

Each of these turns a single bad request into the observed output. None of them can be confirmed
without the data.

1. **`After` names a shipment that this run will never book.** `WhenBookedAsync` waits for an id
   that never gets `MarkBooked`. This happens if:
   - the first part of a split delivery was in an **earlier** spool batch. The spool is
     hand-off-only (files deleted on read), and the gate's state is in-memory
     (`SequencingGate.cs:10`), so a predecessor booked by a previous process is unknown to this one;
   - the id differs in case or spelling. The gate's dictionary uses the default ordinal,
     case-sensitive comparer (`SequencingGate.cs:10`), while carriers are deliberately matched
     ignoring case (`CarrierSlots.cs:8`). That suggests the order systems do not write names with
     consistent case;
   - the predecessor itself is stuck (trigger 2 or 3), which makes the chain longer.
2. **A request can never be filled from stock.** `ReserveAsync` needs `onHand >= quantity` for
   every line (`StockLedger.cs:22`). Stock exists only for the eight SKUs of the feed, written in
   upper case (`ReplenishmentFeed.cs:6-7`), and is capped at `Ceiling = 40` (`ReplenishmentFeed.cs:9`,
   `StockLedger.cs:42`). The default dictionary is case-sensitive (`StockLedger.cs:12`). So a line
   with an unknown SKU, a SKU in different case (`chair-01`), or a quantity above 40 waits forever.
3. **All four workers are taken by waiting shipments.** With `Workers = 4` (`Program.cs:10`), a
   worker that waits in `WhenBookedAsync` takes up one of only four slots. The files are processed
   in **ordinal** filename order (`SpoolReader.cs:17`), so `ship-10` comes before `ship-2`. That
   can put a second part ahead of its first part. If four second parts hold all four workers while
   their predecessors are still in the channel, nobody is left to book the predecessors. This is a
   real deadlock even when every request is valid.

A fourth path also produces a silent hang. If `ShipAsync` throws something other than
`TransientBookingException` (for example a request with a null `Carrier` or `Lines`), that worker's
task faults and the shipment is never marked booked. The exception surfaces only when
`Task.WhenAll` completes. If any other shipment waits on the failed one, `WhenAll` never
completes, so the exception is never shown.

## Side effect that made this undiagnosable, and loses data in production

The spool files are deleted when they are **read** (`SpoolReader.cs:22`), before their shipments
are dispatched. Killing the hung process (the only way to stop it) loses the 1–10 requests that
never finished. It also destroys the evidence of which request caused the hang, as happened here.

## What would settle it

Put the original 60 spool files back in `Dispatch/bin/Debug/net10.0/spool/` (from the order
systems' copies) and inspect them, without running anything:
- every `after` value: is it an exact, case-identical `id` of a file in the same batch, and does
  that file sort **before** it in ordinal order?
- every line: is the SKU one of the eight feed SKUs in exact case, and is the quantity at most 40?
- every request: are `carrier` and `lines` present?

The request that fails one of these checks is the trigger. If none fails, trigger 3 (four workers
waiting at once) is what is left, and the ordinal file order will show it.

## Final answer

The run hangs because at least one of the 60 requests (1 to 10 of them, since progress prints only
every 10th shipment) waits forever in a step that has no timeout and no cancellation: either the
shipment named in its `After` is never booked in this run (`SequencingGate.WhenBookedAsync`), or
its lines can never be filled from stock (`StockLedger.ReserveAsync`: unknown or wrong-case SKU,
or quantity above the 40 ceiling). Its successors then wait behind it, and `Task.WhenAll` in
`Dispatcher.RunAsync` never returns. The exact offending request cannot be identified, because
`SpoolReader` deletes each spool file when it reads it and the reported run's input is gone; the
code rules out carrier slots and booking retries.

{% endraw %}
