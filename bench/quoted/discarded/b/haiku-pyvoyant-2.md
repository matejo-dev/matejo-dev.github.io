---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, PyVoyant + source, run 2"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Summary of what was observed

- NORDVIK is the only customer quoted on lane **GOT-HAM**. In the 141 lines of `program-output.txt` I read, and in the later GOT-HAM rows I grepped (lines 382, 395, 396), every GOT-HAM row is NORDVIK.
- Every NORDVIK quote is `0.19 × kg × 0.95 × 11.24` SEK. The 0.19 is the lane rate, the 0.95 is the agreement discount (5%), and 11.24 is the SEK-per-EUR rate.
- The lane rate in force for GOT-HAM is revision `'9'`, effective **2026-10-01**. Every other lane I captured is effective **2026-12-01**.
- `RateBook.apply` compares revision numbers as strings, so a newer GOT-HAM revision such as `'10'` or `'11'` would be discarded as "not newer" while `'9'` is held.

## Evidence

### 1. The service is alive and idle, and the file on disk matches the running code

- `mcp__pyvoyant__attach(14264)` → session `s1`, state `Running`, Python 3.14.11, `capabilities.probes.available = true`.
- `mcp__pyvoyant__get_stacks(locals=true)` → the only thread (`osThreadId 18808`) is idle at `Service.run`, `quoted/quoted/service.py` line 40 (`time.sleep(self.poll_seconds)`).

### 2. The startup book and the first NORDVIK quotes (program-output.txt)

- Line 2: `tariff: 12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies`.
- Line 9 (`Q-000007`, NORDVIK, GOT-HAM, 1400 kg): `2,840.35 SEK`. Check: 1400 × 0.19 = 266.00; × 0.95 = 252.70; × 11.2405 = 2,840.3 SEK. The rate 0.19 and the discount 0.05 both fit.
- Line 81 (`Q-000079`, NORDVIK, GOT-HAM, 220 kg): `480.51 SEK`. 220 × 0.19 = 41.80 is below the 45 EUR minimum, so freight = 45.00; × 0.95 = 42.75; × 11.2405 = 480.5 SEK. So the lane was already priced at 0.19 at startup.

### 3. The live state of GOT-HAM (probes on `quoting.py`, `Quoter.quote`)

- `p1` (line 41, `net = freight * (1 - agreement.discount - tier.discount)`), `seq 15` (`p2`, line 43), request `Q-000227`, NORDVIK, GOT-HAM, 2160 kg, read at 10:05:12Z: `rate = Rate(lane='GOT-HAM', per_kg=0.19, min_charge=45.00, revision='9', effective=2026-10-01, source='RU-0124')`; `agreement = Agreement(customer='NORDVIK', discount=0.05, source='AG-0149')`; `tier = base (0)`; `freight = 410.40`; `net = 389.88`.
- `seq 23` (`p2`), `Q-000231`, NORDVIK, GOT-HAM, 1500 kg: same `rate` and `agreement`; `freight 285.00`; `net 270.75`.
- `p3` (line 45, `return Quote(...)`), `seq 61`, `Q-000380`, NORDVIK, GOT-HAM, 1600 kg, read at 10:05:59Z: `rate` as above, `freight 304.00`, `net 288.80`, `currency 'SEK'`, `amount 3246.11`. The implied FX is 3246.11 / 288.80 = 11.2405, the same as at startup. Program-output line 382 shows the same quote: `11:05:59 Q-000380 NORDVIK GOT-HAM 1600 kg 3,246.11 SEK`.
- Other lanes in the same captures are effective `2026-12-01`: `seq 1` (`p1`), `Q-000220`, CALDERA, MIL-HAM, revision `'4'`, `RU-0113`; `seq 2` (`p1`), `Q-000221`, GARDA, TRN-RTM, revision `'8'`, `RU-0120`; `seq 26` (`p1`), `Q-000233`, FJORDLINE, CPH-RTM, revision `'3'`, `RU-0111`; `seq 28` (`p1`), `Q-000234`, GARDA, TRN-LYS, revision `'5'`, `RU-0119`; `seq 34` (`p1`), `Q-000238`, BRENNER, VRN-HAM, revision `'12'`, `RU-0116`; `seq 65` (`p3`), `Q-000384`, ELBWERK, BLQ-HAM, revision `'15'`, effective `2026-12-01`, `RU-0118`. GOT-HAM is the only lane I saw still on an October revision.

### 4. The mechanism in the code

- `quoted/quoted/tariff.py` line 23: `if current is not None and rate.revision <= current.revision:`. `rate.revision` and `current.revision` are `str`: the `Rate` dataclass declares `revision: str` at `quoted/quoted/model.py` line 14, and `feeds.rate` passes `document["revision"]` unchanged at `quoted/quoted/feeds.py` line 31.
- With string comparison, `'10' <= '9'` is `True`, and so is `'11' <= '9'` (general Python behaviour: `'1' < '9'`, comparison is lexicographic). A December GOT-HAM revision numbered 10 or higher would be counted in `not_newer` (`tariff.py` line 24) and dropped; the book keeps revision `'9'` and its October rate.
- Probe `p4` on `tariff.py` line 24 (`self.not_newer += 1`) was armed from about 10:06 to 10:10Z. It captured **nothing**, and `not_newer` read `3` in every capture from startup to the last one (`seq 61`). No further revisions arrived during the observation window.

### 5. Why it hits only NORDVIK

- GOT-HAM is used by NORDVIK alone in every row I read and every capture. A stale rate on that lane therefore changes NORDVIK's quotes only.

## What I could not see

- **The contract.** The "one third" and the target of about 0.57 EUR/kg (3 × 0.19) come from the customer's report. The contract is not in this folder, so I could not verify the 3× factor.
- **The rejected December revision.** `feeds.handed_over` deletes each update after reading it, and the process keeps no record of rejected documents. I could not see whether a GOT-HAM revision was ever sent, nor its number or rate. The three "not newer" documents from startup were not identified.
- **Whether the tariff desk sent a December GOT-HAM revision.** The evidence fits cause A (sent, then rejected by the string comparison) and also cause B (never sent: a data gap on the tariff desk side, which the code would not flag). The process cannot tell them apart. The only signal would be probe `p4` firing on a future delivery, and it did not.
- **The Python comparison itself.** I wanted to run `'10' <= '9'` to confirm it. Running Python was denied in this session, so the string-comparison behaviour is general Python knowledge, not something I ran.
- **Program-output beyond what I read.** I read the first 141 lines and grepped the GOT-HAM rows near the end. I did not read every later line.

## Other issues noticed (not the cause of NORDVIK)

- `quoted/quoted/agreements.py` line 16: `share = discount / 100 if discount > 1 else discount`. A contract discount written as a share of 1 (1%) becomes 100%, and a percentage of 0.5 becomes 50%. NORDVIK's discount (0.05) is consistent with the code, and I saw no value in the 1–2 range. I flag it as a latent defect only.
- `quoted/quoted/promotions.py`: expired promotions are filtered at read time but never removed, and factors on one lane multiply (two promotions of 0.6 would give 0.36). Not observed in this incident.

## Final answer

The GOT-HAM lane is still priced at its October revision (0.19 EUR/kg, revision `'9'`), while every other lane I captured has its December revision. `RateBook.apply` (`quoted/quoted/tariff.py` line 23) compares revision numbers as strings, so a newer GOT-HAM revision such as `'10'` or higher is dropped as "not newer", and NORDVIK, the only customer on that lane, is quoted at about a third of its contract rate. The 3× figure and the existence of the rejected revision are not verified, because the contract and the rejected update are not visible to me.
{% endraw %}
