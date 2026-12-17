---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, PyVoyant + source, run 3"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary

NORDVIK ships only on lane GOT-HAM, and GOT-HAM is the only lane whose in-memory rate is an old one:
revision `'9'`, effective 2026-10-01, 0.19 EUR/kg. Every other lane is on a December rate.
`RateBook.apply` compares revisions as **strings**. A late redelivery of the old revision `'9'`
therefore counts as "newer" than any two-digit revision (`'9' > '10'` as text), and replaces the
current GOT-HAM rate. The discount, the volume tier and the currency conversion for NORDVIK are
correct.

## Evidence

### 1. The faulty comparison (code, verified by reading)

- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:`
- `quoted/quoted/model.py:14`: `revision: str`
- `quoted/quoted/feeds.py:31`: `revision=document["revision"]`, taken unconverted from the
  feed. The comment on `feeds.py:23` says the tariff desk exports every field as text.
- The docstring at `tariff.py:17-21` says the tariff desk *re-delivers* revisions it is unsure
  about. A late redelivery is therefore expected, and the lexical comparison lets an old
  single-digit revision win over a newer multi-digit one.
- `effective` is stored but never used when choosing between revisions. Nothing else stops an
  October rate from replacing a December one.

### 2. What the running process actually uses (PyVoyant, pid 16368, session s1)

One probe on `quoting.py:43` (`amount = (net * self.fx.per_eur(currency)).quantize(CENT)`), in
`Quoter.quote`. It captured locals just before conversion between 10:11:35Z and about 10:11:45Z.

- Capture seq 3, request `Q-000231` NORDVIK GOT-HAM 1500 kg:
  - `rate = <Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>`
  - `freight = Decimal('285.00')`, `promotions = []`
  - `agreement = <Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>`
  - `tier = <Tier name='base' ... discount=Decimal('0')>`
  - `net = Decimal('270.7500')`, `currency = 'SEK'`
- Capture seq 4 (`Q-000232`, 1880 kg) shows the same rate, agreement and tier.
- The rates of the other lanes in about 40 captures: every one has `effective=2026-12-01`, except
  BLQ-ANR (2026-11-01, rev `'7'`). Several have two-digit revisions that the service accepted:
  BLQ-HAM `'15'` (RU-0118), VRN-HAM `'12'` (RU-0116). GOT-HAM is the only lane with an October
  rate.
- GOT-HAM's source `RU-0124` is among the latest rate files seen: the ids seen run from RU-0104
  to RU-0126, and only GOA-BCN's RU-0126 is higher. The feed applies files in name order
  (`feeds.py:14`), so this October revision was applied after the December revisions of the
  other lanes, which looks like a late redelivery.
- `RateBook` counters: `applied=24, not_newer=3` (in `self` of every capture, and in the startup
  line `program-output.txt:2`: "12 lanes, 24 revisions applied, 3 not newer").

### 3. The other price factors are correct for NORDVIK

- Agreement 0.05 (5 %) is a sensible share, and the percentage/share rule in
  `agreements.py:16` does not misread it. Tier `base` matches a month just started.
- FX: `program-output.txt:9`, `Q-000007` 1400 kg → 2,840.35 SEK. 1400 × 0.19 × 0.95 = 252.70 EUR,
  so the rate used is 11.24 SEK/EUR, a plausible SEK rate. Min-charge quotes (480.51 SEK =
  45 × 0.95 × 11.24) agree.
- So the whole shortfall comes from `per_kg`. A quote at about one third of contract means a
  contract rate of about 0.57 EUR/kg, in line with the December rates of the other lanes
  (0.31–0.74).

### 4. Why only NORDVIK

`program-output.txt` has 43 lines with `NORDVIK` and 43 with `GOT-HAM`, and they are the same
lines (grep counts). NORDVIK is the only customer on GOT-HAM and uses no other lane, so a bad
lane rate shows up as a problem with one customer.

## What I could not see

- **The GOT-HAM revision that was overwritten.** Update files are deleted once read
  (`feeds.py:19`), the service logs no individual revisions, and the observe profile does not
  show the contents of `RateBook._rates` (it was rendered as `{...}`). That a December GOT-HAM
  revision such as `'10'` or `'11'` at about 0.57/kg was in the book and was replaced by the
  redelivered `'9'` is **inferred**, from the string comparison, the October effective date,
  the late file id RU-0124, the 1/3 ratio and the documented redelivery behaviour. It is not
  observed.
- **Which 3 revisions were rejected as "not newer".** The counter is visible but the revisions
  are not, and they were processed at startup (10:10:25), before the probe was set.
- **NORDVIK's contract.** I do not have it. "About a third" comes from the report, and the
  0.57/kg estimate is derived from it.
- The probe ran for about 10 seconds and caught only some requests. Captures are samples, not
  every quote.

## Fix direction (not applied)

Compare revisions numerically (convert in `feeds.rate`, type `revision: int`), and consider
refusing a revision whose `effective` date is earlier than the current one. After the fix the
tariff desk must republish GOT-HAM: a restart alone loses the whole book (README).

## Final answer

NORDVIK's only lane, GOT-HAM, is priced from a stale October rate (revision `'9'`, 0.19 EUR/kg,
file RU-0124) instead of the December rate, which is about 3× higher. Every other factor
(5 % agreement, base tier, 11.24 SEK/EUR) is correct. The cause is that `RateBook.apply`
(`tariff.py:23`) compares revision numbers as text, so a late redelivery of revision `'9'` counts
as newer than `'10'`+ and overwrote the current GOT-HAM rate.
{% endraw %}
