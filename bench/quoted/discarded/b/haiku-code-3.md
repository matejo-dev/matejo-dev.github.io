---
layout: default
title: "Discarded second batch (15 runs): Haiku 5.5, source and output only, run 3"
---
{% raw %}
# Diagnosis: NORDVIK quotes about one third of contract

## Status

The cause is **not established**. The evidence in this folder locates the fault to one customer and one lane, and narrows it to three inputs. It does not show which input is wrong, because the feed files that carried those values were deleted when read and the program logs none of them.

## What the output shows

1. **The fault was present from start-up, not introduced during the run.** The only tariff line is at start-up: `program-output.txt:2` "tariff: 12 lanes, 24 revisions applied, 3 not newer; 5 promotions; 9 agreements; 9 volumes; 3 currencies". `service.py:37-38` prints that line only when `take_updates()` takes something, and no later tariff line appears in the output. All quotes come after it (lines 3-120).

2. **NORDVIK's price is a flat rate per kilogram, on one lane, with a minimum charge.**
   - Q-000007, 1400 kg, GOT-HAM, 2,840.35 SEK (`program-output.txt:9`): 2.028821 SEK/kg.
   - Q-000017, 1640 kg, 3,327.26 SEK (line 19): 2.028820 SEK/kg.
   - Q-000033, 2220 kg, 4,503.98 SEK (line 35): 2.028829 SEK/kg.
   - Q-000099, 2380 kg, 4,828.59 SEK (line 101): 2.028823 SEK/kg.
   - Q-000029, 620 kg, 1,257.87 SEK (line 31): 2.028823 SEK/kg.
   - Q-000079 (220 kg, line 81) and Q-000081 (140 kg, line 83) both 480.51 SEK. This is the minimum charge, which is binding below about 237 kg. Q-000063 (240 kg, 486.92 SEK, line 65) is above it and linear.
   - The rate is the same at 11:10:33 and 11:11:00, so nothing changed during the 36-second run.

3. **The fault is confined to NORDVIK.** Every other customer's shipments are linear and consistent per lane. Examples: GARDA VRN-RTM 0.55769-0.55772 EUR/kg (lines 5, 37, 95, 117); GARDA TRN-LYS 0.27986 EUR/kg (line 71); DELTAFRUIT TRN-LYS 0.31133 EUR/kg (line 67). No other customer hits a minimum charge. Only NORDVIK uses GOT-HAM and SEK.

4. **The routing is correct.** `config/customers.json:10` maps NORDVIK to SEK, and NORDVIK's lines show SEK, not the EUR fallback in `quoting.py:42`. No line says "rejected", so GOT-HAM exists in the rate book (`tariff.py:31-34`) and SEK exists in the FX table (`fx.py:17-21`).

## What I ruled out

- **Volume tier** (`volumes.py`, `settings.json:4-6`): the largest tier discount is 0.06, and the tiers start at 250,000 kg. A tier alone cannot cut the price to about one third.
- **Minimum charge** (`quoting.py:35`): it only binds below about 237 kg, but NORDVIK's 1400-2380 kg shipments are off by the same factor.
- **Rounding and formatting** (`quoting.py:43`, `service.py:79-80`): these do not change the magnitude.
- **Currency mapping**: confirmed above.
- **Time-based expiry of a promotion**: the ratio is constant across the run, so nothing expired during it. Expiry before start-up is not excluded.

## Candidates that could produce about one third

The amount is `freight × (1 − agreement − tier) × fx` (`quoting.py:33-45`). For NORDVIK, a factor of about one third has to come from one of these inputs:

1. **GOT-HAM rate** (`tariff.py:16-28`, `quoting.py:34-35`). A stale or mis-ordered revision would give a lower per-kg rate. `tariff.py:23` compares `revision` as strings (`feeds.py:31`), so "10" sorts before "9" and a newer revision can be rejected as "not newer". This is a latent defect, and I cannot tell whether it fired. The "3 not newer" count in line 2 may or may not be this case.
2. **GOT-HAM promotion** (`promotions.py:13-17`, `quoting.py:36-38`). Promotions are keyed by lane only, with no customer scope. Each is applied multiplicatively, and `promotions.add` does not deduplicate by `source`. A factor of about 0.33, or two duplicate deliveries of a factor of about 0.58, would produce this. Redelivery is documented only for rates (`tariff.py:19-21`), not promotions, so duplicates are not ruled out.
3. **SEK exchange rate** (`fx.py:14-15`, `quoting.py:43`). `put` does not validate the value. An SEK-per-EUR rate about three times too small would produce this. Less natural than the other two, but it is SEK-only, which fits the customer-specific pattern.

The agreement discount (`agreements.py:15-16`) would need a share near 0.67, so I rank it low. It is not excluded.

**Inferred, not verified:** if SEK per EUR is about 10-11 (general knowledge, not in this folder), NORDVIK's GOT-HAM rate is about 0.19 EUR/kg before discount. The lowest EUR-lane rate in the output is 0.28 EUR/kg (line 71). Multiplying by three gives about 0.56 EUR/kg, which is within the range of the other lanes. This supports a factor of about three somewhere in the chain, but it does not say which input.

## What I could not see

- The feed files. `updates/` and `inbox/` contain only `.keep`, because `feeds.handed_over` deletes each file after reading it (`feeds.py:19`). The GOT-HAM revision strings, promotion records, NORDVIK's agreement value, and the SEK rate are all unknown.
- The program does not log rate, promotion, agreement, or FX values. `service.py:63-68` prints counts only.
- NORDVIK's contract figures and month-to-date volume. The output cannot show the expected price.
- Whether the program can be run here. Bash was denied, so I did not reproduce the fault. I read the source and the output only.

## What would settle it

1. Restore the consumed feed files from the tariff desk's source, or check the desk's records for GOT-HAM: revision strings and rate values, any promotion on GOT-HAM with its factor and valid-to, and the SEK per-EUR value.
2. Compare the NORDVIK contract discount with the agreement value the feed carried.
3. Add logging of the applied values (revision, promotion source and factor, FX rate) at start-up, so the next run shows which one is wrong. This would be a change to the program and is outside this task.

## Final answer

The cause is not established. NORDVIK's price is a flat 2.02882 SEK/kg on lane GOT-HAM with a 480.51 SEK minimum, about one third of the expected level, and the only inputs that can cut one lane and currency by about a third are the GOT-HAM rate revision, a GOT-HAM promotion (including duplicate deliveries), or the SEK exchange rate. The feed files that would show which one is wrong were deleted on reading and the program logs none of those values, so this evidence cannot choose between them.
{% endraw %}
