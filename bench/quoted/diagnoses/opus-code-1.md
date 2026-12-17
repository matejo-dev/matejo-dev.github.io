---
layout: default
title: "Opus 5.5, source and output only, run 1: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## What I could and could not see

- **Seen:** the full source in `quoted/quoted/*.py`, the config in `quoted/config/`, and `program-output.txt` (118 lines).
  The compiled files in `quoted/quoted/__pycache__/` were built from the current sources (each `.pyc` header
  holds the same source size and modification time as its `.py`), so the code that ran is the code I read.
- **Not seen:** the update files (rates, promotions, agreements, volumes, FX) and the quote requests that the
  service read. `feeds.handed_over` deletes every file once it has read it (`quoted/quoted/feeds.py:19`), and both
  `updates/` and `inbox/` now hold only `.keep`. Running `timeout 30 python -m quoted` (with
  `PYTHONDONTWRITEBYTECODE=1`) printed only `quoted started`: after a restart the service has no tariff
  (README), so the run cannot be reproduced. **I could not see NORDVIK's agreement, the GOT-HAM rate revisions,
  the promotions, the SEK exchange rate or NORDVIK's contract.** Everything below about those values is worked
  back from the printed amounts.

## Facts from the output

1. **All updates arrived in one batch before the first quote, and nothing changed afterwards.**
   `program-output.txt:2` (11:31:33) is the only `tariff:` line. `Service.run` prints that line only when a pass
   took at least one update (`service.py:37-38`). So the prices in memory were the same for every quote from
   Q-000001 to Q-000116. That batch held: 12 lanes, 24 revisions applied, 3 not newer, 5 promotions,
   9 agreements, 9 volumes and 3 currencies.
2. **NORDVIK is the only customer on lane GOT-HAM and the only customer billed in SEK.** All 22 GOT-HAM quotes
   are NORDVIK's (e.g. lines 9, 19, 21), and `config/customers.json` maps only NORDVIK to SEK. So the cause has
   to be in one of four places: the GOT-HAM rate, a GOT-HAM promotion, NORDVIK's agreement or volume, or the
   SEK exchange rate. Every other customer shares lanes with others, and its prices fit one consistent
   customer-times-lane pattern. For example, ALBATROS/HANSEATIC = 1.08824 on both MIL-HAM (0.43290/0.39780 EUR
   per kg) and VRN-HAM (0.56425/0.51850).
3. **NORDVIK's price is strictly proportional to weight, with a minimum charge.** The formula is
   `amount = max(per_kg·w, min_charge) · Π promotion factors · (1 − agreement − tier) · SEK per EUR`
   (`quoting.py:35-43`). All 20 quotes above the minimum fit one multiplier per kg between
   **2.0288194 and 2.0288201 SEK/kg** (e.g. Q-000007: 2,840.35 SEK / 1400 kg, line 9; Q-000099: 4,828.59 / 2380,
   line 101). Q-000079 (220 kg) and Q-000081 (140 kg) both cost **480.51 SEK**, which is the minimum charge
   (lines 81, 83). No volume tier changed during the run: the multiplier stayed the same from 11:31:36 to
   11:32:07.
4. **Minimum charge / multiplier per kg = 236.84 kg = 45 / 0.19 = 90 / 0.38 = 135 / 0.57.** Customer
   discounts, promotions and the exchange rate multiply the per-kg rate and the minimum charge alike
   (`quoting.py:35-43`), so this ratio is the ratio of the GOT-HAM rate itself. The one-cent rounding
   allows a range of 236.8396 to 236.8446.
5. **The multiplier is exactly 0.19 EUR/kg × 10.678 SEK/EUR.** Dividing it by 0.19 gives 10.677997 to
   10.678001, and 480.51 / 10.678 = 45.000. A plain reading of the numbers is therefore:
   - GOT-HAM rate in memory: **0.19 EUR/kg, minimum 45 EUR**
   - NORDVIK's agreement × tier × promotions: **1** (no discount, or exchange rate × (1 − discount) = 10.678,
     e.g. 11.24 SEK/EUR with a 5 % discount)
   - SEK: 10.678 per EUR, a plausible rate.

   **Inference:** no exact decimal discount or promotion factor equals 1/3. A third with round inputs therefore
   cannot come from a customer-side multiplier applied to a correct rate of 0.57 EUR/kg / 135 EUR. It comes from
   the rate itself: memory held 0.19 / 45, about a third of a ~0.57 EUR/kg rate.
