---
layout: default
title: "Discarded first batch (5 runs): Opus 5.5, PyVoyant + source, run 1"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about a third of contract

**Status: root cause NOT confirmed.** The live values that would decide it could not be read
(see "What I could not see"). This document narrows the cause to a small set of in-memory
values and says which single read would settle it.

## What was done

- Read every source and config file under `quoted/`, the service output `program-output.txt`
  and `stderr.txt` (empty).
- PyVoyant: `attach(44740)` -> session `s1`, Python 3.14.11. Capabilities: `stacks` available,
  **`probes` unavailable**: "The temporary folder <home>\AppData\Local\Temp is open to
  <machine>\CodexSandboxUsers ... Start the server with TMP set to a folder only its user,
  SYSTEM and the Administrators can open." `set_probe(quoted/quoting.py, "net = freight * (1 -
  agreement.discount - tier.discount)")` was refused with the same message.
- `get_stacks(locals=true)` (readAt 2026-12-17T09:39:39Z): one thread, main, idle at
  `Service.run` `service.py:40` (`time.sleep`), only local `self = <Service at 0x1cacebb9940>`.
  `get_stacks` renders objects as `<Type at 0x...>`, so the rate book, agreements, FX table and
  promotions cannot be read through it.
- `close_session(s1)` -> "closed". The service was not stopped, paused or restarted; nothing was
  written into `quoted/`.

## Evidence

1. **The price is computed in one place, as a product of independent factors**
   (`quoted/quoted/quoting.py:34-43`):
   `amount = max(per_kg * kg, min_charge) * Π(promotion.factor) * (1 - agreement.discount - tier.discount) * fx.per_eur(currency)`.
   A uniform "one third" must come from one (or a combination) of these factors.

2. **NORDVIK's error is a constant multiplier, the same since startup.** All NORDVIK lines in
   `program-output.txt` are lane `GOT-HAM`, currency `SEK`, and lie exactly on
   2.02882 SEK/kg, with a floor of 480.51 SEK:
   - line 9, `Q-000007 NORDVIK GOT-HAM 1400 kg 2,840.35 SEK` (10:38:31) -> 2.028821 SEK/kg
   - line 381, `Q-000379 NORDVIK GOT-HAM 2360 kg 4,788.02 SEK` (10:40:23) -> 2.028822 SEK/kg
   - lines 81, 83, 156, 355: 220/140/180/180 kg -> 480.51 SEK each (the lane's `min_charge`,
     scaled by the same factors).
   Since `per_kg` and `min_charge` are scaled alike and the ratio never moves, the wrong factor
   was present from the first NORDVIK quote and did not change during the run.

3. **It was loaded with the initial book, not by a later update.** `report()` prints a `tariff:`
   line every time `take_updates()` applied at least one document (`service.py:37-38`). The output
   has exactly one such line, `program-output.txt:2`:
   `tariff: 12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies`.
   No update was applied after 10:38:28. The files were deleted after reading
   (`feeds.py:19`), so their content is gone from disk.

4. **Every candidate factor touches only NORDVIK.** `GOT-HAM` and `SEK` appear only on NORDVIK
   lines in the output (grep of `GOT-|SEK` vs `NORDVIK +GOT-HAM .* SEK$`, counts matched up to the
   lines being appended between the two reads). SEK is NORDVIK's currency only
   (`config/customers.json:10`). So the output cannot separate a lane-level cause from a
   customer-level one.

5. **The volume tier is excluded.** Tier discounts are at most 6 %
   (`config/settings.json:5-6`), far from a factor of about 1/3, and the per-kg ratio never
   changed while NORDVIK kept adding volume (`volumes.py:20-22`).

## Remaining candidates (inferred from code, not observed in memory)

Each of these can produce a constant factor near 1/3 loaded at startup; I could not see which
value is actually wrong.

| Candidate | Code that allows it | What would make it ~1/3 |
|---|---|---|
| NORDVIK agreement discount | `agreements.py:16` guesses the unit: a value `> 1` is a percentage, `<= 1` a share | A contract value meant as a percentage but `<= 1` (or a share of ~0.67) is stored as a ~67 % discount; `1` would become 100 % |
| Promotions on `GOT-HAM` stacking | `promotions.py:13-17`: `add` appends with no de-duplication by `source`, and `active` checks only `valid_to` (no start date; `feeds.promotion` reads no `valid_from`, `feeds.py:37-43`) | A re-delivered promotion is applied twice or three times (e.g. 0.7³ ≈ 0.34), or a future promotion is already applied |
| `GOT-HAM` rate revision | `tariff.py:23` compares `revision` as text (`model.py:14`, `feeds.py:31` do not convert), so `"10" <= "9"` is true | A newer revision is rejected as "not newer" (3 were) and an older, wrong rate stays in force |
| SEK exchange rate | `fx.py:14-15` stores whatever `per_eur` arrives, no sanity check | A SEK rate about a third of the real one (~3.7 instead of ~11) |

As a rough cross-check (general knowledge, not from this system): 2.03 SEK/kg is about
0.18 EUR/kg at ~11 SEK/EUR, while the EUR lanes in the log price around 0.4-0.56 EUR/kg, which is
consistent with "about a third" but does not say which factor caused it.

## What I could not see

- None of the in-memory values: `Quoter.agreements._by_customer["NORDVIK"]`,
  `Quoter.promotions._by_lane["GOT-HAM"]`, `Quoter.rates._rates["GOT-HAM"]` (revision, per_kg,
  source), `Quoter.fx._per_eur["SEK"]`, `Quoter.volumes._kg["NORDVIK"]`. Probes were refused
  (temp folder ACL on the PyVoyant server side), and `get_stacks` shows only `<Type at 0x...>`
  for these objects. Catching a `Quoter.quote` frame by sampling is not practical: the main
  thread sleeps 0.2 s per poll (`settings.json:2`) and a quote takes microseconds.
- The update files of the initial publish (deleted on read, `feeds.py:19`).
- NORDVIK's contract, so the expected price per kg is not known to me.

**The one read that settles it:** with probes working (PyVoyant server started with `TMP`
pointing to a folder only its user, SYSTEM and Administrators can open), a probe on
`quoting.py:41` (`net = freight * (1 - agreement.discount - tier.discount)`) during a NORDVIK
quote captures `rate`, `promotions`, `agreement` and `tier` by value, and one on `quoting.py:43`
adds the SEK rate through `currency`/`net`/`amount`. Whichever factor deviates is the cause; its
`source` attribute names the update document that brought it in.

## Final answer

NORDVIK's quotes are scaled by a constant wrong factor of about 1/3 that was loaded with the
tariff desk's initial publish at 10:38:28 and has not changed since (every NORDVIK quote is exactly
2.02882 SEK/kg, floor 480.51 SEK; only one `tariff:` report in the log). The factor must sit in
state used only by NORDVIK: its agreement discount (most exposed: `agreements.py:16` guesses
percentage vs share), stacked or not-yet-valid promotions on `GOT-HAM` (`promotions.py`), a
`GOT-HAM` revision mis-ordered by text comparison (`tariff.py:23`), or the SEK exchange rate.
Which one could not be confirmed, because PyVoyant probes were refused on this machine and the
update files were already deleted.
{% endraw %}
