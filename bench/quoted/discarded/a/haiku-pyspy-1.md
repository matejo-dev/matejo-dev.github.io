---
layout: default
title: "Discarded first batch (5 runs): Haiku 5.5, py-spy + source, run 1"
---
{% raw %}
# NORDVIK quote diagnosis

**Status: the root cause is NOT established.** Live inspection with py-spy was blocked: the
permission mode denied both the PowerShell and the Bash tools, so no `py-spy dump` ran. Everything
below comes from reading the source, the configuration and `program-output.txt`. The three candidate
causes in section 3 fit the logged data equally well; choosing between them needs the live state
listed in section 4.

## 1. What the evidence shows

**E1. NORDVIK is the only SEK customer and the only customer on lane GOT-HAM in the log.**
- `quoted/config/customers.json`, line 10: `"NORDVIK": "SEK"`. `FJORDLINE` is the only other
  non-EUR customer (`"DKK"`, line 7).
- Every NORDVIK line in `program-output.txt` (for example line 9, Q-000007, and line 19, Q-000017)
  is on `GOT-HAM`. No other customer is on `GOT-HAM`.

**E2. Every NORDVIK quote is the same multiple of its weight, from the first quote to the last.**
- Q-000007 (program-output.txt line 9): 2840.35 SEK / 1400 kg = 2.02882 SEK/kg.
- Q-000099 (line 101): 4828.59 SEK / 2380 kg = 2.02882 SEK/kg.
- Q-000029 (line 31): 1257.87 SEK / 620 kg = 2.02882 SEK/kg.
- Q-000063 (line 65): 486.92 SEK / 240 kg = 2.02883 SEK/kg.
- So the factor applied to NORDVIK is a constant over the whole run (10:42:39 is the last line).
  This points to a rate, factor or multiplier that is fixed for the customer or lane, not to a
  per-request or per-month effect.

**E3. The minimum charge is applied to NORDVIK.**
- Q-000079 (line 81): 220 kg -> 480.51 SEK. Q-000081 (line 83): 140 kg -> 480.51 SEK.
- Both are below the threshold where `rate.per_kg * weight` exceeds `min_charge`
  (`quoting.py` lines 35 and 41, and the `max(...)` on line 35). This shows the floor is in effect.
  The floor itself is not the cause of the one-third error.

**E4. The other customers' quotes are consistent with each other.**
- BRENNER, Q-000001 (line 3): 405.50 EUR / 960 kg = 0.42240 EUR/kg.
- BRENNER, Q-000030 (line 32): 76.03 EUR / 180 kg = 0.42239 EUR/kg.
- I have no contract figures in this folder, so I cannot say whether these are right. I only
  observe that they are internally consistent. This is why I cannot yet tell "wrong for all
  customers" from "wrong for NORDVIK only".

**E5. All pricing state was set in one batch at startup.**
- `program-output.txt` line 2 is the only `tariff:` report, printed at 10:41:52.
- `service.py` lines 37-38 print that report only when `take_updates()` returns a non-zero count.
  So no update was applied after startup, as far as the log shows. The first quote is at 10:41:54.
- Consequence: the rates, promotions, agreements and FX table that price NORDVIK all come from the
  single batch read at 10:41:52.

**E6. The inputs are gone from this folder.**
- `feeds.handed_over` deletes each file after reading it (`feeds.py` lines 14-20).
- `quoted/updates/` and `quoted/inbox/` contain only `.keep`. The original tariff-desk files are not
  here and cannot be re-read to check what was sent.

## 2. What the code does on the NORDVIK path (verified by reading)

`quoted/quoting.py`, `Quoter.quote`:
- line 34: `rate = self.rates.current(request.lane)`
- line 35: `freight = max(rate.per_kg * request.weight_kg, rate.min_charge)`
- lines 36-38: `for promotion in promotions: freight *= promotion.factor` (all active promotions on
  the lane stack multiplicatively)
- line 39-41: `net = freight * (1 - agreement.discount - tier.discount)`
- line 42-43: `amount = (net * self.fx.per_eur(currency)).quantize(CENT)`

Points that bear on the three candidates:
- `quoted/promotions.py` line 13-14: `Promotions.add` appends with no duplicate check. Promotions are
  keyed by lane, not by customer (line 11, 17), so a promotion on `GOT-HAM` would apply to every
  customer on that lane.
