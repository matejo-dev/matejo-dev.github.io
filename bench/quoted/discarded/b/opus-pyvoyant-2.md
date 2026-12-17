---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, PyVoyant + source, run 2"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of contract

## Summary

NORDVIK only ships on lane GOT-HAM. The running service prices that lane with an **old rate revision**
(revision `"9"`, effective 2026-10-01, 0.19 EUR/kg). Every other lane it holds is on a revision effective
2026-12-01. The rate book keeps the revision it already holds when a new one is "not newer", and it decides
that by comparing revision numbers **as text**: `"10" <= "9"` is true for strings. So a GOT-HAM revision
numbered 10 or higher was thrown away as "not newer", or revision 9 overwrote it. The discount, volume tier,
promotions and FX rate applied to NORDVIK are all ordinary, so the low price comes from the rate.

## Evidence

### 1. What the live process uses for a NORDVIK quote (verified now, PyVoyant)

Probe `p1` was set on `quoted/quoted/quoting.py:42` (`currency = self.currencies.get(...)`), inside
`Quoter.quote`. Capture seq 6 at 2026-12-17T10:06:28.248Z, request `Q-000192`, NORDVIK, GOT-HAM, 700 kg:

| local | value |
|---|---|
| `rate` | `Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'` |
| `freight` | `Decimal('133.00')` (= 700 × 0.19) |
| `promotions` | `[]` |
| `agreement` | `Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'` |
| `tier` | `Tier name='base', from_kg=0, discount=Decimal('0')` |
| `net` | `Decimal('126.3500')` |

The matching output line is `program-output.txt:194`: `Q-000192 NORDVIK GOT-HAM 700 kg 1,420.17 SEK`.
1,420.17 / 126.35 = 11.24 SEK per EUR. I did not read this rate directly (see below). It is a plausible
SEK rate, so the conversion step is not what divides the price by three.

### 2. Every other lane in the same captures is on a December revision (verified now, PyVoyant)

Captures seq 1–13 (other customers) show these rates, all `effective=2026-12-01`:
CPH-RTM rev `'3'` (RU-0111), TRN-LYS rev `'5'` (RU-0119), MIL-HAM rev `'4'` (RU-0113),
GOA-BCN rev `'3'` (RU-0126), VRN-HAM rev `'12'` (RU-0116), CPH-HAM rev `'6'` (RU-0123),
VRN-RTM rev `'2'` (RU-0104). GOT-HAM is the only captured lane still on an October revision. Its revision
number, 9, is exactly where text comparison starts to fail (9 → 10).

### 3. Revisions are compared as strings (verified now, source)

- `quoted/quoted/model.py:14`: `revision: str`.
- `quoted/quoted/feeds.py:31`: `revision=document["revision"]`. The value is stored as delivered. The comment at
  `feeds.py:23` says the tariff desk exports every field as text, and the captures show `revision='9'`,
  a str.
- `quoted/quoted/tariff.py:27`: `if current is not None and rate.revision <= current.revision:`
  → counted as `not_newer` and dropped. With strings, `"10" <= "9"` and `"11" <= "9"` are both True.
  Also, if revision 9 is applied after 10 or 11, `"9" <= "10"` is False, so 9 replaces the later revision.
- Updates are applied in file-name order (`quoted/quoted/feeds.py:13`, `sorted(folder.glob("*.json"))`).
  They are not applied in revision order, so either path can happen.

### 4. The service did reject revisions at load (verified now, output file)

`program-output.txt:2`: `tariff: 12 lanes, 24 revisions applied, 3 not newer; ...`. Some revisions were
dropped as "not newer". This line is the only load report, so the whole book arrived in one batch at
11:05:28 and no rate update has come since.

### 5. The other price factors are ordinary (verified now, PyVoyant + source)

- NORDVIK's agreement is 5 % (`0.05`, AG-0149). That is in line with the others (FJORDLINE 0.05, BRENNER 0.04,
  DELTAFRUIT 0.06, ALBATROS 0.075, HANSEATIC 0.09, GARDA 0.125). The percentage-or-share rule at
  `quoted/quoted/agreements.py:16` does not cause the problem here.
- Tier is `base` (no discount). There is no active promotion on GOT-HAM.
- Currency `SEK` comes from `quoted/config/customers.json`. NORDVIK is the only SEK customer, so the effect
  could look like an FX problem. Point 1 shows the EUR net is already low before conversion.

## What I could not see

- **The update files.** `updates/` is emptied as files are read (`feeds.py:24`, `path.unlink()`), and the
  book was loaded at 11:05:28, before I attached. I did not see which three revisions were dropped, or
  whether a GOT-HAM revision 10+ existed or what it said. "GOT-HAM rev ≥10 was lost" is an **inference**
  from the old effective date, from revision 9 being the last single-digit revision, and from the string
  comparison. I did not observe it.
- **The contract rate.** I have no NORDVIK contract. "About a third" comes from the customer report. A
  current GOT-HAM rate near 0.57 EUR/kg would fit it, but I did not see that value.
- **The FX table.** `FxTable._per_eur` was rendered only as `{...}`. The SEK rate (~11.24) is computed from
  the output line and the captured `net`, not read from memory.
- **The rest of the rate book.** `RateBook._rates` was rendered as `{...}`. I saw only the 8 lanes that
  showed up in captures. I could not check whether another lane (e.g. among the 12) is also stuck. Any lane
  whose revisions pass from one digit to two is exposed to the same fault.
- I could not test the fix live (that would mean a restart and changing program files, both forbidden).

The PyVoyant session `s1` was closed (`close_session` → `closed`), which also removed probe `p1`.

## Final answer

`RateBook.apply` (`quoted/quoted/tariff.py:27`) compares rate revisions as strings
(`revision: str`, `model.py:14`). So for GOT-HAM a two-digit revision such as `"10"` counts as "not newer"
than `"9"`: it is dropped, or overwritten by revision 9. The live process therefore prices NORDVIK's only
lane with the stale October revision 9 (0.19 EUR/kg, RU-0124, seen in probe capture of Q-000192), while
every other lane uses its December revision. The quotes come out at about a third of the contract.
{% endraw %}