6. **0.19 EUR/kg is out of line with every other lane.** Taking out the customer factors that fit the shared
   lanes, the other lanes cost about 0.33 to 0.74 EUR/kg (e.g. MIL-HAM ≈ 0.468, BLQ-HAM ≈ 0.60,
   TRN-RTM ≈ 0.74). CPH-HAM, which is shorter than GOT-HAM, comes to ≈ 0.29 EUR/kg net for FJORDLINE
   (2.19695 DKK/kg). A GOT-HAM rate three times higher (≈ 0.57) falls in the normal range.
   *Inference, not verified against the contract.*

What this rules out, given round inputs: a wrong SEK exchange rate (a rate a third of 10.678 is not a real
SEK/EUR figure), NORDVIK's agreement being misread by the percentage-or-share rule (`agreements.py:16`), and a
volume tier (at most 6 %, `config/settings.json`). Those misreadings produce a half, a quarter, or nothing
at all, but not a third. The misreading is a real hazard: "0.5" meant as 0.5 % becomes a 50 % discount.

## How the rate book can hold the wrong GOT-HAM revision (code, verified)

The rate book has two defects. Either one makes the service quote from a revision other than the one in force
for today:

1. **Revisions are compared as text.** `RateBook.apply` rejects a revision when
   `rate.revision <= current.revision` (`quoted/quoted/tariff.py:23`). `revision` is a `str`
   (`model.py:14`), taken as-is from the feed (`feeds.py:31`, "The tariff desk exports every field as text",
   `feeds.py:23`). So `"10" <= "9"` is true. I ran this in memory with the package's own `RateBook`/`Rate`:
   - Revision `"9"` (0.19) is applied, then revision `"10"` (0.57) arrives: `apply` returns `False`. The revision
     is counted as *not newer* and the book keeps 0.19.
   - The other order, `"10"` then `"9"`: `apply` returns `True`. The older revision overwrites the newer one
     and is counted as *applied*.

   Files are also read in name order (`feeds.py:14`, `sorted(folder.glob(...))`), not in revision order. A
   republished whole book therefore lets this comparison decide which revision wins. The 3 "not newer" in
   `program-output.txt:2` may be harmless repeat deliveries, or a newer revision that lost the comparison.
2. **The effective date is never used.** `effective` is parsed (`feeds.py:32`) and stored (`model.py:15`), but
   nothing reads it: a search for `effective` across the package finds only those two lines.
   `RateBook.current` returns whichever revision was stored last (`tariff.py:30-34`). A revision dated for the
   future, or an outdated one that wins the comparison above, is quoted as if it were in force today.

## What I could not determine

- **Which GOT-HAM revisions were delivered, their revision strings, effective dates and values.** The files
  were deleted after reading. That means I cannot prove which of the two defects put 0.19 / 45 in the book.
  I also cannot rule out that the tariff desk simply published 0.19 for GOT-HAM: a wrong value upstream, with
  no code at fault.
- **NORDVIK's contract figures.** "About a third" comes from the customer. The ~0.57 EUR/kg rate is worked
  back, not read.
- **Whether a GOT-HAM promotion was active, and NORDVIK's exact discount and SEK rate.** Only their product is
  observable. It equals 10.678, which fits "no promotion, no discount, 10.678 SEK/EUR" or
  "11.24 SEK/EUR, 5 % discount".
- **The next step.** Get the GOT-HAM rate files the tariff desk sent today, with their `revision` and
  `effective` values, and NORDVIK's agreement file. These are kept by the tariff desk, not by this service.

## Final answer

NORDVIK's quotes are low because the rate the service held for lane GOT-HAM, which only NORDVIK uses, was
0.19 EUR/kg with a 45 EUR minimum. That is about a third of the contract rate. Every NORDVIK quote equals
exactly 0.19 × weight (or 45) × 10.678 SEK/EUR, with no extra discount, promotion or exchange-rate error.
The likeliest reason is in `RateBook.apply`: it compares revision numbers as text (`tariff.py:23`, so
"10" ≤ "9") and ignores the revision's effective date, so an outdated or not-yet-valid revision can end up
as the rate in force. The update files were deleted after reading, so it cannot be confirmed which revision
won, or that the tariff desk did not itself send 0.19.
{% endraw %}
