---
layout: default
title: "Discarded first batch (5 runs): Opus 5.5, source and output only, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes are about a third of the contract price

## Summary

The artifacts left behind are enough to pin down **where** in the pricing chain the error sits
and **when** it got in. They are not enough to name the single input that caused it. Every input
the service priced with (rate revisions, promotions, agreements, volumes, exchange rates) came in
as a file in `updates/`, and the service deletes each file as it reads it
(`quoted/quoted/feeds.py:19`, `path.unlink()`). It never logs the values it loaded. The deciding
evidence (NORDVIK's agreement, the GOT-HAM rate revisions, the SEK exchange rate, any GOT-HAM
promotion) is therefore gone. Below I separate what the output proves from what it only suggests.

## How a quote is computed (verified by reading the source)

`quoted/quoted/quoting.py:34-43`:

```
freight = max(rate.per_kg * weight_kg, rate.min_charge)          # line 35
freight *= promotion.factor   for each active promotion on lane    # lines 36-38
net     = freight * (1 - agreement.discount - tier.discount)       # line 41
amount  = net * fx.per_eur(customer currency)                      # line 43
```

A quote that is 3x too low means one of these inputs is wrong for NORDVIK by a factor of about 3.

## What the output proves

1. **All pricing state was loaded once, at startup, before the first quote, and never changed.**
   `Service.run` prints the `tariff:` line every time `take_updates()` applied at least one
   document (`quoted/quoted/service.py:37-38`). `program-output.txt` has exactly one such line
   (line 2, `10:41:16`: 12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements;
   9 volumes; 3 currencies). It comes before the first quote (line 3, `10:41:17`). Nothing arrived
   after that.

2. **The error is a constant factor, the same on every NORDVIK quote.** Amount divided by weight
   (computed this session):

   | Quote | kg | SEK | SEK/kg |
   |---|---|---|---|
   | Q-000007 (line 9) | 1400 | 2,840.35 | 2.02882 |
   | Q-000017 (line 19) | 1640 | 3,327.26 | 2.02882 |
   | Q-000063 (line 65) | 240 | 486.92 | 2.02883 |
   | Q-000083 (line 85) | 440 | 892.68 | 2.02882 |
   | Q-000099 (line 101) | 2380 | 4,828.59 | 2.02882 |
   | Q-000079 / Q-000081 (lines 81, 83) | 220 / 140 | 480.51 | min charge |

   Every NORDVIK quote over the minimum charge has the same rate per kg, from the first quote to
   the last (Q-000120, line 122). This rules out anything that changes during the run:
   - a volume tier being crossed (`quoting.py:40,44`; tiers in `config/settings.json` are worth
     at most 6% anyway, so they cannot produce a factor of 3);
   - a promotion expiring (`promotions.py:17`);
   - a late update (point 1).

3. **The service had no FX fault that raised an error.** SEK was in the FX table: there are no
   `rejected: no currency` lines, which `service.py:75-77` would have printed. The "3 currencies"
   are EUR, built in (`fx.py:12`), plus SEK and DKK.

4. **NORDVIK is the only customer on lane GOT-HAM and the only one quoted in SEK**
   (`config/customers.json`; every GOT-HAM line in the output is NORDVIK). So the output alone
   cannot say whether the fault belongs to the customer (agreement), the lane (rate, promotion)
   or the currency (FX). Each would show up as "only NORDVIK is wrong".

## Candidate causes, and how well the evidence fits each

Each item names a real weakness in the code (verified by reading, and where noted by running it).
Each could produce a constant 3x undercharge limited to NORDVIK. None can be confirmed, because
the input values were deleted.

**A. The agreement discount was misread: a percentage below 1 was taken as a share.**
`agreements.py:15-16` guesses the unit: `share = discount / 100 if discount > 1 else discount`.
A discount that sales entered as a percentage under 1 (for example `0.67`, meaning 0.67%) is kept
as a 67% discount. That leaves `1 - 0.67 = 0.33` of the price, which is "about a third". Running
it this session (`python -B -c ...` calling `Agreements.put`): `12.5 -> 0.125`,
`0.125 -> 0.125`, `0.7 -> 0.7`, `1 -> 1`. So `0.7` gives a 70% discount and `1` gives 100%.
This is the only candidate where an ordinary, plausible entry by a person gives a factor of
about 3 with no other mistake needed. It also matches the complaint, which compares the quotes
against NORDVIK's *contract*. I rank it **most likely, not proven**.

