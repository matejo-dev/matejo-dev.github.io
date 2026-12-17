---
layout: default
title: "Opus 5.5, source and output only, run 2: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of contract

## Summary

NORDVIK's quotes are wrong by one constant multiplier (about 1/3). That multiplier came in with the
tariff-desk update batch the service read at 11:36:11. The update documents that would show *which*
input carried it are gone: the service deletes every file it reads (`quoted/quoted/feeds.py:19`), and
it never logs what a document contained. So the evidence below narrows the cause to a small set of code
paths, each confirmed by running the program. It cannot single out one of them. The code paths that can
produce "a third" are all the same kind of defect: the service applies an update document **without
checking it**. It stacks redelivered promotions, guesses whether a discount is a percentage or a share,
and ignores the dates a price becomes valid.

## What the output shows (verified from `program-output.txt`)

1. **One update batch, before any quote.** The tariff summary is printed once (line 2:
   `12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies`).
   `Service.run` prints it only after a poll that took updates (`service.py:37-38`). So no update arrived
   during quoting, and every NORDVIK quote was priced from the same state.
2. **NORDVIK = lane GOT-HAM = currency SEK, and nobody else uses them.** All 19 NORDVIK quotes are on
   GOT-HAM in SEK. No other customer quoted GOT-HAM (0 lines) and no one else is billed in SEK
   (`config/customers.json`). So a fault on that lane, on that customer, or in the SEK rate would all
   look like "only NORDVIK is wrong". The output cannot tell these three apart.
3. **The price is strictly proportional and does not change.** Amount per kg is 2.02882 SEK/kg for
   every quote above the minimum, from Q-000007 (11:36:14) to Q-000109 (11:36:45). Q-000088 and
   Q-000092 (1680 kg) both give 3,408.42. So the error is one fixed multiplier. Nothing that expires
   or builds up during the run is involved.
4. **The minimum charge is scaled by the same factor.** Q-000079 (220 kg) and Q-000081 (140 kg) both
   give 480.51 SEK, while Q-000063 (240 kg) gives 486.92 = 240 × 2.02882. In `quoting.py:35` the
   minimum charge is compared with weight × per-kg *before* any promotion, discount or FX
   (`quoting.py:36-43`). The point where the minimum stops applying, 480.51 / 2.02882 ≈ **236.8 kg**,
   therefore depends only on the GOT-HAM rate in force (`min_charge / per_kg`). It does not depend on
   any later multiplier.
5. **Volume tiers cannot explain it.** The largest tier discount is 6% (`config/settings.json`), and
   tier and agreement discounts are added together (`quoting.py:41`). A tier cannot remove two thirds
   of a price.

## Code paths that turn one update into a ~1/3 price (each confirmed by running the program)

Test run: `cd quoted; timeout 6 python -m quoted`, with synthetic documents dropped into `updates/` and
`inbox/` (script: `<home>\AppData\Local\Temp\claude\s\446829063391\scratchpad\probe.py`).
The service consumed them all; no source or configuration was changed. Every request was 1000 kg on a
1.00 EUR/kg rate unless noted otherwise.

| # | Mechanism | Code | Probe result |
|---|-----------|------|--------------|
| A | **A redelivered promotion is stacked.** `Promotions.add` appends without checking the document id, and `quote` multiplies every active entry. The tariff desk is known to redeliver documents (`tariff.py:19-20`), but only `RateBook.apply` guards against it (`tariff.py:22-25`). | `promotions.py:13-14`, `quoting.py:37-38` | Same promotion `p1`, factor 0.70, delivered 3 times → **343.00** (0.7³ = 0.343, "about a third"). The summary counted it as "3 promotions". |
| B | **A discount below 1 is read as a share, even if Sales meant a percentage.** `discount > 1` decides the unit, so "0.67" (meant as 0.67 %) becomes a 67 % discount. | `agreements.py:15-16`, `quoting.py:41` | Agreement "0.67" → **330.00**; agreement "10" → 900.00 (correct). |
| C | **Promotions have no start date.** `feeds.promotion` reads only `valid_to` (`feeds.py:37-43`), and `active` checks only `valid_to >= now` (`promotions.py:17`). A promotion published ahead of its start applies at once. | as cited | Not probed separately. It follows directly from the two lines cited. |
| D | **The rate's `effective` date is ignored.** It is parsed (`feeds.py:32`) and never read (`tariff.py:16-34`). | as cited | Rate effective 2027-06-01 was used today → 9,000.00. |
| E | **Revisions are compared as text.** `"10" <= "9"` is true, so a newer revision can be rejected as "not newer" and the old one stays. | `tariff.py:23` | Revision "10" after "9" was rejected: summary "1 not newer", price stayed 1,000.00. |
| F | **No sanity check on exchange rates.** Any `per_eur` is stored as delivered. | `fx.py:14-15`, `service.py:55` | Not probed. It follows directly from the lines cited. |

Point 4 above lets you tell these apart once the contract is at hand:

- If NORDVIK's contract for GOT-HAM has **min charge / per kg ≈ 237 kg**, the error is a multiplier
  applied after the base freight: A, B, C or F (promotion, agreement or SEK rate), or a whole wrong
  rate revision (D/E) with the same ratio.
- If the contract ratio is different, the GOT-HAM **rate itself** in memory was wrong (D, E, or a bad
  revision document).

My ranking, which is **inference, not evidence**: A first, then B. A needs nothing unusual, only a
redelivery, which the code itself says happens (`tariff.py:19-20`) and which happened 3 times to rates
in this run ("3 not newer"). Three copies of a 30 %-off promotion land on exactly "about a third". B
needs a sub-1 % discount entered as a percentage, which is plausible but less natural. D and E would
need the old or future GOT-HAM rate to be about a third of the contract rate. F would need an SEK rate
near 3.7 instead of about 11. Nothing points to that.

## What I could not see

- **The update documents themselves** (rates, promotions, agreements, volumes, FX). They were deleted
  on read (`feeds.py:19`) and never logged. Without them I cannot tell which of A–F happened: no
  GOT-HAM promotion ids, no NORDVIK agreement value, no SEK `per_eur`, no GOT-HAM revision strings or
  effective dates.
- **NORDVIK's contract.** I don't have the contracted per-kg rate, the minimum charge or the discount,
  so I cannot compute the exact error factor or check the 236.8 kg ratio.
- **The service's internal state.** It was not logged and is lost now that the service is stopped. A
  restart starts empty (`README.md`), so re-running cannot rebuild it.
- **Whether the other customers are really right.** I relied on the report that they "look right".

To settle it, ask the tariff desk to resend what it published this morning (or check its own export
log) for GOT-HAM promotions, the NORDVIK agreement, SEK and GOT-HAM rate revisions. Then replay those
documents through `updates/` as in the probe above.

## Final answer

NORDVIK's quotes were cut by one constant factor of about 1/3, which entered with the update batch
applied at 11:36:11, on lane GOT-HAM / customer NORDVIK / currency SEK, which only NORDVIK uses. The
service applies update documents without checking them: a redelivered promotion is multiplied in again
(`promotions.py:13-14`, `quoting.py:37-38`; 0.7 three times = 0.343), a discount below 1 is taken as a
share instead of a percentage (`agreements.py:16`), and start/effective dates are ignored. The deleted
update files would show which one fired; redelivery stacking of a GOT-HAM promotion is the most likely
cause, but that is inference, not observed.
{% endraw %}
