---
layout: default
title: "Haiku 5.5, PyVoyant + source, run 3: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

Basis key: **verified** = read in this session (file, output, or PyVoyant call); **inferred** = deduced from the evidence, not observed directly; **not checked** = needs data I could not see.

## Cause (inferred from verified evidence)

NORDVIK's lane GOT-HAM is priced from an October revision (`'9'`, effective 2026-10-01) that the service never replaced. The December revision that the tariff desk sends for this lane was almost certainly refused, because `RateBook.apply` compares revision numbers as strings, so `'10'` is treated as older than `'9'`.

## Evidence

1. **Revision strings are compared lexicographically.** `quoted/quoted/tariff.py:23` runs `if current is not None and rate.revision <= current.revision:`. `quoted/quoted/feeds.py:63` passes `document["revision"]` through unchanged (no `int()`), and `quoted/quoted/model.py:122` types it as `str`. I ran `python -I -c "print('10' <= '9')"`: it printed `True`. So a revision `'10'` is refused whenever `'9'` is held. Verified.

2. **The lane is held at revision `'9'`, dated October.** PyVoyant `get_captures`, probe on `quoting.py:43` (session s1, capture seq 11, 2026-12-17T10:39:53.503Z), request Q-000245, NORDVIK, GOT-HAM, 360 kg: `rate = <Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>`. Every other lane captured in the same probe (seq 2, 4, 6, 7, 8, 10, 12) is effective 2026-12-01 with a revision string of one or two digits (for example VRN-HAM `'12'`, TRN-RTM `'8'`, MIL-HAM `'4'`). GOT-HAM is the only lane still on an October effective date. Verified.

3. **The arithmetic matches the captured rate, with no other factor.** Same capture: `freight = Decimal('68.40')` (= 0.19 × 360, floor 45 not reached), `promotions = []`, `agreement = <Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>`, `tier = base, discount 0`, `net = Decimal('64.9800')` (= 68.40 × 0.95). Verified.

4. **The printed price follows from that net.** `program-output.txt` line 247: `11:39:53 Q-000245 NORDVIK GOT-HAM 360 kg 730.38 SEK`. 730.38 / 64.98 ≈ 11.24 SEK per EUR, the implied FX factor. Verified as arithmetic from output; the FX table entry itself was not read directly.

5. **The refusal counter is non-zero from startup.** Service started at 11:38:37; `program-output.txt` line 2: `tariff: 12 lanes, 24 revisions applied, 3 not newer`. A live `RateBook` in the probe capture shows `applied=24, not_newer=3`. Verified. This is consistent with refused revisions, but does not show which ones were refused.

6. **Other customers are not affected through this path.** Only GOT-HAM is stale among the lanes captured (seven distinct lanes in the probe). The other customers' lanes are on December revisions, which fits the report that their quotes look right. Inferred from item 2; I did not check every lane in the tariff.

## What I could not see

- **The refused update.** `feeds.handed_over` deletes each file after reading it (`feeds.py:51`), and `quoted/updates/` is empty. I cannot confirm that the tariff desk sent a revision `'10'` for GOT-HAM, or what its `per_kg` was.
- **The "a third" ratio.** The contract is not in this folder, so I cannot confirm the contract rate. A third would imply a December rate of roughly 0.57 EUR/kg (0.19 ÷ ⅓), which is only a back-of-envelope figure, not a fact.
- **The breakdown of the 3 "not newer".** Some may be duplicate deliveries (the intended case in `tariff.py:17-20`) and some may be the string-comparison case. Not determinable from the output.
- **Whether the agreement (AG-0149, 0.05) matches the contract.** Stored value is 0.05, as the probe shows. Its correctness against the contract is not checked.

## Other risks seen (not the cause of NORDVIK's error)

- The same comparison will refuse any lane that moves from a single-digit to a two-digit revision while a single-digit one is held (for example TRN-RTM `'8'`, CPH-HAM `'6'`), when the desk next sends `'10'` or higher. Inferred from item 1; not observed.
- `agreements.py:25` (`share = discount / 100 if discount > 1 else discount`) treats a discount of exactly 1 as a share (100 %). Entering "1" meaning 1 % yields a free shipment. Read from code; not observed in output.

## Final answer

The GOT-HAM lane (NORDVIK's lane) is still priced from the October revision `'9'`, because `RateBook.apply` compares revision strings, so the December revision `'10'` was refused as "not newer". The service therefore quotes at the stale 0.19 EUR/kg, which, combined with 5 % discount and the SEK rate, gives the low SEK price. The contract rate and the exact refused revision are not visible from this folder, so the "one third" figure is not confirmed.

## Session

PyVoyant session s1 on pid 40544 is closed (`close_session` returned "closed"). The one probe I set (p1, `quoting.py:43`) ended at its 30-capture limit and is no longer installed. The service was not stopped, restarted or altered, and no file in `quoted/` was changed.
{% endraw %}