- `quoted/tariff.py` lines 16-28: `RateBook.apply` skips a repeated revision, but this protection
  exists only for rates. Promotions have nothing equivalent.
- `quoted/agreements.py` line 16: `share = discount / 100 if discount > 1 else discount`. Whether a
  stored discount is a share or a percentage depends on its size.
- `quoted/fx.py` line 1 (docstring): "units of a currency for one euro", so multiplying an EUR amount
  by `per_eur` gives the SEK amount. The direction of the multiplication is correct. A wrong
  *value* in the table would still give a wrong price.

## 3. Candidate causes (none confirmed)

**H1. The SEK exchange rate in the FX table is wrong.** `service.py` line 55 writes it from the
`fx` update. It would affect only SEK quotes, and NORDVIK is the only SEK customer. It fits E1 and
E2. Against it: nothing in the log shows the SEK value. Not confirmed.

**H2. A lane-level factor on GOT-HAM is wrong.** Either the GOT-HAM rate (`per_kg` or `min_charge`)
is off, or a GOT-HAM promotion factor is applied more than once. A promotion delivered twice would
be applied twice (no dedup in `promotions.py` line 14), so a factor of about 0.58 squared gives
about one third. That 0.58 figure is an arithmetic example, not something I observed. It fits E1 and
E2 because NORDVIK is the only customer on that lane in the log. Not confirmed.

**H3. NORDVIK's stored agreement discount is wrong.** A stored share of about 0.67 gives
`1 - 0.67 = 0.33`. The percentage/share heuristic in `agreements.py` line 16 is one way this could
happen. It fits E1 and E2. It is also the only candidate that applies to NORDVIK and no other
customer, even though the other customers have contract discounts too. Not confirmed.

**Ruled out or unlikely:**
- Volume tier: `config/settings.json` lines 5-6 cap the tier discount at 0.06, so it cannot cause a
  two-thirds reduction. Ruled out.
- Rounding: `quantize(CENT)` changes only the second decimal place. Ruled out.
- A change after startup: E5 shows no update was applied after 10:41:52, as far as the log shows.
  Unlikely.
- A rate revision that was not applied (`tariff.py` line 23 compares revision *strings*, so "R9"
  sorts above "R10"): possible in principle, since "3 not newer" was logged at startup. It would
  give a stale rate for one lane, which fits E1 and E2 only if that lane's stale rate is lower.
  Not checked. Lower likelihood than H1-H3.

## 4. What I could not see, and what would settle it

- **Running code vs. source.** I did not verify that the process runs the `.py` files as they are on
  disk now. `__pycache__` holds `cpython-314` bytecode, and I did not check the Python version or the
  file modification times.
- **Live state.** I did not read `FxTable._per_eur["SEK"]`, `Agreements._by_customer["NORDVIK"]`,
  `RateBook._rates["GOT-HAM"]` or `Promotions._by_lane["GOT-HAM"]`.
- **The NORDVIK contract.** It is not in this folder, so "a third of what the contract says" is taken
  from the request, not checked.
- **The original tariff-desk files.** These were deleted when read (see E6).

Probes to run (I did not run them):
1. `py-spy dump --nonblocking --pid 40748 --locals`, repeated until a `Quoter.quote` frame appears.
   `--nonblocking` avoids pausing the service. In that frame the locals `rate`, `promotions`,
   `agreement`, `tier`, `net`, `currency` show the per-kg rate, each promotion's `factor`, the
   agreement's `discount` and the currency. The SEK rate is `amount / net` for a NORDVIK request.
   - Two or three promotions with factors on `GOT-HAM` point to H2.
   - A `discount` near 0.67 points to H3.
   - An unexpected SEK rate in `amount / net` points to H1.
2. If the quote frame is hard to catch, read the same values from the tariff desk's original files
   (the `rate`, `promotion`, `agreement`, `fx` documents).

## Final answer

Not established. Every NORDVIK quote is about 2.02882 SEK/kg times weight, with the same factor from
the first quote to the last, and all of its pricing state was loaded in one batch at startup. The
SEK exchange rate, a GOT-HAM rate or promotion (possibly applied twice), and NORDVIK's agreement
discount all fit this, and the live state listed in section 4 is needed to choose.
{% endraw %}
