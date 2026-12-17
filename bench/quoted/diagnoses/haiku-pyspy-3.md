---
layout: default
title: "Haiku 5.5, py-spy + source, run 3: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about a third of contract

Scope: `program-output.txt` read up to line 1977 (quote Q-001975, 11:53:48), the source under `quoted/quoted/`, the two config files, and live `py-spy` dumps of process 35640. The service was still running when this was written and the log keeps growing; the figures below cover the log up to that point.

Terms used below:
- **Gross per kg**: the price per kg before the customer's agreement discount and the volume-tier discount, in the currency of the lane rate or EUR.
- **Agreement share**: the customer's discount as a fraction (for example 0.05 = 5%). It is not read from memory; it is derived from the log (see section 2).

## Short answer

The price NORDVIK receives is driven by the GOT-HAM lane rate. Converted with the SEK rate that fits the log, that rate is 0.19 EUR per kg, which is well below every other lane I could check. Agreement, volume tier, SEK and DKK conversion, and the minimum charge all look normal. I could not read the live rate, promotion or revision values, so the exact mechanism is not confirmed.

## 1. How a NORDVIK quote is built (code, verified)

`quoting.py:33-45`:

- `freight = max(rate.per_kg * weight, rate.min_charge)` (line 35)
- `freight *= promotion.factor` for every active promotion on the lane (lines 36-38)
- `net = freight * (1 - agreement.discount - tier.discount)` (line 41)
- `amount = net * fx.per_eur(currency)`, quantized to cents (line 43)

NORDVIK is the only customer in `config/customers.json` line 10 with currency SEK, and GOT-HAM is the only lane it ships on in the log. Every NORDVIK quote in the log is on GOT-HAM.

## 2. What the log shows (verified arithmetic on program-output.txt)

**Constant price per kg, from the first quote onwards.**
- Line 9, Q-000007: NORDVIK, GOT-HAM, 1400 kg, 2,840.35 SEK. 2,840.35 / 1,400 = 2.028821 SEK/kg.
- Line 21, Q-000019: 1200 kg, 2,434.58 SEK. 2,434.58 / 1,200 = 2.028817 SEK/kg.
- The same figure holds for every NORDVIK quote above the minimum, until the volume step below.

**Minimum charge applies below about 237 kg.**
- Line 81, Q-000079: 220 kg, 480.51 SEK.
- Line 83, Q-000081: 140 kg, 480.51 SEK.

**Agreement share 5% and silver tier 3%, inferred from a step in the log.**
- Line 1378, Q-001376 (11:50:47): NORDVIK, 1960 kg, 3,850.91 SEK, so 1.964749 SEK/kg. The previous quote gave 2.028821 SEK/kg. The ratio is 0.968419.
- A silver tier (3%, `config/settings.json` line 5) moving the rate from `(1 - d)` to `(1 - d - 0.03)` gives `(1 - d - 0.03) / (1 - d) = 0.968419`, so `d = 0.0501`, which rounds to 0.05.
- The same step shows on other customers at round shares: FJORDLINE 5% (line 1315, Q-001313), BRENNER 4% (line 1305, Q-001303), ELBWERK 8% (line 792, Q-000790), ALBATROS 7.5% (line 963, Q-000961). The steps happen when each customer's month-to-date kilograms cross 250,000 (`settings.json` line 5), between 11:47:50 and 11:50:47.
- Conclusion: the agreement and tier factors are normal values. The silver step lowers prices; it does not explain a price that is too low from the start.

**Conversion and minimum charge fit round numbers.**
- Gross SEK/kg for NORDVIK = 2.028821 / (1 - 0.05) = 2.135602.
- If SEK per EUR = 11.24, the GOT-HAM rate is 2.135602 / 11.24 = **0.190000 EUR/kg**. The minimum charge is 480.51 / (0.95 x 11.24) = **45.00 EUR**.
- FJORDLINE (DKK) gives the same pattern. Line 57, Q-000055: 2,548.49 / 1,160 = 2.196974 DKK/kg; divided by 0.95 and by 7.46 gives **0.310001 EUR/kg** for CPH-HAM. Line 325, Q-000323: 140 kg, 318.92 DKK, which is the minimum: 318.92 / 0.95 / 7.46 = **45.00 EUR**.
- The minimum is 45.00 EUR on both lanes, so the FX rates 11.24 (SEK) and 7.46 (DKK) fit a consistent set. A SEK rate one third of this (3.7467) would give 135.00 EUR minimums and an odd DKK result, and it is not a plausible SEK rate.

**Other lanes give the same gross EUR/kg for two customers each** (computed from the log with the agreement shares derived above; the calculation script is in the scratchpad, outside this folder):

