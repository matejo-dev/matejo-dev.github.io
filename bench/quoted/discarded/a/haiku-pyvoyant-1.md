---
layout: default
title: "Discarded first batch (5 runs): Haiku 5.5, PyVoyant + source, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

Status: **root cause not confirmed.** The evidence narrows the fault to NORDVIK's own
inputs in the running process. It does not show which input is wrong, because the
values that decide it are only in memory and this session could not read them.

## What I checked

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Process 23284 is the service | Python 3.14.11, state `Running`, started `2026-12-17T09:38:27Z` (10:38:27 local) | `attach(23284)` |
| 2 | Service still running, not paused | Main thread idle in `Service.run`, line 40 (`time.sleep`), read at `09:39:49Z` | `get_stacks(locals=true)`, `quoted/quoted/service.py:40` |
| 3 | Live state readable? | No. Probes are unavailable: "The temporary folder <home>\AppData\Local\Temp is open to ... CodexSandboxUsers ..." | `attach` capabilities, `probes.available = false` |
| 4 | NORDVIK's quotes in the output | 25 of the 151 printed quotes, every one on lane `GOT-HAM`, all in SEK | `program-output.txt` lines 9, 19, 21, 25, 26, 31, 35, 65, 66, 68, 81, 83, 85, 90, 94, 98, 101, 108, 111, 122, 124, 137, 140, 150, 152 |
| 5 | NORDVIK's price per kg is constant | 2.02882 SEK/kg, same at 10:38:31 and 10:39:14 | Q-000007 2840.35 / 1400 kg; Q-000017 3327.26 / 1640 kg; Q-000064 4585.13 / 2260 kg; Q-000099 4828.59 / 2380 kg |
| 6 | Pricing is linear with a minimum charge | 480.51 SEK at 140 kg (Q-000081) and 220 kg (Q-000079); 811.53 SEK at 400 kg (Q-000120) = 400 × 2.02882 | `program-output.txt`; `quoting.py:35` (`max(per_kg × kg, min_charge)`) |
| 7 | No step change within the window | The rate holds across the whole window, so no promotion expired and no rate changed during it | Item 5 |
| 8 | Other lanes are internally consistent | MIL-MUC BRENNER 0.4224 EUR/kg at Q-000001, Q-000012, Q-000043, Q-000104 | `program-output.txt` |
| 9 | Volume tiers cannot cause a one-third cut | Largest tier discount is 0.06 (gold), so tiers reduce a quote by at most 6% | `quoted/config/settings.json` lines 4-6; `quoting.py:40-41` |
| 10 | Quote formula | `amount = freight × promo factors × (1 − agreement − tier) × fx(currency)` | `quoting.py:34-43` |

## What the evidence excludes

- **Volume tiers** (check 9). A tier cannot produce a third.
- **A change during the window** (check 7). The fault was present from the first NORDVIK quote.
- **Other customers.** Their lanes are internally consistent (check 8). The fault is tied to NORDVIK or to `GOT-HAM`, and only NORDVIK ships `GOT-HAM` in this output.

## Candidate causes (not yet distinguishable)

Each one would make NORDVIK's amount a fixed fraction of the contract price, and each would
leave the output above unchanged. Each needs a value read from memory to confirm or rule out.

1. **A `GOT-HAM` promotion is multiplying the freight.** `Promotions.add` (`promotions.py:13-14`)
   has no de-duplication, so a re-delivered promotion is applied twice and its factors multiply
   (0.55 twice = 0.30). Promotions are also scoped to the lane, not the customer (`model.py:19-24`
   has no customer field), so a lane promotion reaches every customer on that lane. Would be
   confirmed by a factor of about 0.33 (or two factors that multiply to it) in
   `promotions._by_lane["GOT-HAM"]` with `valid_to >= now`.
2. **NORDVIK's agreement discount is misread.** `Agreements.put` (`agreements.py:15-16`) treats any
   value above 1 as a percentage and any value at or below 1 as a share. A percentage entered
   between 0 and 1 (for example 0.67 meaning 0.67%) becomes a 67% discount. Would be confirmed by
   `agreements._by_customer["NORDVIK"].discount` near 0.6–0.7, and the contract showing a small
   percentage.
3. **The `GOT-HAM` rate is stale.** `RateBook.apply` (`tariff.py:23`) compares revisions as strings,
   so `"R10" <= "R9"` is true and a newer revision is dropped as "not newer". Would be confirmed by
   `rates._rates["GOT-HAM"].revision` lower than the tariff's current revision. This would be lane
   specific, which matches the output.
4. **The SEK exchange rate is wrong.** `FxTable.put` (`fx.py:14-15`) does no validation. Would be
   confirmed by `fx._per_eur["SEK"]` differing from the market rate. Only NORDVIK is priced in SEK
   (`customers.json` line 10), which also matches the output.

I can't rank these from the output. Candidate 1 has the clearest code defect (no
de-duplication on a path that the rate path does guard, `tariff.py:17-21`), but this is
a judgement, not a measurement.

## What I could not see

- **In-memory values**: `RateBook._rates["GOT-HAM"]`, `Promotions._by_lane["GOT-HAM"]` (factors and
  `valid_to`), `Agreements._by_customer["NORDVIK"]`, `FxTable._per_eur["SEK"]`,
  `Volumes._kg["NORDVIK"]` and `Volumes._month`. Probes would show them, but they are blocked by the
  temp-folder permission check above. `get_stacks` shows `self` only as `<Service at 0x...>`.
- **The contract** itself. "About a third" is the customer's figure; I did not see the contract,
  so I cannot say which number is wrong.
- **The source files as they were loaded.** I read `quoted/` as it is on disk now. I did not check
  the `__pycache__` files against it or confirm that the running process loaded the same source.
- **The feed files.** `updates/` is empty and `inbox/000144.json` was consumed by the service
  between my listing and my read. The revision strings, promotion documents and agreement
  documents that were applied at 10:38 are gone.
- **Whether the running process has changed since 10:38:27.** I checked the process state, not the
  file modification times.

## How to settle it

Make the temp folder private to the server's user, restart only the PyVoyant server, and open a
new session on 23284 with probes (which keeps the service running). Then read, from the
`Service` object, `rates._rates["GOT-HAM"]`, `promotions._by_lane["GOT-HAM"]`,
`agreements._by_customer["NORDVIK"]`, `fx._per_eur["SEK"]`. Those four values decide between the
four candidates. This step needs your decision, because it changes the diagnostics setup.

## Final answer

Root cause not confirmed. NORDVIK's quotes are a fixed fraction of its contract price on lane
GOT-HAM (2.02882 SEK/kg throughout the window), and no other customer is affected. The most likely cause is a
GOT-HAM promotion or agreement discount that multiplies NORDVIK's freight without a customer
check or de-duplication, but this rests on code reading, not on the live values.
{% endraw %}
