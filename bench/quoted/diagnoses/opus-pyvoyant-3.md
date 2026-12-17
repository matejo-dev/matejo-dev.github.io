---
layout: default
title: "Opus 5.5, PyVoyant + source, run 3: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary

NORDVIK's quotes are all on lane `GOT-HAM`. The running service prices that lane from an old
rate: revision `'9'`, effective 2026-10-01, at 0.19 EUR/kg. Every other lane I saw uses a rate
effective 2026-12-01. The most likely reason (inferred, see "What I could not see") is that
`RateBook.apply` compares revisions **as strings** (`quoted/quoted/tariff.py:23`,
`rate.revision <= current.revision`, where `revision` is the raw text from the feed,
`quoted/quoted/feeds.py:31`). Text comparison puts `"10"` before `"9"`, so the December
revision `"10"` (or anything higher) for GOT-HAM was counted as "not newer" and thrown away, and
revision `"9"` stayed in the book.

## Evidence

### 1. What NORDVIK is priced with (live process, PyVoyant)

I put a probe on `quoted/quoted/quoting.py:43`
(`amount = (net * self.fx.per_eur(currency)).quantize(CENT)`), in `Quoter.quote`.

- Capture seq 1, request `Q-000245`, NORDVIK, GOT-HAM, 360 kg:
  - `rate = <Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>`
  - `freight = 68.40`, `promotions = []`
  - `agreement = <Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>`
  - `tier = base (0)`, `net = 64.9800`, `currency = 'SEK'`
  - The output line is `program-output.txt:247`: `Q-000245 NORDVIK GOT-HAM 360 kg 730.38 SEK`, so 64.98 × 11.24 = 730.38.
- Capture seq 4, `Q-000249`, NORDVIK, GOT-HAM, 2160 kg: the same rate (`revision='9'`,
  `effective=2026-10-01`, `per_kg=0.19`), `net = 389.8800`. The output line is
  `program-output.txt:251` (4,382.25 SEK = 389.88 × 11.24).

### 2. The other customers use current (December) rates

From the same probe:
- seq 2, HANSEATIC, BLQ-HAM: `revision='15'`, `effective=2026-12-01`, `per_kg=0.60`.
- seq 3 and seq 5, DELTAFRUIT and GARDA, TRN-LYS: `revision='5'`, `effective=2026-12-01`, `per_kg=0.36`.

GOT-HAM is the only lane I saw whose rate is from before December. It is also the only lane I
saw at revision `'9'`, the last single-digit revision before `'10'`.

### 3. I ruled out the exchange rate, the agreement, the volume tier and promotions

- FX: a probe on `quoted/quoted/fx.py:19` (`FxTable.per_eur`) captured
  `_per_eur={'EUR': Decimal('1'), 'SEK': Decimal('11.24'), 'DKK': Decimal('7.46')}` (seq 42, 45).
  11.24 SEK/EUR is a plausible rate, and it matches the printed amounts exactly (section 1).
- Agreement: NORDVIK's discount is 0.05 (5 %), already stored as a share (seq 1). It is not the
  percentage-or-share ambiguity of `quoted/quoted/agreements.py:16`.
- Tier: `base`, 0 discount. Promotions: none on GOT-HAM. Neither one lowers the price.
- So the low price comes only from `freight = per_kg × weight` with `per_kg = 0.19`.

### 4. The code that rejects newer revisions

- `quoted/quoted/feeds.py:31`: `revision=document["revision"]` stores the revision as text. The
  comment at `feeds.py:23` says the tariff desk exports every field as text, and `model.py:14`
  types it as `str`.
- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:`
  compares strings, so `"10" <= "9"` is `True`. The new revision is counted in `not_newer` and
  dropped (`tariff.py:24-25`).
- Startup report, `program-output.txt:2`: `tariff: 12 lanes, 24 revisions applied, 3 not newer`.
  So 3 revisions were rejected as "not newer". The live `RateBook` still showed `applied=24,
  not_newer=3` at 10:40:57 UTC (probe on `tariff.py:32`, seq 41/43), which means no update has
  arrived since startup.

### 5. Size of the error

At 0.19 EUR/kg, NORDVIK being charged "about a third" means its contract rate is about
0.55–0.60 EUR/kg on GOT-HAM. That is the size of December rates on other lanes (BLQ-HAM 0.60).
This fits a December GOT-HAM revision that was never applied. This is an inference: I did not
see the contract or the rejected revision's value.

## What I could not see

- **The rejected update documents.** `feeds.handed_over` deletes each file once it is read
  (`feeds.py:19`), and all updates were applied at 11:39:19, before I attached. So I could not see
  that one of the 3 "not newer" revisions was GOT-HAM revision `"10"` (or higher), or what
  `per_kg` it carried. The other "not newer" ones may be real duplicates, which the tariff desk
  sends on purpose (`tariff.py:19-20`).
- **The full rate book.** The renderer shows the `RateBook._rates` entries only as `<Rate>`, and
  cuts the dict after 10 lanes (seq 41). I saw the full rate only for the lanes that came through
  `Quoter.quote` in my captures.
- **NORDVIK's contract.** "About a third" is the customer's figure. I did not check it.
- No probe was ever on `RateBook.apply`, because no update arrived while I was attached.

Other things I noticed that do not explain this bug: `Promotions.active` compares `valid_to`
with an aware UTC `now`, which works here. `Volumes.carry_over` replaces the figure for a
customer instead of adding to it. That is by design according to its docstring.

The session was closed (`close_session` → `closed`). I did not stop the service and did not
touch `updates/`, `inbox/` or any program file.

## Final answer

`RateBook.apply` (`quoted/quoted/tariff.py:23`) decides whether a revision is newer by comparing
the revision strings, so `"10"` counts as older than `"9"`. The December rate revision for lane
GOT-HAM (NORDVIK's only lane) was therefore discarded as "not newer" at startup. NORDVIK is still
quoted the October revision `'9'` at 0.19 EUR/kg (seen live in `Quoter.quote`), about one third
of its current contract rate.
{% endraw %}
