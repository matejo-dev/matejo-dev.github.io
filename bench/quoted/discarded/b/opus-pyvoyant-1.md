---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, PyVoyant + source, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary

NORDVIK only ships on lane `GOT-HAM`. The running service still prices that lane with an
old rate: **revision "9", 0.19 EUR/kg, effective 2026-10-01**. Every other part of the
NORDVIK price (agreement, volume tier, promotions, SEK exchange rate) checks out in the
live process. The most likely reason the lane is stale is that `RateBook.apply` compares
revisions as **strings**. That comparison says `"10" <= "9"`, so a December revision
numbered 10 or higher was thrown away as "not newer".

## Evidence

### 1. What the process actually used for a NORDVIK quote (verified live)

PyVoyant probe `p1` on `quoted/quoting.py:43`
(`amount = (net * self.fx.per_eur(currency)).quantize(CENT)`), capture seq 13 at
10:00:59.814Z, request `Q-000269` (NORDVIK, GOT-HAM, 2100 kg):

| local | value |
|---|---|
| `rate` | `Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=date(2026, 10, 1), source='RU-0124'` |
| `freight` | `399.00` (= 2100 × 0.19) |
| `promotions` | `[]` |
| `agreement` | `customer='NORDVIK', discount=0.05, source='AG-0149'` |
| `tier` | `base, discount 0` |
| `net` | `379.0500` |
| `currency` | `'SEK'` |

The output line is `program-output.txt:271`, `Q-000269 NORDVIK GOT-HAM 2100 kg 4,260.52 SEK`.
4260.52 / 379.05 = **11.24 SEK per EUR**, which is a normal rate. So the fx table is not
the problem. The discount is 5%, so the agreement is not the problem either (the
percent-or-share branch at `quoted/quoted/agreements.py:16` produced a sane share).

### 2. The NORDVIK lane is out of step with the other lanes (verified live)

In the same probe, every other lane seen used a revision effective **2026-12-01**:
`VRN-HAM` rev '12' (RU-0116), `MIL-HAM` rev '4', `CPH-HAM` rev '6', `CPH-RTM` rev '3',
`TRN-LYS` rev '5', `MIL-MUC` rev '7', `VRN-RTM` rev '2'. The one exception besides
GOT-HAM was `BLQ-ANR`, rev '7', effective 2026-11-01. GOT-HAM alone is still on an
October rate, and its revision number '9' is the only one seen at the 9→10 boundary.

### 3. Revisions are compared as text (verified in source)

- `quoted/quoted/model.py:14`: `revision: str`.
- `quoted/quoted/feeds.py:31`: `revision=document["revision"]`, passed through unconverted.
  The comment at `feeds.py:23` says the tariff desk exports every field as text. The
  probe confirms the live values are strings (`revision='9'`, `revision='12'`).
- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:`
  then counted as `not_newer` and dropped. With strings, `"10" <= "9"` is `True`
  (lexicographic), so revision 10, 11, … of a lane already at 9 is rejected silently.
  The same happens to any jump from one digit to two digits. VRN-HAM reached '12' without
  trouble, presumably because it went from '11' to '12', two strings of the same length.

### 4. The rejection happened at load time (from the output)

`program-output.txt:2`: `tariff: 12 lanes, 24 revisions applied, 3 not newer; …`. So the
book load on startup (10:59:37) rejected 3 revisions as "not newer". Because the service
logs nothing for each rejection, the output does not say which ones. NORDVIK quotes have
been at the same rate of about 2.03 SEK/kg since the first quote
(`program-output.txt:9`, Q-000007), which fits a wrong rate that was fixed at load time.

### 5. Size of the error (inferred)

The quote is "about a third" of the contract. That means the contract rate is about
0.57 EUR/kg (3 × 0.19), in line with the other December lane rates seen (0.44–0.66 EUR/kg).
That is consistent with a December GOT-HAM revision being lost, but the contract value
was **not** observed.

## What I could not see

- **The rejected document itself.** `feeds.handed_over` deletes each update file after
  reading it (`quoted/quoted/feeds.py:19`), and the load happened before I attached.
  I could not observe which 3 revisions were counted as `not_newer`, nor confirm that one
  of them was GOT-HAM revision ≥ 10. Some of the 3 may be genuine duplicate deliveries
  (`tariff.py:19-20`). A probe on `tariff.py:24` (`self.not_newer += 1`) stayed armed for
  about 2 minutes and caught nothing, because no new updates arrived in that time.
- **The contents of `RateBook._rates` and `FxTable._per_eur`.** The probe renders nested
  dicts as `{...}`. I saw rates and fx only through the values a quote used.
- **NORDVIK's contract rate.** It is not in the repository. The figure of one third is
  taken from the customer's report.
- I did not stop or change the service, and I did not touch `updates/` or `inbox/`. The
  PyVoyant session was closed (probes removed).

## Final answer

NORDVIK's only lane, `GOT-HAM`, is still priced with the stale October revision "9"
(0.19 EUR/kg, RU-0124), as the live probe on `quoting.py:43` shows. The other lanes run on
December revisions, and the agreement (5%), tier and SEK rate (11.24) are all correct.
The newer GOT-HAM revision was very likely dropped as "not newer" at startup (`3 not newer`
in the output), because `RateBook.apply` (`tariff.py:23`) compares the text revisions as
strings, so `"10" <= "9"` and every revision at 10 or above is rejected.
{% endraw %}
