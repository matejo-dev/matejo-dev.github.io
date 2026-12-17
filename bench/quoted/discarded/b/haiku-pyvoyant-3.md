---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, PyVoyant + source, run 3"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Cause

NORDVIK prices on lane GOT-HAM use a per-kg rate of 0.19 from revision 9, dated 2026-10-01. Every other lane in the running book carries a revision effective 2026-12-01. The December revision for GOT-HAM never replaced the October one. NORDVIK is the only customer quoted on GOT-HAM in the log, which is why only its quotes are wrong.

## Evidence

Read from the running process (pid 29944, PyVoyant session `s1`, observe profile, no pause):

- Probe on `quoted/quoting.py` line 41, captures at 10:11:16.787Z (seq 7), request Q-000212: `rate = <Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=2026-10-01, source='RU-0124'>`. The same rate appears in the seq 8 capture of line 43.
- Same probe, seq 9 (Q-000213, DELTAFRUIT, GOA-BCN): `rate` is `per_kg=0.54`, `revision='3'`, `effective=2026-12-01`. The other lanes sampled (MIL-HAM, TRN-LYS, BLQ-HAM, VRN-RTM, GOA-BCN) carry December revisions.
- Probe on line 41, seq 7: `freight = Decimal('421.80')` = 2220 kg × 0.19, `agreement = <Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>`, `tier = base`, `promotions = []`.
- Probe on line 43, seq 8: `net = Decimal('400.7100')` = 421.80 × 0.95, `currency = 'SEK'`.
- Log (`program-output.txt`): Q-000033, NORDVIK, GOT-HAM, 2220 kg → 4,503.98 SEK. 4503.98 / 400.71 ≈ 11.24 SEK per EUR. The SEK conversion is consistent with the net amount. The FX table is not the cause.
- Log, minimum charge: Q-000120, 400 kg → 811.53 SEK. 400 × 0.19 = 76 > 45, and 76 × 0.95 × 11.24 ≈ 811.5. Consistent again, so the freight formula in `quoting.py` line 35 behaves as written.
- The agreement discount is 5%. It cannot account for a one-third shortfall: at most it removes 5% of the price.
- Tier and promotions do not apply to NORDVIK on this lane (`tier` base, no promotion on GOT-HAM).

Code, read with the Read tool:

- `quoted/quoted/tariff.py` line 23: `if current is not None and rate.revision <= current.revision:`. `revision` is a `str` in `quoted/quoted/model.py` line 14, and `quoted/quoted/feeds.py` line 30 passes `document["revision"]` through without converting it. The comparison is therefore lexical. In Python `"10" <= "9"` is `True`, so a revision `"10"` (or any two-digit revision after `"9"`) would be refused as "not newer" against the stored `"9"`. The same applies to any revision that sorts before the one held, such as `"4"` vs `"15"`.
- `quoted/quoted/tariff.py` lines 24–25: a refused revision only increments `not_newer`. Nothing is logged for it.
- `quoted/quoted/service.py` line 65: the startup report shows `24 revisions applied, 3 not newer`. The live book still shows `applied=24, not_newer=3` in the probe captures, so no revision has been applied or refused since startup.

## What I could not see

- The contract rate for NORDVIK. I did not read it. The one-third figure is the customer's statement, and I inferred the correct GOT-HAM rate from it (about 0.57 per kg). I did not confirm it.
- The December GOT-HAM revision itself. `updates/` and `inbox/` are empty and I was not allowed to write there, and the update files are deleted once read. The file and its `revision` value are not visible, so I cannot confirm that it was sent or that its `revision` is `"10"` or higher.
- Whether the 3 refused revisions at startup include the GOT-HAM one. The count is visible; the revisions are not.
- Why the revision was sent with a revision string that sorts below `"9"`: whether the tariff desk uses `"10"`, `"09"` or another format. Not visible.
- The rate, if any, that the lexical comparison would have kept for other lanes. Other lanes show December rates, so for them the comparison did not block a newer revision.

I did not trigger the code path: `tariff.py` line 23 runs only when a new revision arrives, and I could not place one without writing to `updates/`.

## Final answer

NORDVIK's GOT-HAM rate is the October revision (0.19 EUR/kg, revision `'9'`) because `RateBook.apply` compares revision strings lexically (`tariff.py` line 23; `feeds.py` line 30 leaves `revision` as text), so a December revision whose string sorts below `'9'`, such as `'10'`, is refused as not newer and nothing reports it. The one-third shortfall comes from that stale rate; the agreement (5%), tier, promotions and SEK conversion check out in the captures.
{% endraw %}
