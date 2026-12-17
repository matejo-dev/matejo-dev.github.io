---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, source and output only, run 3"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about a third of contract

## Summary

The wrong amount is already present in the **EUR rate the service held for lane GOT-HAM**.
NORDVIK is the only customer that ships on GOT-HAM. Its SEK exchange rate and its agreement
discount look normal. The most likely way the service came to hold an old (or wrong) GOT-HAM
revision is that `RateBook.apply` compares **revision identifiers as text**, so "9" counts as
newer than "10". The documents the service consumed were deleted, so the actual GOT-HAM
revisions cannot be checked. This last step is the best-supported hypothesis, not something
I observed.

## What the program computes

Price = `max(per_kg * kg, min_charge)` × each active promotion factor × `(1 - agreement - tier)`
× `fx[currency]`, rounded to cents (`quoted/quoted/quoting.py:34-43`).

NORDVIK is the only customer priced on lane GOT-HAM and the only one billed in SEK
(`quoted/config/customers.json`; every NORDVIK line in `program-output.txt` is GOT-HAM/SEK, and no
other customer uses that lane or currency). Any input that is specific to that lane or to SEK
reaches NORDVIK and nobody else. That fits the report that only NORDVIK is affected.

## Evidence from the output

All figures below were computed by me from `program-output.txt`. I checked the arithmetic with
`python -c` during this session.

1. **NORDVIK's input state did not change during the run.** There is one `tariff:` report
   (`program-output.txt:2`, 11:11:56), and `Service.run` prints one only after a pass that took
   updates (`quoted/quoted/service.py:37-38`). So every quote was priced against the same book.
   Every NORDVIK quote above the minimum works out to the same 2.028819 SEK/kg, e.g.
   Q-000099 4,828.59 / 2380 kg (line 101) and Q-000007 2,840.35 / 1400 kg (line 9). The volume
   tier never changed either.
2. **The minimum charge is involved, so the ratio min_charge / per_kg can be recovered.**
   Q-000079 (220 kg, line 82) and Q-000081 (140 kg, line 83) both cost 480.51 SEK, and Q-000063
   (240 kg, line 65) costs 486.92 = 240 × 2.02882. So min_charge / per_kg = 480.51 / 2.02882 =
   **236.84 kg = 45 / 0.19** (also 90/0.38, 135/0.57).
3. **The numbers come out exactly with ordinary inputs and a GOT-HAM rate of 0.19 EUR/kg (min 45 EUR).**
   0.19 × 0.95 × 11.24 = 2.02882 SEK/kg, and 45 × 0.95 × 11.24 = 480.51 SEK. Both match the
   output to every digit. That decomposition is a 5 % agreement and SEK at 11.24 per EUR, both
   plausible. I cannot prove those factors: the product is fixed, the individual values are not.
4. **The exchange-rate data looks sane.** The same method applied to FJORDLINE (DKK) gives
   CPH-HAM 2.196972 DKK/kg and CPH-RTM 2.934017 DKK/kg (lines 114, 76). These equal
   0.31 × 0.95 × 7.46 and 0.414 × 0.95 × 7.46, which is a realistic DKK rate. The fx table is not
   producing junk for other currencies.
5. **0.19 EUR/kg is far out of line with the rest of the book.** After discounts, the EUR lanes
   price at about 0.28–0.68 EUR/kg: MIL-HAM about 0.40–0.43, VRN-HAM 0.52–0.59, TRN-RTM 0.63–0.68,
   BLQ-HAM 0.51–0.55, TRN-LYS 0.28–0.31. Undiscounted list rates I derived from customers who
   share a lane include MIL-HAM 0.468, VRN-HAM 0.61 and TRN-RTM 0.74. NORDVIK's effective
   ≈ 0.18 EUR/kg is about a third of a typical lane. Three times the rate, **0.57 EUR/kg with a
   135 EUR minimum**, keeps the observed 236.84 ratio and sits in the normal range. That matches
   the customer's "about a third".
6. **Other explanations fit the numbers badly.**
   - *Wrong SEK rate.* With a normal GOT-HAM rate (around 0.57) and a normal discount, the
     implied SEK rate would be about 3.5–4.0, and no decomposition with round inputs reproduces
     both observed constants.
   - *Agreement misread.* The percentage/share heuristic at `quoted/quoted/agreements.py:16`
     turns "0.65" (meant as 0.65 %) into 65 %. With a 0.57 rate this needs a discount of
     0.6833, which is not a value anyone would enter.
   - *Volume tier.* It can subtract at most 6 % (`quoted/config/settings.json`).

