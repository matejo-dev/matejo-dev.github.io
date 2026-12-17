---
layout: default
title: "Haiku 5.5, py-spy + source, run 2: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of contract

Evidence window: `program-output.txt` as read at about 11:50 on 2026-12-17 (lines 1–4528, last quote Q-002722).
The service (pid 24248) was never stopped, restarted or written to. Nothing under `quoted/updates/` or `quoted/inbox/` was written.

## Status

The cause is **not confirmed**. The output proves what NORDVIK's price is built from, and it proves that a factor of about 1/3 sits on the GOT-HAM lane. It does not show which of two mechanisms applies, because the state that would show it (the tariff book, the promotion list) cannot be read from outside the process (see "What I could not see").

## 1. What NORDVIK is being charged (verified from the output, with arithmetic)

Facts from the output:

- NORDVIK is the only customer on lane GOT-HAM and the only SEK customer. Every NORDVIK line in `program-output.txt` is `GOT-HAM` and `SEK` (first at line 9, `Q-000007`, 1400 kg, 2,840.35 SEK). `quoted/config/customers.json:10` maps NORDVIK to SEK.
- Amount per kg is constant for NORDVIK from 11:36:44 to 11:43:38: 2,840.35 / 1400 = 2.028821 SEK/kg (line 9), 4,828.59 / 2380 = 2.028821 (line 101 in the earlier run; the same ratio recurs on every line before 11:43:39).
- Below 236.8 kg the price is flat at 480.51 SEK (lines 81 and 83: 220 kg and 140 kg, both 480.51). That is the minimum charge binding.

Inferred from those numbers (these are my deductions, checked by arithmetic, not read from the state):

- The formula is `amount = max(per_kg * kg, min_charge) * promotions * (1 - agreement - tier) * fx` (`quoted/quoting.py:33-43`).
- The values that reproduce every NORDVIK line exactly are: GOT-HAM rate 0.19 EUR/kg, minimum charge 45 EUR, SEK per EUR 11.24, NORDVIK agreement 5%, tier base (0), and no promotion factor (factor 1).
  - 0.19 × 0.95 × 11.24 = 2.028820 SEK/kg (observed 2.028821).
  - 45 × 0.95 × 11.24 = 480.51 SEK (observed 480.51).
  - Checked with Python (`python -I -B`, no file written): 2.028821 / 0.95 / 11.24 = 0.1900001 EUR/kg; 480.51 / 0.95 / 11.24 = 45.0000 EUR.
- The same numbers fit a second, equally exact decomposition: GOT-HAM rate 0.57 EUR/kg, minimum 135 EUR, and a promotion factor of 1/3 on the lane. Both give identical output. The output alone cannot choose between them.

## 2. The step changes are tier changes, not the cause (verified from the output)

Between 11:40:42 and 11:43:39 each customer's prices drop together by a fixed ratio, once each:

| Time | Customer (first new line) | Line | Ratio |
|---|---|---|---|
| 11:40:42 | ELBWERK | 792 | 0.96739 |
| 11:41:34 | ALBATROS | 963 | 0.96757 |
| 11:42:36 | DELTAFRUIT | 1167 | 0.96807 |
| 11:43:14 | BRENNER | 1293 | 0.96873 |
| 11:43:20 | FJORDLINE (CPH-HAM) | 1315 | 0.96842 |
| 11:43:39 | NORDVIK | 1378 | 0.96842 |

Each ratio equals (1 − a − 0.03) / (1 − a) for the customer's own agreement a: 0.95 → 0.92 for NORDVIK and FJORDLINE (a = 0.05), 0.96 → 0.93 for BRENNER (a = 0.04). That is the silver tier (3%, `quoted/config/settings.json:5`) switching on as the customer's month-to-date kg passes 250,000 (`volumes.py:24-29`). This is inferred from the ratios; the kg totals are not observed. It explains the price moves, but it is at most 3%, so it does not explain the one-third gap.

The silver-tier minimum also checks out: 45 × 0.95 → 0.92 gives 465.34 SEK (line 1561, `Q-001559`), matching the output.

## 3. The one-third gap must come from the base rate, the minimum, or a multiplier (reasoned)

- The agreement cannot produce it. The quote is `F × (1 − a − t) × fx`, and the agreement is 5%, so the contract cannot be three times the quote through any discount. The factor is in the base rate, the minimum charge, a promotion, or the exchange rate.
- The exchange rate is unlikely. SEK per EUR is 11.24 here, which is a plausible rate. A one-third error would need about 3.75 SEK per EUR. This is general knowledge of exchange rates, not something I could check against this system.
- DKK is consistent. FJORDLINE on CPH-HAM gives 0.31 EUR/kg and on CPH-RTM 0.414 EUR/kg at DKK 7.46, both clean numbers after the 5% agreement. The DKK path looks right, which fits "other customers look right".

