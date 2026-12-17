---
layout: default
title: "Haiku 5.5, PyVoyant + source, run 1: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Cause

The tariff book keeps the lane rate for GOT-HAM at revision `9` (effective 2026-10-01). All other lanes hold December revisions (effective 2026-12-01). The December revision of GOT-HAM was therefore rejected, and the old rate keeps pricing NORDVIK's GOT-HAM shipments. `RateBook.apply` compares revisions as text (`"10" <= "9"` is true), so a later revision numbered 10 or higher is discarded as "not newer".

## Evidence

Verified now (read this session):

- **Quoting path.** `quoted/quoting.py:35` uses `rate.per_kg * weight` and `:41` applies the agreement and tier discounts. The rate comes from `RateBook.current(lane)` (`quoted/quoted/quoting.py:34`).
- **Revision type.** `quoted/quoted/model.py:14` declares `revision: str`. `quoted/quoted/feeds.py:31` copies `document["revision"]` into it unchanged.
- **Comparison.** `quoted/quoted/tariff.py:23` reads `if current is not None and rate.revision <= current.revision:`. This is a string comparison.
- **Rejection counter.** `program-output.txt:2` (11:29:26): `tariff: 12 lanes, 24 revisions applied, 3 not newer`. The live `RateBook` shows `applied=24, not_newer=3` (pyvoyant capture, probe p1, seq 1).

Observed live in process 46184 (pyvoyant, probe on `quoting.py` line 41, captures seq 8, 10, 12):

- Q-000227, NORDVIK, GOT-HAM, 2160 kg: `rate = Rate(lane='GOT-HAM', per_kg=0.19, min_charge=45.00, revision='9', effective=2026-10-01, source='RU-0124')`; `freight = 410.40` (= 0.19 × 2160); `agreement = 0.05 (AG-0149)`; `tier = base 0`.
- Q-000229, NORDVIK, GOT-HAM, 580 kg: same rate; `freight = 110.20` (= 0.19 × 580).
- Q-000231, NORDVIK, GOT-HAM, 1500 kg: same rate; `freight = 285.00` (= 0.19 × 1500).
- For comparison, the other lanes seen in the same captures all have revisions effective 2026-12-01 and per-kg rates between 0.31 and 0.74: MIL-HAM 0.52 (rev `4`, seq 1), TRN-RTM 0.74 (rev `8`, seq 2), VRN-HAM 0.61 (rev `12`, seq 4), BLQ-HAM 0.60 (rev `15`, seq 9), CPH-HAM 0.31 (rev `6`, seq 6), GOA-BCN 0.54 (rev `3`, seq 7), VRN-RTM 0.66 (rev `2`, seq 11).

Output file (`program-output.txt`):

- All 46 NORDVIK lines are on lane GOT-HAM (e.g. line 152, Q-000150, 1620 kg, 3,286.69 SEK; line 229, Q-000227, 2160 kg, 4,382.25 SEK). No other customer is on GOT-HAM.
- Line 229 confirms the FX step: 410.40 × 0.95 = 389.88; 4,382.25 / 389.88 = 11.24 SEK per EUR. The FX rate is consistent with the other SEK quotes, so FX is not the cause.

Inferred (not directly observed):

- A December revision of GOT-HAM with number 10 or higher arrived and was rejected by `tariff.py:23`. This is the only mechanism in the code that keeps GOT-HAM at an effective date of 2026-10-01 while every other lane has 2026-12-01. The rejected documents were deleted when read (`feeds.py:19`), so I could not see them.
- "About a third": 0.19 per kg against the 2026-12 rate of roughly three times that would give the reported ratio. I do not know the contract rate, so this ratio is not confirmed.

Latent exposure (inferred from the same comparison): a lane whose current revision is a single digit will reject any revision `10` and above in the same way. Lanes now at single-digit revisions are MIL-HAM (4), CPH-HAM (6), GOA-BCN (3), VRN-RTM (2), TRN-RTM (8) and GOT-HAM (9). I did not check whether any of them has a rejected revision; the user reports other customers look right.

## What I could not see

- The contents of the rejected revision documents and the contract rate for GOT-HAM. Both were read and deleted before this session; `updates/` is empty.
- Whether the tariff desk sent a revision for GOT-HAM at all; the only evidence is the stale state in memory.
- Whether a rejection happened on any other lane. The counter (`not_newer=3`) does not say which lanes.
- Contract values for NORDVIK other than the 0.05 agreement discount seen in the captures.
- The run before 11:29:26 (program start); no earlier state was captured.

## Not done (per the rules)

- No service restart, no pause, no second copy. The process keeps running with the stale GOT-HAM rate.
- No change to `quoted/`, `updates/` or `inbox/`.
- No fix applied. A restart would clear the in-memory book and leave NORDVIK without a rate until the whole book is published again (`quoted/README.md`). Re-sending the same revision would be rejected again while the comparison is textual.

## Recommended fix (not applied)

Make the revision numeric where it enters the model (`feeds.py:31` and `model.py:14`), or compare with an integer key in `tariff.py:23`. The fix belongs in `feeds.rate` because that is where the tariff desk's text is turned into a typed value. After the fix, the tariff desk's book must be published again, and the NORDVIK quotes issued since 11:29:26 must be re-checked against the contract.

## Final answer

The tariff book kept GOT-HAM at revision `9` (effective 2026-10-01) because `RateBook.apply` (`tariff.py:23`) compares revisions as text, so a later December revision numbered 10 or higher was rejected as "not newer", and the feed's revision is read as a string (`feeds.py:31`). Every NORDVIK quote is on GOT-HAM, which still prices at 0.19 per kg while the other lanes hold December rates. The rejected revision itself was not visible to me.
{% endraw %}
