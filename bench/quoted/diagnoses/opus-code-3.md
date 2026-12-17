---
layout: default
title: "Opus 5.5, source and output only, run 3: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about a third of contract

## Summary

The input documents that set NORDVIK's price no longer exist. `quoted/quoted/feeds.py:19` deletes every
update file after reading it. `quoted/updates/` and `quoted/inbox/` hold only `.keep`, and a fresh run
(`cd quoted && timeout 30 python -m quoted`) printed only `quoted started`, so nothing republishes them.
The rate, agreement, promotion, volume and FX values can therefore only be worked out backwards from the
amounts in `program-output.txt`. The conclusions below are of two kinds: some are proven from the log and
the code, and some are the most likely explanation, not a certainty. Each one is labelled.

## 1. What the log proves

**The error is one constant factor on one lane, priced in one currency (proven).**
A quote is `max(per_kg * kg, min_charge) * Π promotion.factor * (1 - agreement - tier) * fx`
(`quoted/quoted/quoting.py:34-43`). I divided each logged amount by its weight, allowing ±0.005 for the
rounding in `quoting.py:43`. All 19 NORDVIK / GOT-HAM / SEK quotes fall within one interval:
**2.0288194 – 2.0288201 SEK per kg** (for example Q-000099: 2380 kg → 4,828.59 SEK; Q-000063: 240 kg →
486.92 SEK). The two exceptions are minimum charges: Q-000079 (220 kg) and Q-000081 (140 kg) are both
480.51 SEK. So:

- The factor did not change during the run (11:41:56 to 11:42:24). No volume tier was crossed
  (`volumes.py:24-29`) and no promotion expired (`promotions.py:17`) part-way through.
- The factor scales the per-kg rate and the minimum charge equally. The ratio min/per_kg is 480.51 / 2.02882
  ≈ 236.84 = 4500/19. A factor applied after the `max()` (promotion, discount, FX) or a wrong rate
  record could do that. An error in the weight could not.
- NORDVIK is the only customer on lane GOT-HAM and the only SEK customer (`quoted/config/customers.json`).
  So a fault in the GOT-HAM rate, the GOT-HAM promotions, the SEK rate or NORDVIK's agreement would show
  up only for NORDVIK, which matches the report.

**The other customers' inputs are round and consistent (proven arithmetic; the input values are inferred).**
The same division for the EUR customers splits exactly into a round lane rate times a round customer
factor:
MIL-MUC 0.44, VRN-HAM 0.61, BLQ-HAM 0.60, TRN-RTM 0.74, VRN-RTM 0.66 EUR/kg, and
ALBATROS 0.925, BRENNER 0.96, ELBWERK 0.92, CALDERA 0.87, HANSEATIC 0.85, GARDA 0.845.
(Example: VRN-HAM gives 0.564250 / 0.585600 / 0.518500 = 0.61 × 0.925 / 0.96 / 0.85.)
FJORDLINE divides by **7.46 DKK/EUR** into exactly 0.294500 and 0.393300. So the FX feed carries
2-decimal rates and the tariff carries 2-decimal EUR rates in the 0.44–0.74 range.

**NORDVIK's numbers split cleanly only one way at a 2-decimal FX rate (proven by search; picking it is
inference).**
I searched every split of per_kg × factor × fx that reproduces all 19 amounts and the 480.51 minimum. At
a 2-decimal SEK rate in a realistic range, the only fit is **fx = 11.24 SEK/EUR**, with
per_kg × promotions × (1 − discount − tier) = **0.1805 EUR/kg** and minimum = **42.75 EUR**.
The scratch script `replay.py` drives the real, unmodified `Quoter`, `RateBook` and `Agreements`. It
confirms that the two candidates below both reproduce **19/19** logged NORDVIK amounts to the cent.

## 2. The two explanations that fit the log

### H1 (most likely): GOT-HAM was priced from the wrong rate revision

The rate held for GOT-HAM was **0.19 EUR/kg, minimum 45 EUR**, combined with a normal **5 %**
discount (0.19 × 0.95 × 11.24). A rate of **0.57 EUR/kg / 135 EUR**, exactly three times that, gives
8,521.04 SEK instead of 2,840.35 for Q-000007: "a third", as NORDVIK says. In the control run of
`replay.py`, keeping 0.57 reproduces 0/19 of the logged amounts.