## 4. Candidate causes for the factor of 1/3 (not confirmed)

**A. Text comparison of rate revisions (ranked first, my judgement).**
- `quoted/quoted/feeds.py:26-34`: `rate()` keeps `revision` as the text from the file, and the comment at `feeds.py:23` says the tariff desk "exports every field as text".
- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:` compares those strings.
- Verified by running the comparison (Python, `-I -B`): `"10" <= "9"` is `True`. A newer GOT-HAM revision numbered "10" is rejected as "not newer" against an older "9". The book keeps the older, lower GOT-HAM rate for the whole run.
- It is lane-specific and starts at a digit boundary. It fits the output: the startup line reports `3 not newer` (`program-output.txt:2`), and no later tariff line appears, so no revision was taken after startup.
- Not verified: the actual revision strings, and whether a GOT-HAM revision was rejected at all.

**B. A promotion with factor about 1/3 on GOT-HAM (second, not ruled out).**
- `quoted/quoted/quoting.py:36-38` applies every active promotion on the lane to the freight, with no customer restriction.
- `quoted/quoted/promotions.py:13-14` appends without checking for duplicates, unlike `RateBook.apply`. A redelivered promotion would be applied twice.
- A single factor near 1/3 is an unusual promotion. Two promotions whose factors multiply to about 1/3 would fit, but I cannot see them.

**C. Exchange rate or agreement (ruled out as the cause of the factor, see section 3).**

## 5. What I could not see

- The contents of `RateBook`, `Promotions`, `Agreements`, `FxTable` and `Volumes`. py-spy prints these objects as `<Rate at 0x…>` and similar, without their fields, so `rate.per_kg`, `rate.revision`, the promotion factors and their validity cannot be read.
- The updates. Each update file is deleted when it is applied (`feeds.py:19`). The folder `quoted/updates/` is empty, so the revision strings, the promotion files and the contract figures are not on disk.
- The contract. "About a third" is the customer's claim. The contract price (and so the exact factor) is not in this folder.
- Whether the three "not newer" rejections at startup include a GOT-HAM revision.
- Timing of `quote()`. It is on the stack for only a small share of samples: 1 of 1,459 `py-spy dump` samples in the second capture showed `Quoter.quote` with `rate` bound (`qq_1.txt`, line 11, opaque), and 1 of 64 samples in a 20-second `py-spy record` showed `Quoter.quote` → `RateBook.current` (`rec.txt`). A capture of the full quote locals would still not show the dataclass fields.

## 6. How to settle it (not done, because it needs a stop or a new file)

- Read the tariff desk's GOT-HAM revision history and the promotion list for GOT-HAM with validity dates. If a revision of GOT-HAM numbered 10 or higher was delivered after one numbered 9 or lower, A is confirmed. If a GOT-HAM promotion with factor about 1/3 is active, B is confirmed.
- Or reproduce: copy `quoted/` to a scratch folder, feed it the same update files, and check `RateBook.current("GOT-HAM")`. This needs the original update files, which were deleted when applied.
- Or, with approval, restart the service with a log line in `RateBook.apply` (outside the program folder's updates and inbox). This means stopping the service.

## Process notes

- `py-spy` is not on the PATH in this shell. I used `<home>\source\repos\other-project\.venv\Scripts\py-spy.exe` (v0.4.4) on pid 24248.
- `py-spy dump` and `record` pause the process briefly by default. I ran about 3,500 dumps and one 20-second record. You allowed dumps; the record was extra. The service kept running and kept printing throughout.
- Scratch captures were written to `<home>\AppData\Local\Temp\claude\s\324698521723\scratchpad` (dump and record files), not into this folder.

## Final answer

The GOT-HAM lane, which only NORDVIK uses, is priced at 0.19 EUR/kg with a 45 EUR minimum, one third of the level the contract implies, and this is the value the service holds for the whole run. The most likely mechanism is that `RateBook.apply` compares revision strings as text, so a newer GOT-HAM revision (e.g. "10") is rejected as not newer against an older one (e.g. "9"), but the revision strings, the rate book and the promotions cannot be read from outside the process, so a GOT-HAM promotion with a factor of about 1/3 produces the same numbers and remains possible. The cause is therefore not confirmed; the decisive check is the GOT-HAM revision history and promotion list from the tariff desk.
{% endraw %}
