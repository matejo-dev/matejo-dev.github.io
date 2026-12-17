---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, py-spy + source, run 2"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of the contract

Status: **root cause not confirmed.** The evidence shows that NORDVIK's quotes carry one constant
multiplier that is too small. It does not show which input produces it. Deciding that needs the
live in-memory values, and `py-spy` could not be run in this session (see "What I could not see").

## What I checked

1. **The price is a fixed multiple of weight, with a flat floor.** `program-output.txt` (read in full
   up to Q-000158, then searched for NORDVIK; the file keeps growing):
   - Q-000007: 1400 kg -> 2,840.35 SEK = 2.02882 SEK/kg
   - Q-000017: 1640 kg -> 3,327.26 SEK = 2.02882 SEK/kg
   - Q-000099: 2380 kg -> 4,828.59 SEK = 2.02882 SEK/kg
   - Q-000394 (line 396, later in the file): 320 kg -> 649.22 SEK = 2.02881 SEK/kg
   - Floor: Q-000079 (220 kg), Q-000081 (140 kg), Q-000154 (180 kg) all give 480.51 SEK; Q-000063
     (240 kg) gives 486.92 SEK, which is 240 x 2.02882, so the floor applies below about 237 kg.
   Same lane (GOT-HAM), same customer, same currency: the arithmetic is consistent for every
   NORDVIK request. The fault is a constant factor, not a per-request one.

2. **Only NORDVIK uses the lane and the currency.** In `program-output.txt` GOT-HAM appears only for
   NORDVIK. `config/customers.json` lists NORDVIK as `SEK`; SEK is used by no other customer. So any
   lane-scoped or currency-scoped defect would look NORDVIK-only. This is why the observation
   "other customers are fine" does not separate the candidates below.

3. **The formula that produces the constant.** `quoted/quoting.py:33-45`:
   `freight = max(per_kg * kg, min_charge)`, then each active lane promotion multiplies `freight`
   (lines 36-38), then `net = freight * (1 - agreement.discount - tier.discount)` (line 41), then
   `amount = net * fx.per_eur("SEK")` (line 43). The SEK rate per EUR and the GOT-HAM rate enter here
   as one product, so the log cannot tell them apart.

4. **Startup state.** `program-output.txt` line 2: `tariff: 12 lanes, 24 revisions applied, 3 not
   newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies`. Consistent with 12 lanes and 9
   customers in `customers.json`. It gives no values.

## Candidate causes (ranked; none verified)

1. **Promotions stack on re-delivery (most structural).** `quoted/quoted/promotions.py:13-14`
   (`add`) appends every promotion with no check on `source` (the document id). `RateBook.apply`
   (`tariff.py:16-28`) and `Agreements.put` / `Volumes.carry_over` / `FxTable.put` all overwrite, so
   they are idempotent. `tariff.py:17-21` says the tariff desk re-delivers documents when unsure.
   If a GOT-HAM promotion arrived twice with factor f, the price is multiplied by f^2. A factor of
   about 0.58 gives about one third. The promotion applies per lane, so only NORDVIK sees it.
2. **A GOT-HAM lane promotion with factor about 0.33 applied once.** Same effect on the lane, same
   scope. Promotions are lane-wide by design (`promotions.py:16-17`), so a lane promotion reaches
   NORDVIK without any bug in the code.
3. **Wrong SEK exchange rate.** `fx.py:14-21` stores `per_eur` as sent. A value about 3 times too
   small would give this. Would affect every SEK quote, which here is only NORDVIK.
4. **Wrong GOT-HAM rate.** `tariff.py:23` compares `revision` as a string (`model.py:14` types it
   `str`), so `"10" <= "9"` is true. A newer GOT-HAM revision could be rejected and the old one kept.
   That would need the new rate to be about 3 times the old one. Possible, unverified.
5. **Agreement discount read as a share.** `agreements.py:16` treats any discount of 1 or less as a
   share and anything above 1 as a percent. A discount that should be ~0 but reads as about 0.67
   would give one third. Less likely: it needs a specific input value.

Volumes (`volumes.py`) are unlikely: the tier discounts are 0, 0.03 and 0.06 (`settings.json`), and
none can reach a factor of 1/3.

## What I could not see

- **Bash was denied in this session.** I could not run `py-spy dump --pid 38552 --locals`, so no
  live values were read. The process was not touched.
- **The state in memory**: the GOT-HAM rate and its revision, the promotions list for GOT-HAM (count,
  factors, `source`), NORDVIK's agreement value, and the SEK rate. These decide between candidates
  1-5.
- **The contract price**, so I cannot state the size of the error exactly.
- **The `updates/` files.** They are deleted after being read (`feeds.py:19`), so the documents that
  set these values are gone from disk. `inbox/000144.json` had also been consumed when I looked.
- **Whether the running code matches the source files.** The process started at 11:07:57 and the
  `.pyc` files are cpython-314; I did not compare them with the `.py` files.
- **`stderr.txt` and `result.json` are empty.** `preflight.txt` is a `py-spy` dump without
  `--locals`, showing only the frame `Service.run (service.py:40)`.

## How to settle it (not run)

`py-spy dump --locals` shows the repr of `self` (an object), not its dictionaries. To see the values,
catch the frame while a request is priced: loop `py-spy dump --pid 38552 --locals` until a dump shows
`quote (quoting.py:...)` or `price_requests`. Then read its locals: `rate` (per_kg, revision),
`promotions` (each factor and `source`), `agreement`, `tier`, `currency`. For the SEK rate, catch a
frame where `fx` is a local, or read it from the next dump. Candidate 1 is confirmed by two identical
promotion `source` values in `promotions` for lane GOT-HAM; candidate 2 by one factor near 0.33;
candidate 3 by an SEK value near 3 instead of about 11; candidate 4 by an old revision for GOT-HAM
that `tariff.py` rejected; candidate 5 by an agreement `discount` near 0.67.

## Final answer

Root cause not confirmed. Every NORDVIK quote applies the same constant factor, and only NORDVIK uses
the GOT-HAM lane and the SEK currency, so the fault is in one of the lane promotions, the GOT-HAM rate, the
SEK rate, or NORDVIK's agreement. Promotions can stack on re-delivery (`promotions.py:13-14`), which
would produce the observed factor, but this was not verified; the live state is needed.
{% endraw %}
