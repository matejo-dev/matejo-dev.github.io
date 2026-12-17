---
layout: default
title: "Haiku 5.5, PyVoyant + source, run 2: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes about a third of the contract price

Scope: process 28036 (`python -m quoted`, CPython 3.14.11), read with PyVoyant
(observe profile, session `s1`, closed at the end). The service was not stopped,
restarted or paused, and no file in `quoted/updates/`, `quoted/inbox/` or the
program was written.

## Short version

NORDVIK prices on lane GOT-HAM are computed from rate revision `'9'` (RU-0124,
0.19 per kg). The rate book compares revisions as text, so a revision `'10'`
(or any revision that sorts below `'9'` as text) is refused as "not newer". The
startup log says 3 revisions were refused. I could not see which ones they were,
so whether the correct GOT-HAM revision is one of them is a hypothesis, not a
verified fact.

## Evidence

### 1. What the live process uses for NORDVIK (verified now)

Probe on `quoted/quoted/quoting.py:43` (`amount = (net * self.fx.per_eur(currency)).quantize(CENT)`),
capture seq 122, quote Q-000308:

- request: `customer='NORDVIK', lane='GOT-HAM', weight_kg=1680`
- rate: `per_kg=0.19, min_charge=45.00, revision='9', effective=2026-10-01, source='RU-0124'`
- freight: `319.20` (= 1680 × 0.19, no minimum applied)
- promotions: `[]`
- agreement: `discount=0.05, source='AG-0149'`
- tier: `base`, discount 0
- net: `303.2400`, currency `'SEK'`

Probe on `quoted/quoted/quoting.py:41`, capture seq 11-25 range and seq 15 (Q-000245,
Q-000249): the same rate `revision='9'`, `source='RU-0124'`, 0.19 per kg for every NORDVIK
request seen (Q-000245, Q-000249, Q-000308).

Other lanes in the same live window carried revisions such as `'12'`, `'4'`, `'3'`,
`'15'`, `'5'`, `'8'`, `'7'`. Only GOT-HAM is used by NORDVIK in the output.

### 2. The price arithmetic is consistent with that rate (verified now)

`quoting.py:35` (`freight = max(rate.per_kg * request.weight_kg, rate.min_charge)`) and
`quoting.py:41` (`net = freight * (1 - agreement.discount - tier.discount)`) reproduce the
captured `freight` and `net` values exactly.

Currency step: I computed `2380 × 0.19 × 0.95 × 11.24 = 4828.59` with the venv interpreter
(`python -I -c`), which matches `program-output.txt` for Q-000099 (`4,828.59 SEK`). So the
SEK factor in use is 11.24 per EUR (inferred from this match, not read directly; the FX
table is truncated in the probe rendering). FX and the agreement value (0.05) do not explain
a factor of three.

### 3. The mechanism: revisions are compared as text (verified now, code read)

- `quoted/quoted/tariff.py:23`: `if current is not None and rate.revision <= current.revision:`
  The comparison is on `str` values. `tariff.py:16-28` is `RateBook.apply`, which refuses the
  revision and increments `not_newer` (`tariff.py:24`).
- `quoted/quoted/model.py:14`: `revision: str`. `quoted/quoted/feeds.py:31`
  (`revision=document["revision"]`) keeps the value as delivered. `feeds.py:23` says the tariff
  desk exports every field as text, so `'10'` arrives as a string.
- Check run with the venv interpreter: `'10' <= '9'` is `True`; `int('10') <= int('9')` is
  `False`. So under the current code a revision `'10'` cannot replace `'9'`.
- `quoted/quoted/service.py:64-68` and `program-output.txt` line 2:
  `tariff: 12 lanes, 24 revisions applied, 3 not newer; ...`. Three revisions were refused at
  startup. `RateBook.not_newer` is still 3 in the live probe rendering (`applied=24, not_newer=3`),
  so no refusal has happened since the start.

### 4. What I ruled out (verified now unless marked)

- Agreement: `agreements.py:16` correctly reads 0.05 as a share (`'5'` would be turned
  into 0.05 as a percentage). NORDVIK's agreement is 5%. Whether 5% is the contract figure
  I could not check (see below).
- Promotion: none active on GOT-HAM (`promotions: []` in every NORDVIK capture).
- Volume tier: `base` (no discount) for NORDVIK.
- Minimum charge: not binding at 1400-2380 kg (`freight` equals `kg × 0.19`). It is binding
  for the 140 kg and 220 kg quotes in `program-output.txt` (Q-000079, Q-000081, both `480.51`
  SEK), consistent with min_charge 45.00 EUR at 11.24 (not separately probed).
- Currency mapping: `config/customers.json` maps NORDVIK to SEK, and the SEK amounts match
  a factor of about 11.24 per EUR (section 2). That factor is not a third-sized error.
- Other customers: I did not check their prices against contracts. Their captured values
  (for example ALBATROS on MIL-HAM, Q-000307) follow the same formula as NORDVIK's.

## Hypothesis: a missing GOT-HAM revision

If the tariff desk sent GOT-HAM revision `'10'` (or any later revision whose text sorts below
`'9'`), `RateBook.apply` refused it and the book kept `'9'` at 0.19 per kg. A third of the
contract would then correspond to a contract rate of about 0.57 per kg. That fits "about a
third", but I have not verified the number. **Not verified:** whether a GOT-HAM revision was
among the 3 refused at startup, and what its rate was.

## What I could not see

- The content of the 3 refused revisions. The `updates/` files were deleted when read
  (`feeds.py:19`), and the process does not keep them. `program-output.txt` does not name them.
- The contract value for NORDVIK and its effective date. Nothing in this folder records it.
- Whether the tariff desk ever sent a later GOT-HAM revision, or whether the revision scheme
  is `'9'`/`'10'`-style at all (the other lanes use one- and two-digit numbers, e.g. `'15'`
  for BLQ-HAM, which would also be refused against `'9'` if it arrived after it).
- The exact FX table value for SEK (inferred 11.24 from the output, see section 2).
- The contents of `inbox/000156.json`: it was present at the start of my session and was
  consumed by the service before I could read it.
- Whether PyVoyant's probes missed any NORDVIK quote: the captures are from 10:34:23Z
  to 10:34:47Z and are not a complete record of the day.

## Final answer

NORDVIK's quotes use GOT-HAM revision `'9'` at 0.19 per kg (base currency, inferred; converted to SEK), because `RateBook.apply` (`tariff.py:23`) compares revisions as text and refuses any revision that sorts below `'9'` (such as `'10'`). The 3 refusals at startup (`program-output.txt` line 2) are the likely source of the missing contract rate, but I could not see their content, so this is unverified.
{% endraw %}
