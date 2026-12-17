---
layout: default
title: "Haiku 5.5, source and output only, run 2: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

Status: **the cause is not determined from this folder.** I narrowed it to a short list of
NORDVIK-specific inputs and code paths, but the values that would settle it were consumed when
the service read them and are not in the folder.

## What the output shows

All line numbers below refer to `program-output.txt`.

1. **NORDVIK's price is a constant rate times weight, with a minimum charge.** Every NORDVIK quote
   on GOT-HAM above the minimum gives the same SEK per kg:
   - Q-000007, line 9: 1400 kg, 2,840.35 SEK → 2.02882 SEK/kg
   - Q-000017, line 19: 1640 kg, 3,327.26 SEK → 2.02882 SEK/kg
   - Q-000064, line 66: 2260 kg, 4,585.13 SEK → 2.02882 SEK/kg
   - Q-000096, line 98: 1880 kg, 3,814.18 SEK → 2.02882 SEK/kg

   The minimum charge is 480.51 SEK: Q-000079 (line 81, 220 kg) and Q-000081 (line 83, 140 kg)
   both give 480.51 SEK, while 220 kg × 2.02882 would be about 446 SEK. The price is therefore
   `max(per_kg × kg, min_charge) × factor`, with one fixed factor for the whole day. Nothing
   changes over time, so the cause is not a time-based rule (promotion expiry, month roll-over).

2. **Other customers show a per-customer factor on shared lanes, and it is consistent.**
   - MIL-MUC: BRENNER 0.4224 EUR/kg (line 14) vs ALBATROS 0.4070 EUR/kg (line 6). Ratio 1.0378.
   - VRN-HAM: BRENNER 0.5856 EUR/kg (line 30) vs ALBATROS 0.5643 EUR/kg (line 33). Ratio 1.0378.

   The same ratio on two lanes means a customer-level multiplier (agreement and tier) is applied
   after the lane rate. NORDVIK's own lane, GOT-HAM, is used by NORDVIK only, so a lane-level
   error and a NORDVIK-level error look identical in this output.

3. **Startup summary, line 2:** `12 lanes, 24 revisions applied, 3 not newer; 5 promotions;
   9 agreements; 9 volumes; 3 currencies`. Nothing in it points at NORDVIK.

4. **Currency:** NORDVIK is quoted in SEK (line 9 and after). `config/customers.json` line 10 maps
   NORDVIK to `SEK`, and `quoting.py:42` reads it. The SEK rate itself is not visible.

## What the code does with NORDVIK's inputs

Price path, `quoted/quoting.py:33-45`:
`freight = max(rate.per_kg × kg, min_charge)` (l.35), × each active promotion factor (l.37-38),
× `(1 - agreement.discount - tier.discount)` (l.41), × `fx.per_eur(currency)` (l.43).

Three NORDVIK-specific inputs feed that path. Each can produce a factor of about one third, and
I could not confirm any of them:

- **A. Agreement discount, `quoted/agreements.py:16`.** The line is
  `share = discount / 100 if discount > 1 else discount`. A discount typed as a percentage of
  1 or less is read as a share. Probe run (scratchpad `probe.py`, part b): `"0.5"` stored as 0.5,
  `"0.65"` stored as 0.65, `"1"` stored as 1 (100% off), `"1.5"` stored as 0.015. For this to
  give a third, the contract discount would have to be about 0.67% and typed as `0.67`. A
  normal contract percentage does not produce a third. This is a narrow match, but it is the only
  path that is customer-specific by construction.

- **B. Promotions, `quoted/promotions.py:13-17` and `quoted/feeds.py:37-43`.** Promotions are keyed
  by lane, not customer, and `Promotions.add` does not deduplicate (RateBook does, `tariff.py:16-28`,
  Promotions does not). Probe run part c: the same promotion added twice with factor 0.5 gives
  0.25, so a duplicate delivery multiplies the discount. A third needs two factors whose product
  is about 0.33 (for example 0.5 and 0.67, or 0.577 twice). Neither is observed.

- **C. Tariff revision, `quoted/tariff.py:23` and `quoted/feeds.py:26-34`.** `revision` is a text
  field and is compared as text. Probe run part a: revision `"9"` kept over `"10"`
  (`apply` returned False and the book kept per_kg 1.0, revision 9). If the GOT-HAM lane held a
  stale revision, its rate would be wrong for NORDVIK alone (the only GOT-HAM customer). The
  `effective` date is also never checked (`tariff.py` never reads `Rate.effective`), so a
  not-yet-effective revision would be applied immediately.

I also checked the SEK conversion: `fx.py:14-21` and `quoting.py:43` look correct. A wrong SEK
rate, however, is still possible, and would appear exactly as a constant factor on NORDVIK only.

## What I could not see

- **The update files.** `feeds.handed_over` deletes each file after reading it (`feeds.py:19`).
  `quoted/updates/` and `quoted/inbox/` are now empty. So the NORDVIK agreement discount, the SEK
  rate, the GOT-HAM rate and revision strings, the promotions, and the month-to-date volumes are
  not in the folder.
- **The contract.** I do not have NORDVIK's contract figures, so I cannot say what the expected
  price is or which factor is wrong.
- **Whether the GOT-HAM lane rate is right.** No other customer uses GOT-HAM, so there is no
  comparison for its base rate.
- **A run with real data.** I did not run the service on synthetic files. With the folders empty
  it would only print `quoted started`. The probe script above exercises the code paths directly.
- **Stale bytecode.** I checked the `__pycache__` headers: source size and mtime match the `.py`
  files for all 11 modules, so the cache is not a different version.

## What would settle it

1. The NORDVIK agreement record as it was handed over: the `discount` value and its `id`.
2. The GOT-HAM rate record (`per_kg`, `min_charge`, `revision`, `effective`) and any promotion
   record for GOT-HAM.
3. The SEK `per_eur` record.

With those three, the factor can be computed exactly: 2.02882 SEK/kg = `per_kg` × promotions ×
(1 - discount - tier) × SEK per EUR. Comparing it to the contract shows which term is wrong.

## Final answer

The cause is not determined from this folder. NORDVIK's quotes apply one fixed factor to a
single rate (2.02882 SEK/kg, minimum 480.51 SEK), and that factor is NORDVIK-only in this output.
The candidates are the agreement discount (`agreements.py:16`), a duplicated or stacked lane
promotion (`promotions.py:13-14`), and a textual revision comparison (`tariff.py:23`), and the
update files that would confirm one of them were deleted when read.
{% endraw %}
