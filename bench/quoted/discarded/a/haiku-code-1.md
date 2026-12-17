---
layout: default
title: "Discarded first batch (5 runs): Haiku 5.5, source and output only, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of the contract

## What the output shows

Every NORDVIK quote is on lane GOT-HAM, in SEK, and follows one formula with the same constants all through the run:

- Price per kg above the minimum: 2.028818 SEK/kg.
  - `program-output.txt:9` Q-000007, 1400 kg, 2,840.35 SEK: 2840.35 / 1400 = 2.028821.
  - `program-output.txt:35` Q-000033, 2220 kg, 4,503.98 SEK: 4503.98 / 2220 = 2.028818.
  - `program-output.txt:122` Q-000120, 400 kg, 811.53 SEK: 811.53 / 400 = 2.028825.
- Minimum charge: 480.51 SEK.
  - `program-output.txt:81` Q-000079, 220 kg, 480.51 SEK.
  - `program-output.txt:83` Q-000081, 140 kg, 480.51 SEK.
- Crossover: `program-output.txt:65` Q-000063, 240 kg, 486.92 SEK is priced by weight, not by the minimum.
- The same two constants fit both the weight rule and the minimum rule. Per kg = 0.19 EUR and minimum = 45 EUR, times a common factor k:
  - 2.028818 / 0.19 = 10.678
  - 480.51 / 45 = 10.678
  - Check: 220 kg × 0.19 = 41.8 EUR < 45, so the minimum applies (`program-output.txt:81`). 240 kg × 0.19 = 45.6 EUR > 45, so weight applies (`program-output.txt:65`). The crossover is at about 236.8 kg.
- The price does not change during the run: `program-output.txt:9` (10:38:31) through `program-output.txt:122` (10:39:05) all fit the same formula.

So NORDVIK's quote is `max(0.19 × kg, 45) × k` EUR-equivalent, converted to SEK, where k = 10.678. These values are inferred from the output. They are not read from the source or the inputs.

## Where the numbers come from

Source in `quoted/quoted/`:

- `quoting.py:34`: `rate = self.rates.current(request.lane)`. The base 0.19 and minimum 45 come from the GOT-HAM rate in the rate book.
- `quoting.py:35`: `freight = max(rate.per_kg * weight, rate.min_charge)`.
- `quoting.py:37-38`: every active promotion on the lane multiplies freight. Promotions are per lane, not per customer.
- `quoting.py:39-41`: agreement discount and volume tier are applied.
- `quoting.py:42-43`: currency is looked up in `config/customers.json` (`config/customers.json:10`, `"NORDVIK": "SEK"`) and converted with the FX table.

The factor k = 10.678 is the product of the SEK rate, (1 − agreement − tier) and any promotion factors. The output cannot separate them.

## Why the discount and FX are not the cause

For the contract to be about three times the quote while the 0.19 EUR/kg and 45 EUR figures are right, k would need to be about 32. That requires the SEK rate, times (1 − discount), times promotion factors, to be about 32. A SEK rate near 32 per EUR is implausible (general knowledge: SEK trades around 10–11 per EUR). Discounts can only lower k. So the wrong part is the freight side for GOT-HAM: a base rate about one third of the contract (about 0.57 EUR/kg if the rest is right), or a promotion factor of about 1/3 that the contract does not have.

Both candidates are lane-level, so they would look like a single-customer problem. GOT-HAM is used only by NORDVIK in this run's output (`program-output.txt`, all lines).

## Candidate mechanisms in the code

1. **Rate revision compared as text (most likely, not confirmed).**
   - `quoted/quoted/feeds.py:23` says the tariff desk exports every field as text.
   - `quoted/quoted/feeds.py:31` stores `revision=document["revision"]` with no conversion.
   - `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:` compares strings. Text order is not numeric order: `"10" <= "9"` is true, so revision 10 would be rejected as "not newer" and revision 9 kept.
   - Consistent with the log: `program-output.txt:2` reports "3 not newer". Those three are not identified in the output.
   - If the GOT-HAM revisions are unpadded numbers, a newer GOT-HAM rate could have been dropped while the older, lower rate stayed in force.
2. **Promotion with factor about 1/3 on GOT-HAM (not confirmed).**
   - `quoted/quoted/promotions.py:16-17` returns every promotion on the lane whose `valid_to >= now`, with no customer filter.
   - `quoted/quoted/quoting.py:37-38` multiplies all of them into freight. Promotions also stack if several are active.
   - `program-output.txt:2` reports "5 promotions", but the output does not say which lane they are on.

The output alone cannot tell (1) from (2). The minimum charge is multiplied by the same k, so it does not separate them either.

## Other things I checked and set aside

- `quoted/quoted/agreements.py:15-16` reads any discount above 1 as a percentage and any value up to 1 as a share. A contract discount such as 0.7 meant as 0.7% would be read as 70%. This is a real risk for other customers, but it cannot produce the 1/3 here (see above).
- `quoted/quoted/tariff.py`'s `effective` date (`model.py:15`, `feeds.py:32`) is stored and never checked. It does not explain a single-customer error.
- The volume tiers (`config/settings.json`) give at most 6% and only at 250,000 kg and above. NORDVIK's quotes are far below that and the tier cannot cause a 2/3 drop.

## What I could not see

- `updates/` and `inbox/` are empty: each file is deleted when read (`feeds.py:19`). I therefore cannot see the GOT-HAM rate revisions, the promotions, the NORDVIK agreement, or the SEK rate. The mechanism is not confirmed.
- The `.pyc` files in `quoted/quoted/__pycache__/` are binary and could not be read, so I could not check them against the source.
- Bash was denied in this session, so I could not run the program or reproduce the string comparison. The arithmetic above was done by hand from `program-output.txt`.
- The contract itself is not in the folder. "About a third" is the user's figure.
- To settle it: list the GOT-HAM revision values and the promotions whose lane is GOT-HAM in the tariff desk export. If the revisions are unpadded numbers and a later one was rejected, mechanism 1 is confirmed. If a promotion on GOT-HAM has factor about 0.33, mechanism 2 is confirmed.

## Final answer

NORDVIK's GOT-HAM freight is priced at 0.19 EUR/kg with a 45 EUR minimum, about a third of the contract, while its discount and SEK rate are not the cause. The most likely cause is that `RateBook.apply` (`quoted/quoted/tariff.py:23`) compares revision codes as text, so a newer GOT-HAM revision was rejected as "not newer" and the older, lower rate stayed in force. A promotion with factor about 1/3 on GOT-HAM would give the same numbers, and the deleted input files are needed to tell the two apart.
{% endraw %}
