---
layout: default
title: "Haiku 5.5, source and output only, run 3: diagnosis"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about one third of contract

Status: **the cause is not confirmed.** The output and the code narrow it to four NORDVIK-only inputs. The files that would tell them apart were deleted when the service read them, so they cannot be seen from this folder.

## What the output shows (verified by reading `program-output.txt` and by arithmetic on its lines)

1. **NORDVIK is the only customer on its lane and currency.** All 19 NORDVIK quotes are lane GOT-HAM and currency SEK. No other customer's line uses GOT-HAM or SEK (`grep` on `program-output.txt`: 19 SEK lines, all NORDVIK; the only GOT-HAM customer is NORDVIK).
2. **The price is a straight line in weight, with one constant slope.** Q-000019 (1200 kg, 2,434.58 SEK) and Q-000099 (2380 kg, 4,828.59 SEK) give 2.02882 SEK/kg. Q-000063 (240 kg, 486.92), Q-000007 (1400 kg, 2,840.35) and Q-000109 (1100 kg, 2,231.70) fit the same line to the cent. So one list rate, one set of multipliers, and no change during the run (11:41:11 to 11:41:42).
3. **The minimum charge applies below about 237 kg.** Q-000079 (220 kg) and Q-000081 (140 kg) are both 480.51 SEK. Q-000063 (240 kg) is 486.92, just above the floor. The minimum is applied before promotions, discounts and FX (`quoting.py:128`), so the floor shows the same multiplier as the per-kg price.
4. **Volume tier is not the cause.** NORDVIK's 19 quotes total 25,180 kg. The silver tier starts at 250,000 kg (`config/settings.json:5`), so NORDVIK is on the base tier with discount 0 (`settings.json:4`).

## Code path (verified by reading)

- `quoted/quoting.py:127-136`: list freight = rate × weight, floored at the minimum charge; each active promotion on the lane multiplies it (`:129-131`); net = freight × (1 − agreement discount − tier discount) (`:134`); amount = net × FX rate for the customer's currency, quantized to cents (`:135-136`).
- `config/customers.json:18`: `"NORDVIK": "SEK"`. Other customers' currency comes from the same table, and FJORDLINE (DKK) is reported as correct.
- Promotions carry no customer (`quoted/promotions.py:17`, `model.py:19-24`). A factor on GOT-HAM would hit every customer on that lane, which means only NORDVIK here.

## The four candidates that fit "only NORDVIK, about one third"

1. **Agreement discount read as a share.** `quoted/agreements.py:131-133`: a value of 1 or less is taken as a share, a value above 1 as a percentage. A small percentage entered below 1 (for example 0.67 meaning 0.67%) becomes 67%, which leaves about 33% of the price. This is the only candidate where the code itself is ambiguous. The stored value is not visible.
2. **SEK exchange rate too low.** `quoted/fx.py:106-113` stores the value as given; `quoting.py:136` multiplies by it. A SEK-per-EUR value about a third of the correct one gives this result. The stored value is not visible.
3. **GOT-HAM lane rate or promotion.** Two code points could produce a stale or wrong GOT-HAM rate: `quoted/tariff.py:78` compares revisions as strings (`feeds.py:88` does not convert them), so for example "R10" <= "R9" is true; and `tariff.py` never reads `Rate.effective` (`model.py:15`). The tariff log reports "3 not newer" (`program-output.txt:2`), which could be duplicates (the intended case) or the string-comparison bug. A GOT-HAM promotion with a factor near 0.33 would give the same result. Neither the rate nor the promotion list is visible.
4. **Agreement or FX overwritten by a stale file.** `feeds.py:71` processes files in name order, and `agreements.put` and `fx.put` overwrite without any revision check (`agreements.py:130-133`, `fx.py:106-107`). If an older file sorts after a newer one, the older value wins. File names are not visible.

## What I could not see

- **The `updates/` files.** `feeds.py:76` deletes each file once it is read. The NORDVIK agreement value, the SEK rate, the GOT-HAM rate and revisions, the promotion list and the file names are all gone from this folder.
- **The NORDVIK contract.** The "about one third" is the customer's claim. I do not have the contract price to compare against.
- **A live reproduction.** I ran `python -m quoted` from `quoted/` for 5 seconds (`timeout 5`). It printed `quoted started` and then waited (exit 124 from timeout). With empty folders it cannot reproduce the book.

## What would settle it

- The `updates/` files as they were delivered, or the tariff desk's copy. This decides between the four candidates.
- The NORDVIK agreement as signed, and the value sales entered. If the file holds a value between 0 and 1 meant as a percentage, candidate 1 is confirmed.
- The SEK rate in the FX file against the rate the sales desk uses. If it is about a third of the correct one, candidate 2 is confirmed.

## Final answer

NORDVIK's quotes are the correct list price multiplied by about one third, and only NORDVIK's inputs can cause that: its SEK rate, its agreement discount, or the GOT-HAM lane rate or promotion. The output cannot separate these because the update files that held them were deleted when read. The leading hypothesis, not confirmed, is the agreement discount entered as a percentage below 1 and read as a share (`quoted/agreements.py:132`).
{% endraw %}
