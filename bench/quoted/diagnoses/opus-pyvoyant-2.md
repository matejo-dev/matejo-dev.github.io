---
layout: default
title: "Opus 5.5, PyVoyant + source, run 2: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary

NORDVIK's quotes are all on lane `GOT-HAM`. In memory, the service holds an **October** rate for that lane
(revision `'9'`, effective 2026-10-01, 0.19 EUR/kg). Every other lane I observed holds a December rate. The
newer GOT-HAM revision was almost certainly discarded as "not newer": `RateBook.apply` compares revision
numbers **as strings**, so `'10'` (or `'11'`, `'12'`) counts as older than `'9'`. NORDVIK's discount, volume
tier, promotions and exchange rate all look normal. The only abnormal input is the per-kg rate.

## Evidence

### 1. Live values inside `Quoter.quote` (PyVoyant)

- `attach(pid=36052)` gave session `s1`. Python is 3.14.11 and probes are available.
- `set_probe(file="quoted/quoting.py", content="amount = (net * self.fx.per_eur(currency)).quantize(CENT)")`
  installed probe `p1` at `quoted/quoted/quoting.py:43` (just before the FX conversion), with the state Armed.
- `get_captures` returned 5 captures between 10:35:17Z and 10:35:18Z (UTC). The captured locals were:

| Request | Customer | Lane | `rate` (per_kg, revision, effective, source) | promotions | agreement discount | tier | `net` |
|---|---|---|---|---|---|---|---|
| Q-000174 | ALBATROS | MIL-MUC | 0.44, `'7'`, 2026-12-01, RU-0125 | none | 0.075 | base | 716.32000 |
| Q-000175 | ALBATROS | VRN-HAM | 0.61, `'12'`, 2026-12-01, RU-0116 | none | 0.075 | base | 665.81500 |
| Q-000176 | BRENNER | VRN-HAM | 0.61, `'12'`, 2026-12-01, RU-0116 | none | 0.04 | base | 245.9520 |
| **Q-000177** | **NORDVIK** | **GOT-HAM** | **0.19, `'9'`, 2026-10-01, RU-0124** | none | 0.05 (AG-0149) | base | 133.5700 |
| Q-000178 | ELBWERK | MIL-HAM | 0.52, `'4'`, 2026-12-01, RU-0113 | PR-0128 ×0.90 | 0.08 | base | 318.614400 |

- These captures match the printed quotes in `program-output.txt`. For example, `11:35:18 Q-000177 NORDVIK GOT-HAM 740 kg 1,501.33 SEK`:
  740 × 0.19 = 140.60, then × (1 − 0.05) = 133.57 EUR, then × FX ≈ 11.24 = 1,501.33 SEK.
- NORDVIK is the only capture whose rate is dated before December. Its discount of 5% (already stored as a
  share, so it was not mis-scaled by `agreements.py:16`) is ordinary. Its tier is `base`. No promotion is
  active on its lane.
- FX for SEK is not the problem. Every NORDVIK quote in `program-output.txt` equals weight × 0.19 × 0.95 × ~11.24.
  For example, Q-000109: 1100 kg gives 2,231.70 SEK, and 2231.70 / 198.55 = 11.240. That is a plausible
  SEK-per-EUR rate, and it is the same in every NORDVIK quote.

### 2. The code that discards newer revisions

- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:` keeps the
  existing rate and counts the incoming one as `not_newer`.
- `quoted/quoted/model.py:14`: `revision: str`. `quoted/quoted/feeds.py:30`: `revision=document["revision"]`,
  with no conversion. `feeds.py:23` says the tariff desk exports every field as text.
- String comparison is lexicographic. I checked it with `python -c "print('9'<='10', '10'<='9', '12'<='9')"`,
  which printed `False True True`. So once a lane holds revision `'9'`, revisions `'10'` to `'89'` are all
  rejected as "not newer".
- The service log line `11:34:22 tariff: 12 lanes, 24 revisions applied, 3 not newer; ...`
  (`program-output.txt`, line 2) shows that 3 revisions were rejected while the book was loaded.
- Other lanes did not hit this, or were not affected by it. VRN-HAM moved through two-digit revisions (now
  `'12'`), and MIL-MUC and MIL-HAM are still on single digits. A lane that crosses from `'9'` to `'10'` is
  the exact case that fails. GOT-HAM's held revision is `'9'`.

### 3. Size of the error

- The held rate is 0.19 EUR/kg. "About a third of the contract" implies a contract rate of about 0.55–0.60
  EUR/kg. This is an inference: I did not see the contract or the newer revision document.

## What I could not see

- **The rejected GOT-HAM revision itself.** Update files are deleted once they are read (`feeds.py:19`), and
  `quoted/updates/` is empty now. `RateBook` stores only the winning rate, and the probe renders
  `self.rates._rates` only as `{...}`. So I cannot show its revision number, its per-kg value, or that it is
  one of the 3 "not newer" rejections. The other 2 or 3 could be genuine duplicate deliveries, which the
  docstring at `tariff.py:19-21` describes.
- An alternative I cannot rule out: the newer revision may have been read **before** `'9'` (files are applied
  in name order, `feeds.py:14`). In that case `'9'` replaced it, because `'9' <= '10'` is False, and the
  replacement was counted as "applied". The cause is the same string comparison either way.
- I did not see NORDVIK's contract, so I could not check the "one third" ratio exactly.
- I observed only 5 quotes live, one of them NORDVIK's. All 12 lanes were not inspected. Other lanes could hold
  a stale rate that no customer has complained about yet (inferred from the mechanism).
- The `effective` date is never used when a rate is chosen (`tariff.py:16-28`). So an October rate keeps
  pricing with nothing printed to show it.

PyVoyant session `s1` was closed (`close_session` returned `closed`). The service was not stopped, and no
files of the program, `updates/` or `inbox/` were written.

## Final answer

`RateBook.apply` (`quoted/quoted/tariff.py:23`) compares rate revisions as text (`revision: str`,
`model.py:14`). For lane GOT-HAM, which only NORDVIK uses, that made the newer two-digit revision look older
than `'9'`, so the newer rate was discarded. The live process still prices GOT-HAM at the October revision
`'9'` (RU-0124, 0.19 EUR/kg, effective 2026-10-01), captured in `Quoter.quote` for Q-000177, while every other
lane observed is on a December rate. This gives NORDVIK quotes of about one third of its contract rate.
{% endraw %}
