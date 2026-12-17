---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, source and output only, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary

Every NORDVIK quote in the run carries the same multiplicative error, roughly ×0.33. It was already in
place for the first NORDVIK quote and never changed afterwards. The error comes from the price inputs
the tariff desk delivered in the single update batch at 11:02:34, not from the arithmetic used for one
customer. Those input files were deleted when they were read, and the service logs only counts, so the
run does not show which input carried the factor. The code has four places where one input can scale
prices for a single customer, lane or currency. Two of them are code defects that turn a plausible input
(a re-delivered promotion, a two-digit revision number) into a wrong price without any message. The most
likely one is a re-delivered promotion that gets applied several times. It is not proven.

## Evidence

### 1. The error is one constant factor, present from the first quote

Source: `program-output.txt`, 19 NORDVIK lines, Q-000007 (11:02:37) to Q-000109 (11:03:07), all on
lane GOT-HAM and all in SEK.

- For every quote at or above 240 kg, amount ÷ kg = **2.02882 SEK/kg**. All 17 such quotes agree to within
  rounding (checked with a script over the log: the feasible per-kg interval is [2.028818, 2.028820]).
  Examples: Q-000007 1400 kg → 2,840.35; Q-000099 2380 kg → 4,828.59; Q-000063 240 kg → 486.92.
- Q-000079 (220 kg) and Q-000081 (140 kg) are both **480.51 SEK**, which is the minimum charge
  (`quoting.py:35`, `max(per_kg * weight, min_charge)`). The break-even weight is 480.51 / 2.02882 ≈ 237 kg.
- The same weight gives the same price at different times (Q-000088 and Q-000092, 1680 kg → 3,408.42).
  The factor therefore did not change during the run.
- Only one `tariff:` line was printed (line 2, 11:02:34). `Service.run` prints it only when
  `take_updates()` took at least one document (`service.py:37-38`), so all inputs arrived in a single batch
  before the first quote. Nothing was updated while the service was quoting.

### 2. Why only NORDVIK is affected

- NORDVIK is the only customer billed in SEK (`config/customers.json`; FJORDLINE is DKK, everyone else
  EUR).
- GOT-HAM is quoted only for NORDVIK in the log, and NORDVIK quotes only GOT-HAM.
- NORDVIK has its own agreement entry (`9 agreements` in line 2, one per customer in `customers.json`).

So an error in the GOT-HAM rate, a GOT-HAM promotion, the SEK exchange rate or NORDVIK's agreement
would each affect NORDVIK alone. The log cannot tell these apart.

### 3. The pricing path and the factors that can produce about one third

`Quoter.quote` (`quoting.py:33-45`) computes
`amount = max(per_kg·kg, min_charge) · Π promotion.factor · (1 − agreement − tier) · fx[SEK]`.

| Factor | Can it give ×0.33? | Code evidence |
|---|---|---|
| Volume tier | **No.** The largest discount is 6 % (`config/settings.json`) | `volumes.py:24-29` |
| Promotions on GOT-HAM | **Yes, through a code defect.** A promotion re-delivered *n* times is stored *n* times and multiplied *n* times: 0.70³ = 0.343, 0.69³ = 0.33 | `promotions.py:13-14` appends with no check on `id`. `quoting.py:37-38` multiplies every active entry. `RateBook.apply` handles re-delivery explicitly (`tariff.py:19-25`); `Promotions.add` does not. |
| Agreement discount | **Yes, through an ambiguity.** A value ≤ 1 is read as a share, a value > 1 as a percentage. "0.67" meant as 0.67 % becomes 67 %, which leaves a price of 0.33 | `agreements.py:15-16` |
| GOT-HAM rate | **Yes, through a code defect.** `revision` is a string and is compared as text. Revision "10" counts as not newer than "9" and is dropped, and a stale "9" re-delivered after "10" replaces it. The book can keep an older rate. `effective` is never read. | `tariff.py:23`, `model.py:14` (`revision: str`), `feeds.py:31` |
| SEK exchange rate | **Yes, as a data error only.** The table stores whatever value arrives; the code has no defect here | `fx.py:14-15`, `service.py:54-55` |

Re-delivery is not hypothetical in this batch. Line 2 reports `3 not newer`, so the tariff desk sent
3 rate documents that the book already held. If it also re-sends promotions, they are duplicated
silently, because `5 promotions` counts duplicates too (`promotions.py:19-20`).

### 4. One weak clue about which factor it is (inference)

The minimum charge is applied *before* promotions, agreement, tier and FX (`quoting.py:35-43`). The
break-even weight (≈ 237 kg) therefore depends only on the stored GOT-HAM rate (`min_charge / per_kg`).

- If the cause is a promotion, the agreement or the exchange rate, the minimum charge is also a third too
  low, and the 237 kg break-even weight is the real one.
- If the cause is a stale `per_kg` with a correct `min_charge`, the real break-even weight would be about
  79 kg.

On every other lane the log shows no minimum charge down to 120–200 kg (e.g. GARDA TRN-RTM 120 kg →
75.04 = 120 × 0.62530). That fits a 79 kg break-even better than 237 kg, but each lane has its own
minimum charge, so this does not decide the question.

## What I could not see

- **The input documents.** `feeds.handed_over` deletes each file once it is read (`feeds.py:19`).
  `updates/` and `inbox/` are empty, and a fresh run (`cd quoted && timeout 30 python -m quoted`) printed
  only `quoted started`: nothing was republished. So I could not see GOT-HAM's `per_kg`, `min_charge` or
  `revision`, the promotions and how many times each was delivered, NORDVIK's `discount` string, or the
  SEK `per_eur` value.
- **Per-document logging.** The service prints only aggregate counts (`service.py:62-68`) and the final
  amount, never the components of a quote.
- **The contract.** I do not know NORDVIK's contracted price, so the "×0.33" is the customer's figure,
  not one I measured. I measured only that the factor is constant.
- **Running the mechanisms.** My attempts to feed test documents to the service and to call the
  modules directly were blocked by this session's permissions. The mechanisms in section 3 come from
  reading the code, not from executing it.
- I confirmed that the cached bytecode the original run left (`__pycache__/*.cpython-314.pyc`) records the
  same source mtime and size as the current `.py` files, so the code that ran is the code I read. My own
  run used Python 3.11.5, not 3.14, and added `*.cpython-311.pyc` files next to them.

To settle it, get from the tariff desk the documents it sent for the 11:02:34 batch, in particular every
`promotion` with lane GOT-HAM (look for the same `id` more than once), every `rate` for GOT-HAM
(look for revisions such as "9"/"10"), NORDVIK's `agreement`, and the SEK `fx` document.

## Final answer

NORDVIK's quotes carry one constant ×≈0.33 factor that came from an input in the 11:02:34 update batch
used only by NORDVIK's quotes (the GOT-HAM rate or promotions, the SEK exchange rate, or NORDVIK's
agreement). Those files were deleted on read and never logged, so the exact input cannot be identified.
The most likely cause is that `Promotions.add` (`promotions.py:13-14`), unlike `RateBook.apply`, has no
re-delivery protection, so a re-sent GOT-HAM promotion is multiplied in several times (0.7³ ≈ 0.34); the
other candidates are revision numbers compared as text (`tariff.py:23`), the percentage-or-share guess
(`agreements.py:16`) and a wrong SEK rate.
{% endraw %}
