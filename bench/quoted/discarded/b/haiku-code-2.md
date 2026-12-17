---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, source and output only, run 2"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of contract

Status: **the root cause is not proven.** The evidence in this folder shows that the error is a
constant multiplier applied to every NORDVIK quote, and it narrows the cause to a few inputs and code
paths. The input documents that would settle it were deleted when the service read them (`README.md`:
"Each file is applied once and deleted"), and `updates/` and `inbox/` are empty.

## What the output shows (verified: read `program-output.txt`)

1. **NORDVIK is the only SEK customer and the only customer on lane GOT-HAM.**
   `config/customers.json` line 10 maps NORDVIK to SEK; line 7 maps FJORDLINE to DKK and the other customers to EUR.
   In `program-output.txt`, every GOT-HAM quote is NORDVIK's (lines 9, 19, 21, 25, 26, 31, 35, 65, 66, 68, 81, 83, 85, 90, 94, 98, 101, 108, 111; 19 quotes).
   No other customer appears on GOT-HAM, so lane-wide causes cannot be ruled out by comparison.

2. **NORDVIK's implied rate is constant over the whole run.** Above the minimum charge, all 19 NORDVIK
   quotes give 2.02882 SEK/kg, for example Q-000007 (line 9): 2,840.35 / 1400 kg, and Q-000099 (line 101):
   4,828.59 / 2380 kg. The rate did not change during the run, so nothing changed mid-run. The error is
   either present from the start or was already in the inputs before the first quote.

3. **Minimum charge is applied as expected.** Q-000079 (line 81, 220 kg) and Q-000081 (line 83, 140 kg)
   both give 480.51 SEK, and Q-000063 (line 65, 240 kg) gives 486.92 SEK, just above that floor.
   This is consistent with `max(per_kg × kg, min_charge)` in `quoted/quoting.py:218`. The floor itself is
   not the problem.

4. **Other customers show per-lane rates that are internally consistent**, for example MIL-HAM for
   ALBATROS (lines 15 and 34, 0.43290 EUR/kg) and ELBWERK (line 12, 0.43056 EUR/kg). Each customer-lane
   pair gives one constant rate across the run. The output gives no sign that anything other than NORDVIK is off.

5. **Tariff summary (line 2):** 12 lanes, 24 revisions applied, 3 not newer, 5 promotions,
   9 agreements, 9 volumes, 3 currencies. The output does not say which lanes, promotions or revisions
   these counts refer to.

## Candidate causes (the multiplicative path is `quoting.py:218–226`)

The quote is `amount = max(per_kg·kg, min) × Π promotion.factor × (1 − agreement.discount − tier.discount) × per_eur(SEK)`.
Any one of the factors below could give a constant one-third error for NORDVIK only.

**A. Agreement discount entered as a percentage at or below 1 is read as a share.**
Verified defect: `quoted/agreements.py:25` uses `share = discount / 100 if discount > 1 else discount`.
I ran `Agreements.put` in a scratch call: `0.5` is stored as 0.5 (50 % off), `1` as 1 (100 % off),
`67` as 0.67, while `12.5` is stored as 0.125 and `1.5` as 0.015 (correct).
For NORDVIK to show one third of the contract price, the entered value would have to be about 0.63–0.70,
which would mean a contract discount of about 0.67 %. That is possible but unusual. **Not confirmed.**

**B. The SEK exchange rate loaded for NORDVIK is wrong by about a factor of three.**
`quoted/fx.py` stores whatever `per_eur` the feed sends, and `quoted/service.py:283` applies it without
any sanity check. A feed error of this size would be a single number for a single currency, which
matches "only NORDVIK" and "constant all day". **Not confirmed; the SEK value is not in the output.**

**C. A lane promotion on GOT-HAM with factor about one third, or the same promotion applied twice.**
`quoted/promotions.py` never removes a promotion and never de-duplicates one (`add`, line 176). A promotion
redelivered would apply its factor twice. The check `valid_to >= now` (line 180) is correct for aware
datetimes, and the program did not crash on it, so the promotions on GOT-HAM are timezone-aware.
A lane-wide promotion would also hit NORDVIK's contract price because nothing exempts contract
customers. **Not confirmed; the promotion data is not in the output.**

**D. A stale GOT-HAM rate caused by comparing revisions as strings.**
Verified defect: `quoted/tariff.py:336` compares `rate.revision <= current.revision` on strings. I ran it:
revision `"10"` after `"9"` is refused (`apply` returned `False`, current stayed `"9"`). This would
keep an old rate on GOT-HAM and matches the "3 not newer" count on line 2 of the output, but I cannot
tell whether any refused revision was a real newer one. It only explains a one-third error if the old
rate was about three times the new one, which seems implausible for a tariff revision. **Not confirmed.**

**Ruled out as the main cause:** volume tiers (`quoted/volumes.py`, `settings.json` lines 15–17) can
subtract at most 6 % in this config, so they cannot produce a one-third error. The `effective` date of
a rate (`feeds.py:64`, `model.py:123`) is stored but never checked, which is a gap but would not give a
constant one-third error either.

## What I could not see

- The contents of the agreement, promotion, fx and rate documents for GOT-HAM and NORDVIK. They were deleted on read.
- The contract price, so I cannot state the exact ratio. The "about a third" comes from the task description.
- Any other customer's contract, so I cannot confirm that their quotes are right, only that they are
  consistent with one another per lane.
- The `.pyc` files in `quoted/__pycache__` (compiled for CPython 3.14; the local interpreter is 3.11.5).
  I did not check whether they match the source.
- Whether the revision values in the feed are strings such as `"9"`/`"10"` or dates. This decides whether D applies.

## How to settle it

Any one of these would confirm or rule out a candidate:

- The NORDVIK agreement document: is its `discount` value 0.6–0.7, and is it meant as a percent? (A)
- The SEK `fx` document: is `per_eur` about 10.9 or about 3.6? (B)
- The promotion documents: is there a GOT-HAM promotion with factor about 0.33 or 0.58, and is its `valid_to` in the past? Was it delivered twice? (C)
- The GOT-HAM rate revisions: were they strings, and was a newer one refused? (D)

## Final answer

NORDVIK's quotes are a constant one-third of the correct price, which the output shows is applied uniformly from the first quote and only on the one lane and currency NORDVIK uses, so the error sits in one of NORDVIK's own inputs (its discount, the SEK rate, or a GOT-HAM promotion or revision) that the service applies without checking. The most likely single cause is the agreement path, because `agreements.py:25` reads a discount of 1 or less as a share, but that requires a contract discount of about 0.67 %, which is unusual, so I have not confirmed it. The input documents were deleted on read, so the cause cannot be confirmed from this folder.
{% endraw %}