## Mechanism: how the service can keep the wrong GOT-HAM revision

- `feeds.rate` turns per_kg, min_charge and effective into numbers and dates, but passes
  `revision` through as the raw string (`quoted/quoted/feeds.py:31`). The comment at
  `quoted/quoted/feeds.py:23` says the tariff desk exports every field as text. `Rate.revision`
  is declared `str` (`quoted/quoted/model.py:14`).
- `RateBook.apply` keeps a revision only if `rate.revision > current.revision`
  (`quoted/quoted/tariff.py:23`). Because both are strings, this is a lexical comparison. Checked
  this session: `python -c "print('10' <= '9')"` prints `True`.
  - If revision "10" arrives after "9", it is counted as "not newer" and dropped.
  - If the old "9" arrives after "10", it replaces it.
- It fits "today". After a restart the service is empty, and the tariff desk republishes the
  whole book (`quoted/README.md`). The startup line shows that today's replay rejected revisions:
  "24 revisions applied, **3 not newer**" (`program-output.txt:2`). With text comparison, any lane
  whose revision numbers cross a digit boundary can end the replay on an old revision. The bug
  shows up only where the old and new rates differ a lot, which is what GOT-HAM would need for
  this report.
- Nothing ever reads `Rate.effective` (`quoted/quoted/model.py:15`, unused in
  `quoted/quoted/quoting.py`). So a revision is not checked against its effective date either.

## What I could not see

- **The input documents.** `feeds.handed_over` deletes each file once it is read
  (`quoted/quoted/feeds.py:19`). `updates/` and `inbox/` now contain only `.keep`. Running
  `timeout 5 python -m quoted` printed only `quoted started`. So I could not see:
  - GOT-HAM's revisions, their identifiers or the order they came in;
  - NORDVIK's agreement value;
  - the SEK rate;
  - the GOT-HAM promotions;
  - NORDVIK's month-to-date volume.
- **Which revisions were rejected.** The service logs only counts (`quoted/quoted/service.py:64-68`).
  The 3 "not newer" may have been harmless re-deliveries on other lanes.
- **The contract.** I don't have NORDVIK's contract, so the 0.57 / 135 rate is inferred from
  "about a third" and the observed ratio. It was not read anywhere.
- **Promotions.** I cannot rule out promotion factors that multiply to about 1/3.
  `Promotions.add` appends without de-duplicating (`quoted/quoted/promotions.py:13-14`), so a
  promotion delivered twice is applied twice. The tariff desk does re-deliver
  (`quoted/quoted/tariff.py:19-20`).
  - With a 0.38 rate, one 0.5 promotion gives 0.19, a third of 0.57 only if the contract is 0.57.
  - With a 0.76 rate, a re-delivered 0.5 promotion gives a quarter, not a third.
  - The numbers cannot tell a stale rate apart from such a promotion. Only the deleted
    documents can.
- **Experiment not run.** I planned a check that feeds synthetic revisions "9"/"10" and a
  duplicated promotion into `updates/`. The command was not permitted in this session, so the
  lexical comparison is shown only by the Python one-liner above, not end to end through the
  service.

## What would confirm it

Get from the tariff desk the GOT-HAM rate documents in today's republished book, with their
`revision` strings and file names. If GOT-HAM has revisions whose text order differs from their
numeric order (e.g. "9" and "10"), and the one left in force has per_kg 0.19 / min 45, this
diagnosis is confirmed. If the GOT-HAM rate in force is 0.57, look at the GOT-HAM promotions
(including duplicates) instead.

## Final answer

NORDVIK's quotes are low because the GOT-HAM rate in memory is about a third of its contract
rate: the output is reproduced exactly by 0.19 EUR/kg with a 45 EUR minimum, while SEK conversion
and the agreement discount behave normally. The most likely reason is that `RateBook.apply`
(`quoted/quoted/tariff.py:23`) compares revision identifiers as strings (`feeds.py:31` never
converts them), so in today's republished book an old GOT-HAM revision won over the current one
(e.g. "9" > "10"). Today's startup shows "3 not newer". I could not confirm this lane by lane,
because the service deletes the documents it reads and logs only counts.
{% endraw %}
