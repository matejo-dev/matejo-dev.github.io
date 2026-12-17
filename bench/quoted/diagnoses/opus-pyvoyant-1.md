---
layout: default
title: "Opus 5.5, PyVoyant + source, run 1: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

## Summary

NORDVIK ships only on lane GOT-HAM. The running service prices that lane with an **old
rate revision** (revision `"9"`, effective 2026-10-01, 0.19 EUR/kg). Every other lane is
priced with a revision effective 2026-12-01. Rate revisions are compared **as strings**
in `RateBook.apply` (`quoted/quoted/tariff.py:23`). With string comparison, `"10"` and
anything up to `"89"` sort *before* `"9"`. So once GOT-HAM reached revision 9, a later
revision 10 or higher was counted as "not newer" and dropped. If it arrived first, revision
9 replaced it. Agreement, volume tier, promotions and exchange rate for NORDVIK are all
normal. The only abnormal input is the rate.

## Evidence

### 1. Where NORDVIK's price goes wrong (live probe)

I attached PyVoyant to pid 40808 (session `s1`, CPython 3.14.11) and placed probe `p1` on
`quoted/quoted/quoting.py:44` (`self.volumes.add(...)`). That line runs after the amount
is computed. One NORDVIK capture (seq 1, request `Q-000184`, 640 kg, GOT-HAM):

| local | value |
|---|---|
| `rate` | `Rate lane='GOT-HAM', per_kg=0.19, min_charge=45.00, revision='9', effective=2026-10-01, source='RU-0124'` |
| `freight` | `121.60` (= 640 × 0.19, line 35) |
| `promotions` | `[]` |
| `agreement` | `discount=0.05, source='AG-0149'` |
| `tier` | `base`, discount 0 |
| `net` | `115.5200` (= 121.60 × 0.95, line 41) |
| `currency` | `'SEK'` |
| `amount` | `1298.44` (= 115.52 × 11.24 SEK/EUR, line 43) |

Seq 2 (`Q-000185`, 1340 kg) shows the same rate, agreement and tier: freight 254.60,
net 241.87, amount 2718.62 SEK.

- The discount is 5%, so the agreement is not the problem. The share-or-percent heuristic
  at `agreements.py:16` gives 0.05, which is sensible.
- The tier is `base`, so volumes are not the problem.
- SEK/EUR comes out at about 11.24 (1298.44 / 115.52, and 4503.98 / 400.71 in a later
  capture). That is a plausible rate, so FX is not the problem.
- That leaves the rate: 0.19 EUR/kg from an October revision.

### 2. GOT-HAM is the only lane on a stale revision (live probe)

Captures 1–40 of `p1` covered 10 of the 12 lanes:

| lane | revision | effective | per_kg |
|---|---|---|---|
| BLQ-HAM | 15 | 2026-12-01 | 0.60 |
| CPH-HAM | 6 | 2026-12-01 | 0.31 |
| CPH-RTM | 3 | 2026-12-01 | 0.46 |
| GOA-BCN | 3 | 2026-12-01 | 0.54 |
| **GOT-HAM** | **9** | **2026-10-01** | **0.19** |
| MIL-HAM | 4 | 2026-12-01 | 0.52 |
| TRN-LYS | 5 | 2026-12-01 | 0.36 |
| TRN-RTM | 8 | 2026-12-01 | 0.74 |
| VRN-HAM | 12 | 2026-12-01 | 0.61 |
| VRN-RTM | 2 | 2026-12-01 | 0.66 |

GOT-HAM is the only lane whose rate in force is not the December revision. It is also the
only lane held at revision `"9"`, the one value that every two-digit revision from `"10"`
to `"89"` sorts below as text. Its 0.19 EUR/kg is roughly a third of the December rates
on comparable lanes (0.52–0.74). That matches the customer's "about a third". The ratio
is an inference: I did not see NORDVIK's contract rate.

Every capture shows `RateBook applied=24, not_newer=3`. The same figures were printed at
startup (`program-output.txt` line 2: `24 revisions applied, 3 not newer`). So three
revisions of the initial book were rejected as "not newer". Each of them was a duplicate
or a newer revision dropped by this bug.

### 3. The faulty comparison (source)

- `quoted/quoted/tariff.py:23`:
  `if current is not None and rate.revision <= current.revision:`.
  `Rate.revision` is a `str` (`quoted/quoted/model.py:14`).
- `quoted/quoted/feeds.py:30` copies `document["revision"]` unconverted. The comment at
  `feeds.py:23` says the tariff desk exports every field as text.
- So the comparison is lexicographic: `"10" <= "9"` is `True`. A GOT-HAM revision 10 that
  arrives after 9 is counted in `not_newer` and dropped. A revision 10 that arrives before
  9 is overwritten by 9, because `"9" <= "10"` is `False`.
- The live captures confirm `revision` is text (`revision='9'`, quoted).
- Other customers are unaffected because their lanes either never crossed from `"9"` to a
  two-digit revision or are still single-digit. BLQ-HAM at `"15"` and VRN-HAM at `"12"`
  were accepted, which is consistent with predecessors that sort lower as text (for
  example `"14"`, `"11"`, `"1"`).

## What I could not see

- **The rejected revision itself.** Update files are deleted once read
  (`feeds.py:19`), and `quoted/updates/` is empty. `RateBook` keeps no record of rejected
  revisions: `tariff.py:24` only increments a counter. I put probes on `tariff.py:24`
  (`p2`), `tariff.py:26` (`p4`) and `service.py:45` (`p5`). No update arrived during about
  2.5 minutes of observation, so none of them fired. As a result, I did not directly see
  a GOT-HAM revision `"10"` (or higher), its rate, or which of the three `not_newer`
  rejections it was.
- **NORDVIK's contract rate.** "About a third" is the customer's figure. The
  0.19 vs roughly 0.57 EUR/kg ratio is inferred from other lanes.
- **Two lanes were never captured.** BLQ-ANR and MIL-MUC were not quoted during the probe
  window, so I have not checked their revisions.
- **The full in-memory book.** PyVoyant renders nested containers as `{...}`, so the
  `RateBook._rates` dict could not be read as a whole.

PyVoyant session `s1` was closed; that also removed its probes. The service was not
stopped, and no files in `quoted/` were modified.

## Final answer

NORDVIK's quotes are low because the service still prices lane GOT-HAM, NORDVIK's only
lane, with revision "9" of the rate (0.19 EUR/kg, effective 2026-10-01). Every other lane
uses its December revision. `RateBook.apply` (`quoted/quoted/tariff.py:23`) compares
revisions as strings (`rate.revision <= current.revision`), and `"10"` sorts before `"9"`.
As a result, the newer GOT-HAM revision of the tariff book was counted as "not newer" and
discarded, or was overwritten by revision 9, which left that lane on its old rate. The
agreement (5%), volume tier (base) and SEK exchange rate are all correct.
{% endraw %}