The code has a defect that keeps an older revision. `quoted/quoted/tariff.py:23` compares revisions as
**text**: `rate.revision <= current.revision`. `Rate.revision` is a `str` (`model.py:14`), and the feed
sends every field as text (`feeds.py:23,30`). So `"10" <= "9"` is true. Once revision `"9"` is held,
revision `"10"` is rejected as "not newer" and the old price stays. `replay.py` shows exactly that:
`apply rev '9' -> True`, `apply rev '10' -> False`, stored per_kg 0.19. The startup line
(`program-output.txt:2`) reports **"24 revisions applied, 3 not newer"**. That shows `RateBook.apply`
(`tariff.py:16-28`) rejected three revisions during the full-book replay after the restart. The method
treats every rejection as a harmless re-delivery and logs neither the lane nor the revision.
Separately, `tariff.py` never reads `Rate.effective` (`feeds.py:32`, `model.py:15`). The highest revision
label wins whatever its effective date, which is a second way the wrong revision can end up in force.

Why H1 is preferred: it is the only fit where every value lies on the same grid as the other customers.
The FX is 2 decimals (11.24, like 7.46). The rate is 2 decimals and the minimum a whole number. The
discount (5 %) is in the 4–15 % range of the other agreements. And the factor is exactly 3, which fits
"about a third". A rate of 0.19 EUR/kg would also be far below every other lane (0.44–0.74). That points
to a stale or wrong record, not a real price.

### H2 (less likely): NORDVIK's agreement percentage was read as a share

`quoted/quoted/agreements.py:16` guesses the unit: `share = discount / 100 if discount > 1 else discount`.
A contract discount of 1 % or less sent as a percentage (for example `"0.62"` meaning 0.62 %) becomes a
62 % discount. With per_kg 0.475 / minimum 112.5 and `"0.62"`, `replay.py` also reproduces 19/19 amounts.
The result is about 0.38 of the contract price. I rank it lower because it needs a 3-decimal rate and a
fractional minimum, unlike every other lane, and because the factor is 0.38 rather than a third. The code
defect is real either way.

Ruled out or unlikely:
- **FX feed:** 11.24 fits exactly and is a realistic SEK rate. An inverted or per-100 rate would be off
  by about 100×, not 3×.
- **Volume tiers alone:** at most 6 % (`config/settings.json`).
- **Promotions:** a product of decimal factors cannot equal exactly 1/3. Some combinations fit the log,
  such as a 0.38 promotion on a 0.50 rate, or a 50 % promotion counted twice on 0.76.
  `promotions.py:13` does not de-duplicate re-delivered promotions, and `feeds.py:37-43` reads no start
  date. Both need a GOT-HAM rate off the 2-decimal grid or an unlikely ratio, so they rank below H1.

## 3. What I could not see

- The update documents: rate revisions and their labels, agreements, promotions, volumes and FX. They
  were deleted on read (`feeds.py:19`), and the service logs none of them. I therefore cannot show which
  three revisions were rejected, what GOT-HAM's revision labels were, or what NORDVIK's agreement value
  was. Those three values decide between H1 and H2.
- NORDVIK's contract itself. "About a third" is the customer's figure. "×3 = 0.57 EUR/kg" is inferred
  from the log, not read from the contract.
- Whether a GOT-HAM promotion was active. The log cannot separate a promotion factor from the rate.
- The quotes before the restart. The log covers only today's run, from 11:41:53.

How to settle it: ask the tariff desk for the GOT-HAM rate revisions it published, with their `revision`
labels, and for NORDVIK's `agreement` document. If GOT-HAM has a revision that is higher as a number but
lower as text (for example `9` and then `10`), H1 is confirmed.

## Final answer

NORDVIK's quotes are the GOT-HAM lane price times exactly one third: the stored rate was
0.19 EUR/kg / 45 EUR minimum where about 0.57 / 135 was due, with a normal 5 % discount and 11.24 SEK/EUR.
The most likely cause is that `RateBook.apply` (`quoted/quoted/tariff.py:23`) compares revision labels as
text, so after the restart's full-book replay a newer GOT-HAM revision (such as "10" after "9") was
rejected as "not newer" (3 rejections are logged at `program-output.txt:2`), leaving a stale rate in force.
This is inferred, not proven, because the deleted update files are the only direct evidence; the one
alternative that also fits the log, a sub-1 % discount read as a share by `agreements.py:16`, is less
likely.
{% endraw %}