| Lane | Customers checked | Gross EUR/kg |
|---|---|---|
| MIL-MUC | BRENNER (line 14, Q-000012), ALBATROS (line 6, Q-000004) | 0.440 |
| MIL-HAM | ELBWERK (line 44, Q-000042), ALBATROS (line 34, Q-000032) | 0.468 |
| BLQ-HAM | ELBWERK (line 17, Q-000015) | 0.600 |
| VRN-HAM | ALBATROS (line 112, Q-000110), BRENNER (line 30, Q-000028) | 0.610 |
| VRN-RTM | BRENNER | 0.660 |
| TRN-RTM | ELBWERK (line 39, Q-000037) | 0.740 |
| CPH-HAM | FJORDLINE (DKK, see above) | 0.310 |
| CPH-RTM | FJORDLINE (DKK, 2.934017 / 0.95 / 7.46) | 0.414 |
| **GOT-HAM** | **NORDVIK only** | **0.190** |

The two-customer lanes agree to the fourth decimal, which supports the shares and the FX rates. GOT-HAM at 0.190 is about 0.41 of the Milan-Hamburg lane (0.468) and about 0.31 of Verona-Hamburg (0.610). It is below every lane I could check.

## 3. What I ruled out

- **Stale code.** Every `quoted/quoted/*.py` file has mtime 11:43:48, before the process started at 11:43:50 (`quoted started`, line 1). The running code matches the files.
- **Customer-specific agreement value.** The in-memory NORDVIK share is 0.05 (section 2). An agreement of 0.05 is not the cause unless the contract says something else, which I cannot see.
- **Volume tier.** It can only lower prices (`settings.json` lines 5-6), and it started after the first NORDVIK quote, so it is not a cause of the low price from 11:43:53.
- **No update was refused.** The startup summary (line 2) has no unknown-kind message, and none of the later lines in the log indicate a dropped update.
- **SEK or DKK conversion.** Both fit realistic rates with round results (section 2). I did not read them from memory, so this is an inference.

## 4. Candidate mechanisms for a low GOT-HAM rate (not confirmed)

The rate and promotion values are held in memory, and the files that carried them were deleted when read (`feeds.py:19`, `quoted/updates/` now holds only `.keep`). Each candidate below is consistent with the log, and I could not tell them apart:

1. **Revision compared as text.** `tariff.py:23` uses `rate.revision <= current.revision` on strings. For example `"R10" <= "R9"` is true, so a newer revision R10 would be rejected as "not newer", and the older R9 would stay. The startup line 2 reports "3 not newer", which could include such a case.
2. **Effective date never checked.** `feeds.py:32` parses `effective` into `Rate.effective` (`model.py:15`). A search of `quoted/` finds no read of `.effective`, so a revision with a future effective date is applied at once.
3. **Promotion applied twice.** `promotions.py:14` appends each promotion with no check for duplicates, and `quoting.py:37-38` multiplies every active promotion on the lane. A lane-wide promotion delivered twice would reduce every GOT-HAM quote; for example a factor 0.6 applied twice gives 0.36. A single factor of 0.5 on a 0.38 rate also gives 0.19, so a lane promotion cannot be excluded.

The data does not separate these. Only a lane-level change can explain the figure, because the agreement, tier, FX and minimum all check out.

## 5. What I could not see

- **Live values.** I took 1,350 `py-spy` dumps. 1,294 were in `Service.run` sleeping, 54 were in `price_requests` (53 of them in its inbox read at `service.py:71`), 1 in `take_updates` and 1 printing. None were inside `quoting.py`, so I never read the `Rate`, `Agreement`, `Promotions` or `FxTable` values in memory. The figures above come from the logged amounts.
- **Update files.** The tariff, promotion, agreement and FX files were read and deleted at startup. Their revisions and effective dates are not on disk.
- **The contract.** Nothing in this folder states NORDVIK's contract price. "About a third" is the customer's report, so the size of the error relative to the contract is unverified.
- **Promotions on GOT-HAM.** I cannot tell whether any promotion is active on GOT-HAM, or how many copies there are. The log says "5 promotions" in total (line 2) and nothing per lane.
- **SEK rate.** 11.24 is the value that makes the figures round. It is an inference and the true value is not read.

## Method and tool notes

- `py-spy` was not on the PATH in this shell. I used `<bench>\py\env\Scripts\py-spy.exe` (version 0.4.4), which belongs to another project.
- I ran every dump with `--nonblocking`, so the service was not paused (rule 1). Reads can therefore be torn.
- Intermediate dump files and analysis scripts were written to the session scratchpad outside this folder (`dumps.txt`, `dumps2.txt`, and `analysis/*.py`). They can be deleted.
- Nothing in `quoted/` was changed, and I did not read or write `quoted/inbox/` (a new file `002032.json` appeared there at 11:54 and I left it alone).

## Final answer

NORDVIK's price is set by a GOT-HAM lane rate of about 0.19 EUR per kg (after SEK conversion at about 11.24 and the 5% agreement), roughly a third of the 0.47-0.61 EUR/kg that the Hamburg lanes from Milan, Bologna and Verona give, while the agreement, tier, FX and minimum charge all check out as normal. The wrong figure therefore sits in the GOT-HAM lane's rate or a lane promotion held in memory. I could not confirm which of the three mechanisms above produced it (text comparison of revisions at `tariff.py:23`, the unused effective date at `feeds.py:32`, or a promotion applied twice at `promotions.py:14`), because the values were not readable from the live process.
{% endraw %}
