---
layout: default
title: "Haiku 5.5, source and output only, run 1: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

## Status

The cause is **not proven**. The files that set NORDVIK's price were deleted when the service read them (`quoted/quoted/feeds.py:19`), and the contract is not in this folder. What follows is what the output and the code establish, and the ranked candidates that fit them.

## What the output shows

1. **NORDVIK's price per kg is constant for the whole run.** All 17 NORDVIK quotes above the minimum charge are 2.02882 SEK/kg, from Q-000007 at 11:29:30 (`program-output.txt:9`) to Q-000109 at 11:30:01 (`program-output.txt:111`). Examples: Q-000019, 1200 kg, 2,434.58 SEK (`program-output.txt:21`); Q-000099, 2380 kg, 4,828.59 SEK (`program-output.txt:101`). Method: amount divided by weight, recomputed by script from the printed lines.
2. **The minimum charge is applied.** Q-000079 (220 kg, `program-output.txt:81`) and Q-000081 (140 kg, `program-output.txt:83`) both show 480.51 SEK. 220 × 2.02882 = 446.3 is below that floor, so the floor applied (`quoting.py:35`).
3. **Nothing changed during the run.** Every other customer-lane pair is also constant over the run (for example ELBWERK MIL-HAM at 0.43056–0.43057 EUR/kg, all lines). So no promotion expired and no rate revision arrived mid-run. The distortion was fixed before the first quote.
4. **NORDVIK is the only customer on GOT-HAM and the only one billed in SEK** (`config/customers.json:10`). A fault on either the lane or the currency would look like a fault on one customer. FJORDLINE (DKK) prices look right.
5. **The arithmetic of "a third".** If the contract price is three times the quoted price, the contract implies about 6.09 SEK/kg (2.02882 × 3). That contract figure is the user's; I have not seen it.

## What the code does (verified by reading; `quoted/quoted/*.py`)

- Price = `max(per_kg × kg, min_charge)`, then every active promotion on the lane multiplies it, then `× (1 − agreement − tier)`, then `× per_eur(currency)` (`quoting.py:34-43`).
- Promotions are appended with no duplicate check (`promotions.py:13-14`), and all active ones multiply (`quoting.py:37-38`).
- Rate revisions are deduplicated (`tariff.py:23`), and the comment says the tariff desk redelivers documents (`tariff.py:19-20`).
- Revisions are compared as strings (`tariff.py:23`).
- The `effective` date of a rate is stored but never checked (`model.py:15`, `tariff.py:26`).
- The agreement discount is read as a share if it is ≤ 1, and as a percentage if > 1 (`agreements.py:16`).
- The FX table is overwritten on every update, with no revision check (`fx.py:14-15`).
- The quote line prints only the final amount. The tariff report prints counts only (`service.py:62-68`), so the factors applied to a quote cannot be read from the output.

## Probes (in memory only, `python -B`, no files written)

- Promotion delivered twice, factor 0.58: active count 2, combined factor **0.3364**. This matches "about a third".
- Agreement entered as 0.67 gives share 0.67 (factor 0.33). Entered as 1.5 gives 0.015, and 12.5 gives 0.125. So the heuristic only produces a third from a stored share near 0.67.
- Rate revisions "9" then "10" on one lane: "10" is rejected as not newer, and the lane keeps revision "9".
- A rate with `effective` in 2027 is applied immediately.

## Candidate causes, ranked

1. **A GOT-HAM promotion applied twice (or two promotions stacking).** This is the only candidate that gives about a third from a plausible value: a 42% reduction (factor 0.58) applied twice gives 0.336. Promotions have no redelivery check (`promotions.py:13-14`), while the code guards against redelivery for rates. The output cannot confirm it: the report counts "5 promotions" including duplicates (`service.py:66`).
2. **A GOT-HAM promotion with factor ≈ 0.33, or a 0.67 agreement entry.** Both would produce the observed factor, but I have no evidence of either, and the agreement case needs an unusual entry.
3. **A wrong SEK rate or a wrong GOT-HAM rate revision** (the string comparison in `tariff.py:23`, or a future-dated revision applied early, `tariff.py:26`). Both are lane- or currency-specific and fit the one-customer pattern. I cannot compute the correct SEK rate or the revision magnitudes, so I cannot say whether either gives a third.

## What I could not see

- The contract price and NORDVIK's agreement discount.
- The update files (rates, promotions, agreements, volumes, FX). They were deleted on read.
- Whether any promotion covers GOT-HAM, its factor, and its `valid_to`.
- The correct SEK rate, and the GOT-HAM revisions.
- Whether the booking system's month-to-date volume for NORDVIK is correct. Volumes add at most 0–6% and cannot explain a third.

## What would settle it

- The tariff desk's copies of the update files for GOT-HAM and SEK (outside this folder).
- Re-running the service with inputs kept: copy each file before it is read, or log every applied promotion, revision and FX value with its factor. The current logging cannot show this.

## Final answer

The cause is not proven from this folder. The most likely cause is a static multiplier of about one third on NORDVIK's GOT-HAM price, set before the first quote, and the leading candidate is a GOT-HAM promotion applied twice, because promotions have no redelivery check and multiply together. The input files that would confirm this were deleted when read, so the cause needs the tariff desk's copies or logging that the program does not yet have.
{% endraw %}
