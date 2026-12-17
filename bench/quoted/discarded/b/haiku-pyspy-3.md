---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, py-spy + source, run 3"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

Status: **cause not confirmed.** The py-spy inspection the task asked for could not be run in this session
(the Bash tool was denied, "don't ask" mode), so no value was read from process 31836's memory. Everything
below comes from the source files and `program-output.txt`, read with the Read and Grep tools.

## What the evidence shows

1. **The fault was in place at startup and never changed while the service ran.**
   - `program-output.txt:1-2`: `quoted started` at 11:12:56, then one tariff report: 12 lanes, 24 revisions
     applied, 3 not newer, 5 promotions, 9 agreements, 9 volumes, 3 currencies.
   - A grep for `tariff:` finds only that one line. `Service.report()` runs only when `take_updates()` returns a
     positive count (`service.py:37-38`), so no update was taken after startup.
   - `program-output.txt` has no `rejected` or `ignored` lines.

2. **NORDVIK's per-kg price is constant through the whole run.**
   - 1400 kg → 2,840.35 SEK (line 9, 11:12:59); 2380 kg → 4,828.59 SEK (line 101, 11:13:27); 740 kg → 1,501.33 SEK
     (line 179, 11:13:51). Each is about 2.0288 SEK/kg.
   - Below about 237 kg the price is a floor of 480.51 SEK: 140 kg, 180 kg and 220 kg all give 480.51 SEK
     (lines 81, 83, 156).
   - Other customers are linear too (BRENNER MIL-MUC: 960, 180 and 720 kg give 0.4224 EUR/kg, lines 3, 32, 14).
     The NORDVIK numbers look like a clean rate, not a noisy one.

3. **GOT-HAM is used only by NORDVIK in this log.** A grep of the output finds GOT-HAM only on NORDVIK lines. Any
   state keyed by lane (rate, promotion) would therefore look like a NORDVIK-only fault.

4. **Code paths that could scale the price (read, not executed).**
   - `quoting.py:34-35`: the rate is looked up by lane, and the floor `max(per_kg × kg, min_charge)` is applied before
     promotions.
   - `quoting.py:36-38`: lane promotions multiply the freight by `promotion.factor`. `promotions.py:14,17` keys them by
     lane only, with no customer. A promotion with factor about 1/3 on GOT-HAM would give exactly this pattern.
   - `quoting.py:39-41`: the agreement discount and the tier discount are subtracted from 1.
   - `agreements.py:16`: a discount above 1 is read as a percentage and divided by 100; 1 or below is taken as a share.
     A contract value entered as a share where the sales desk meant a percent (or the reverse) changes the result by a
     large factor.
   - `tariff.py:23`: revisions are compared as strings (`rate.revision <= current.revision`), so `"rev 10"` sorts
     before `"rev 9"`. This can keep an old rate on a lane. The 3 "not newer" revisions at startup may be this.
   - `feeds.py:32`, `model.py:15`: `Rate.effective` is parsed and stored, but no code in `quoting.py` or `tariff.py`
     checks it. A revision with a future effective date is applied immediately.
   - `fx.py:17-21`: SEK is converted with `per_eur`. A wrong SEK value scales every NORDVIK quote, but would not
     single out NORDVIK's lane.

## Ranked hypotheses (not verified)

1. **A lane promotion with factor about 0.33 on GOT-HAM** (`promotions.py`, `quoting.py:36-38`). It would hit every
   GOT-HAM customer, which is only NORDVIK here, and it fits "about a third". Checking it needs `Promotions._by_lane`.
2. **A wrong GOT-HAM rate (`per_kg` or revision)**, either a string-compare revision that kept an old rate or an
   unchecked future `effective` date. Checking it needs `RateBook._rates['GOT-HAM']`.
3. **A bad NORDVIK agreement discount** (`agreements.py:16`). Less likely: a plausible misreading gives a factor
   that is not about one third.
4. **A wrong SEK rate** (`fx.py`). Less likely: it would not look NORDVIK-only.

## What I could not see

- The contract figure for NORDVIK. Nothing in this folder states it, so "about a third" is the user's report only.
- The in-memory values: `RateBook._rates`, `Promotions._by_lane`, `Agreements._by_customer`, `FxTable._per_eur`,
  `Volumes._kg`. These decide the cause, and py-spy was not run.
- The `updates/` and `inbox/` files. The service deletes each file after reading, so they are gone.
- Why `Volumes` shows 9 customers in the startup report; the tier discount (at most 6%) cannot explain a factor of 3.

## How to settle it (one command each, read-only)

- `py-spy dump --pid 31836 --locals` on `Service.price_requests` (frame `service.py:74`), then read `self.quoter`:
  `self.quoter.rates._rates["GOT-HAM"]`, `self.quoter.promotions._by_lane["GOT-HAM"]`,
  `self.quoter.agreements._by_customer["NORDVIK"]`, `self.quoter.fx._per_eur["SEK"]`.
- Compare the NORDVIK rate with the contract. A promotion factor near 0.33 or a rate revision with a lower `per_kg`
  points to hypotheses 1 or 2.

## Final answer

Not determined from the files. The likely cause is a lane-level state on GOT-HAM (a promotion with factor about
1/3, or a rate revision chosen by the string-compared revision check in `tariff.py:23`), which would affect only
NORDVIK because it is the only GOT-HAM customer. The py-spy reads listed above would confirm or rule this out.
{% endraw %}