**B. The SEK exchange rate was wrong.** `service.py:55` / `fx.py:14-15` store whatever
`per_eur` arrives, with no check. A value near 3.7 instead of about 11 would explain the quotes.
No code path in the service would produce that value. Swapping EUR and SEK would give a factor
of about 1/120, not 1/3. Possible only through bad upstream data.

**C. A GOT-HAM promotion was stacked.** `promotions.py:13-14` appends every promotion file,
with no check for duplicates. Rate revisions do get one (`tariff.py:19-25`, whose docstring says
the tariff desk re-sends files when unsure). Running it this session: adding the same promotion
twice leaves 2 active. They multiply at `quoting.py:37-38`. Getting to 1/3 needs, for example, a
factor of about 0.58 applied twice. Possible, but needs a specific promotion I cannot see.

**D. A stale or wrong GOT-HAM rate was in force.** `tariff.py:23` compares `revision` as a
**string** (`model.py:14`, `revision: str`). Running it this session: revision `"10"` arriving
after `"9"` is rejected as not newer. The startup line reports 3 revisions "not newer". If one of
them was the newer GOT-HAM rate, the older one stayed in force. That explains the quotes only if
the old rate was about a third of the new one, which I cannot check.

### One weak clue that points toward the rate (D) rather than A, B or C

A, B and C (and the volume tier) all multiply `per_kg` and `min_charge` by the same factor, so
they leave the weight where the minimum charge stops applying unchanged. For GOT-HAM that weight
is `480.51 / 2.02882 = 236.8 kg`. For every other lane, the minimum charge never applied, even at
the lightest weight quoted: 120 kg on TRN-RTM (Q-000009), 140 kg on BLQ-HAM (Q-000015), 160 kg on
TRN-LYS and MIL-HAM, 180 kg on GOA-BCN, MIL-MUC and VRN-RTM, 200 kg on CPH-HAM. So on those lanes
that weight is below 120–200 kg. If only GOT-HAM's `per_kg` were 3x too low, the true weight
would be about 79 kg, in line with the other lanes. A long lane may simply have a higher minimum,
so this is a hint, not evidence, and I do not let it override the ranking above.

If D is the cause, the small NORDVIK shipments charged the minimum (Q-000079, Q-000081) are off
by less than a third: 140 kg would be about 852 SEK instead of 480.51. The customer's "about a
third" fits most of its quotes either way, because most are well above 440 kg.

## What I could not see

- **The update documents themselves.** They were deleted on read (`feeds.py:19`), and none
  remain in `quoted/updates/` (it holds only `.keep`, checked this session). This is the
  information that would settle A to D: the NORDVIK `agreement.discount` as sent, the GOT-HAM
  `rate` documents and their `revision` strings, the SEK `fx.per_eur`, and the GOT-HAM
  `promotion` documents.
- **The values loaded in memory.** The service logs only counts (`service.py:62-68`), never
  values or sources, although each record carries its `source` id (`model.py`).
- **The contract price.** I do not know NORDVIK's contracted SEK/kg, so "a third" rests on the
  customer's report. If it is right, the contract is about 6.1 SEK/kg (3 × 2.029).
- **Re-running the service cannot reproduce the run.** Started this session
  (`timeout 5 python -B -m quoted`), it printed only `quoted started` and quoted nothing. As the
  README says, after a restart it knows no prices until the tariff desk publishes the whole book
  again.
- **Stderr** of the original run (`stderr.txt`) is empty. So is `result.json`.

## What would settle it

Ask the tariff desk for the files it published this morning, in particular NORDVIK's agreement,
the GOT-HAM rate revisions, the SEK rate and any GOT-HAM promotion. Then:
- If NORDVIK's `discount` is below 1 and meant as a percentage, the cause is A.
- If the SEK `per_eur` is about 3.7, the cause is B.
- If a GOT-HAM promotion was sent more than once, the cause is C.
- If GOT-HAM revisions break string ordering (for example `"9"` and `"10"`), the cause is D.

## Final answer

Every NORDVIK quote is low by the same factor of about 3, which came from pricing data loaded
once at startup (10:41:16): the agreement discount, the GOT-HAM rate or promotion, or the SEK
exchange rate (`quoting.py:35-43`). The most likely cause is that NORDVIK's agreement discount was
sent as a percentage below 1 (e.g. `0.67`) and `agreements.py:16` read it as a share, a 67%
discount, leaving a third of the price. This cannot be confirmed, because the service deleted the
input files (`feeds.py:19`) and never logged their values; the main alternative is a stale GOT-HAM
rate kept because `tariff.py:23` compares revisions as strings.
{% endraw %}
