---
layout: default
title: "Haiku 5.5, py-spy + source, run 1: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of contract

Status: **the cause is narrowed down but not proven.** The folder does not contain the
data that sets the factor, and py-spy cannot show the program's in-memory state. Each
claim below is tagged with how it was established.

## What is wrong, as seen in the output

- Every NORDVIK quote on lane GOT-HAM uses one constant unit rate: **2.0288 SEK per kg**.
  Verified by parsing `program-output.txt` (1,018 quote lines at the time of the check).
  For every NORDVIK quote of 300 kg or more, amount / kg is exactly 2.0288 (4 decimals).
  Examples: line 9 `Q-000007` 1400 kg → 2,840.35 SEK; line 35 `Q-000033` 2220 kg → 4,503.98 SEK;
  line 169 `Q-000167` 2300 kg → 4,666.29 SEK; line 1073 `Q-001071` 2380 kg → 4,828.59 SEK.
- The rate did not change during the run. The only `tariff:` line is at line 2 (11:23:10),
  so no update was applied after startup. Verified.
- The minimum charge is also visible: `Q-000079` (220 kg, line 81) and `Q-000081` (140 kg,
  line 83) both cost 480.51 SEK, and `Q-001070` (140 kg, line 1072) costs 480.51 SEK. So the
  floor `max(per_kg * kg, min_charge)` in `quoting.py:35` is in effect. Verified.
- Other customers' rates per lane are also constant (checked for all 9 customers and 12 lanes;
  e.g. ELBWERK MIL-HAM 0.4305–0.4306 EUR/kg, ALBATROS VRN-HAM 0.5642–0.5643 EUR/kg).
  Verified from the output. Within a lane, customers differ, which is expected from
  per-customer discounts and tiers.
- The output shows no rejected quotes and no error lines. Verified.

So NORDVIK's price is a constant factor applied to the GOT-HAM rate, set at startup. The
factor is about one third of the contract price, per the customer's report. The report
itself is not in this folder, so I have not checked the contract figure. **Inferred:** the
factor is about 1/3.

## How the price is built (read from the code)

`quoted/quoted/quoting.py:35-43`:

    freight = max(rate.per_kg * kg, rate.min_charge)          # line 35
    for promotion in active promotions on the lane:            # lines 36-38
        freight *= promotion.factor                            # line 38 (factors compound)
    agreement = agreements.for_customer(customer)              # line 39
    tier = volumes.tier(customer)                              # line 40
    net = freight * (1 - agreement.discount - tier.discount)   # line 41
    amount = (net * fx.per_eur(currency)).quantize(CENT)       # line 43

Only the agreement, the tier and the currency are keyed by customer. Promotions and rates are
keyed by lane. The factor can therefore come from any of these five inputs:

| Input | Where it enters | Why it could give one third |
|---|---|---|
| Agreement discount for NORDVIK | `agreements.py:15-17`, `quoting.py:41` | `put` treats a value ≤ 1 as a share, and a value > 1 as a percent. A discount entered as a percent below 1 (for example 0.67%) is read as a share of 67%, which gives `1 − 0.67 ≈ 0.33`. |
| Lane promotions on GOT-HAM | `promotions.py:13-17`, `quoting.py:36-38`, `feeds.py:37-43` | All active promotions on the lane are multiplied together. Two factors whose product is about 1/3 (for example 0.5 and 0.67), or one factor of about 0.33, would give this. |
| Tariff rate for GOT-HAM | `tariff.py:16-28` | Revisions are compared as strings (`rate.revision <= current.revision`, line 23). If revision identifiers are not zero-padded, an older revision can replace a newer one. The output shows 3 "not newer" rejections (line 2), which is consistent with this but does not prove it. |
| SEK exchange rate | `fx.py:14-15`, `quoting.py:43` | `put` stores any value without checking it. A wrong SEK rate scales the amount by the same factor. |
| Tier | `volumes.py:24-29` | Tier discounts are at most 6% (`config/settings.json`), so this cannot produce a third. Ruled out. |
| Currency mapping | `config/customers.json` | NORDVIK → SEK, and the quote is correctly converted from EUR. This does not change the factor. Ruled out as the cause. |

## What I could not see

- **The values behind the factor.** The update files that carried the agreements, promotions,
  rates and FX rates were read at startup and deleted (`feeds.py:19`), and `updates/` is now
  empty except `.keep`. The folder has no copy.
- **The in-memory state.** `py-spy dump --locals` shows only frame locals, not object
  attributes. The `Service` object appears only as `<Service at 0x214e4f69940>`. So
  `Agreements`, `Promotions`, `FxTable` and `RateBook` cannot be read this way.
- **A live quote in progress.** The service handles about 3 requests per second and spends
  nearly all its time in `time.sleep` (`service.py:40`). In 60 `--nonblocking` samples (plus
  about 700 more later), every sample showed `Service.run (quoted\service.py:40)` and none
  showed `quoting.py`. So the `quote()` locals (`promotions`, `agreement`, `tier`) were never
  seen.
- **The contract figure** for NORDVIK, so the exact size of the error is unverified.
- **Whether the other customers' agreements or promotions also go through the same
  heuristic.** Their rates look internally consistent, but I cannot check them against their
  contracts.

## Ranking of causes (my judgment, not verified)

1. **Agreement discount read as a share** (most likely to be NORDVIK-specific, and the only
   customer-keyed path that can produce about 1/3). Requires NORDVIK's stored discount to be
   about 0.67 read as a share, i.e. 0.67% entered as a percent.
2. **Lane promotions compounding on GOT-HAM.** Only NORDVIK ships GOT-HAM in this output, which
   would explain why other customers look right. Requires two active promotions on GOT-HAM
   whose factors multiply to about 1/3.
3. **Rate revision compared as text** (`tariff.py:23`) or **a wrong SEK rate** (`fx.py`). Both
   are possible. The first needs a revision-ID format that I have not seen; the second needs a
   SEK rate about a third of the correct one.

I put (1) first only because it is the one path keyed to the customer, and because the code
comment at `agreements.py:15` shows the percent/share ambiguity is known. That reasoning
suggests rather than proves it.

## What would settle it

- The tariff desk's agreement document for NORDVIK: the `discount` field and its unit.
- The promotion documents for lane GOT-HAM: their `factor` and `valid_to`.
- The SEK `fx` document: its `per_eur` value.
- The revision IDs of the GOT-HAM rate documents.

Each of these is in the tariff desk's files, not in this folder. With them, the factor can be
computed and matched against the 0.333 implied by the report.

## Final answer

NORDVIK's GOT-HAM quotes are about one third of contract because a constant factor of about
0.33 is applied to them, and the output shows the factor was set at startup (2.0288 SEK/kg
from the first to the last of 1,018 quotes). The factor comes from one of several NORDVIK- or
GOT-HAM-specific inputs (agreement discount parsing, compounded lane promotions, a rate
revision compared as text, or a wrong SEK rate), and this folder cannot tell them apart. The
leading suspect is the agreement discount being read as a share (`agreements.py:15-17`), but
that is unverified.
{% endraw %}
