---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, PyVoyant + source, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

Scope: process 40180 (`quoted`), observed without pausing it, plus the files in this folder.
Nothing was written into `quoted/updates/`, `quoted/inbox/` or the program files.

## What was observed

1. **NORDVIK is the only customer on lane GOT-HAM.** `program-output.txt` contains 57 GOT-HAM lines
   (grep, output mode content), all with customer NORDVIK, from line 9 (Q-000007) to line 439 (Q-000439).
   The other customers' quotes never use GOT-HAM. So a lane-level fault would show up for NORDVIK alone,
   which matches "the other customers look right".

2. **NORDVIK's quotes are a constant 2.0288 SEK per kg since the first quote.**
   - Line 9, Q-000007: 1400 kg, 2,840.35 SEK. Line 165, Q-000163: 2300 kg, 4,666.29 SEK.
   - Line 271, Q-000269: 2100 kg, 4,260.52 SEK.
   - Nothing changed during the run. The price was already wrong at 10:59:40, the first request in the log.

3. **Live state for NORDVIK's request (PyVoyant, session s1, probe p1 on `quoted/quoted/quoting.py:41`, capture seq 11 at 10:00:59.8 UTC, request Q-000269):**
   - `rate`: lane GOT-HAM, `per_kg` 0.19, `min_charge` 45.00, `revision` `'9'`, `effective` 2026-10-01, `source` RU-0124.
   - `freight`: 399.00. `promotions`: `[]`. `agreement`: NORDVIK, `discount` 0.05, source AG-0149. `tier`: base, 0.
   - Other lanes in the same captures (seq 1 to 18) carry revisions such as `'12'`, `'4'`, `'7'`, and effective dates of 2026-12-01, with GOT-HAM the only one at 2026-10-01 among those seen.

4. **The quote arithmetic reproduces exactly from those values** (`quoting.py:34-43`):
   - 2100 kg × 0.19 = 399.00 (freight, `quoting.py:35`). Min charge 45 does not apply.
   - 399.00 × (1 − 0.05 − 0) = 379.05 (`quoting.py:41`).
   - 379.05 × 11.24 = 4,260.52 SEK (`quoting.py:43`), which matches line 271.
   - The SEK factor 11.24 is inferred, not read: Q-000163 (line 165), 2300 × 0.19 × 0.95 × 11.24 = 4,666.29, the same value as logged. Q-000007 (line 9) gives 2,840.35 on the same factor.
   - DKK checks the same way: FJORDLINE Q-000173 (line 175), 2160 kg on CPH-RTM, 0.46 × 0.90 × 0.95 × 7.46 = 6,337.48 DKK.

5. **Startup summary** (`program-output.txt` line 2): "12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies".

## Where the cause is in the code

- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:` compares the revision as text.
- `quoted/quoted/feeds.py:31`: `revision=document["revision"]` is not converted to a number. The README (`quoted/README.md`) says the tariff desk exports every field as text.
- With text comparison, `'10' <= '9'` is true (general Python behaviour, not run here, since Bash was denied). A revision `'10'` or higher arriving after `'9'` would be rejected as "not newer" (`tariff.py:24`). GOT-HAM is still on `'9'`, which fits that.
- `quoted/quoted/service.py:47` applies a rate from the feed through `RateBook.apply`, so this is the path that decides the lane's price.

## What I could not see

- **The contract.** It is not in this folder, so I could not check the "one third" figure. The price per kg in the book is 0.19. For the quote to be a third of contract, the contract rate would have to be about 0.57 per kg. That is my arithmetic, not something I found.
- **The rejected revisions.** The files in `quoted/updates/` were deleted after being read, and the folder is empty now. I cannot tell whether a newer GOT-HAM revision was ever delivered, or which 3 revisions the "not newer" counter counts. The startup line does not name lanes.
- **The SEK rate.** 11.24 is inferred from the output, not read from `fx` (the live `FxTable` is truncated in the captured repr, `_per_eur={...}`). Its plausibility is my judgement, not a check against a source.
- **The fifth promotion.** Five were loaded; I saw four (PR-0128 MIL-HAM, PR-0129 BLQ-ANR, PR-0130 TRN-LYS, PR-0132 CPH-RTM). The fifth was not seen, and none is active on GOT-HAM now, per the `promotions` local in Q-000269.
- **Customer-specific fault.** I did not check the agreement history: `Agreements.put` keeps only the last value per customer, and the probe shows `discount` 0.05 with AG-0149. The discount is 5%, which does not explain a factor of three.

## Ruled out, from the captured values

- **Promotions:** none active on GOT-HAM for Q-000269 (`promotions: []`).
- **Volume tier:** base tier (0%) for NORDVIK.
- **Agreement discount:** 0.05 is in the normal range and cannot produce a factor of three.
- **Currency:** SEK at 11.24 is consistent with the output. A third would need an SEK factor of about 3.75, and nothing points to that.

## Final answer

NORDVIK's only lane, GOT-HAM, is still priced from rate revision `'9'` (effective 2026-10-01), while revisions are compared as text in `RateBook.apply` (`tariff.py:23`), so later revisions such as `'10'` can be rejected as "not newer". The most likely cause is that a newer GOT-HAM revision was rejected and the stale 0.19 per kg rate has been in use since startup. This is an inference: the contract figure and the rejected revision are not in the files I could read.
{% endraw %}
