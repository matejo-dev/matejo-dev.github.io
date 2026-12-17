---
layout: default
title: "Discarded second batch (15 runs): Opus 5.5, source and output only, run 2"
---
{% raw %}
# Diagnosis: NORDVIK quotes at about a third of contract

## What could and could not be observed

- **Observed:** all source under `quoted/quoted/`, both config files, and the run's output in `program-output.txt` (118 lines, 11:07:21–11:07:57). `result.json` and `stderr.txt` are empty (0 bytes), so the run raised no errors.
- **Not observed: the input data.** `feeds.handed_over` deletes each file once it has read it (`quoted/quoted/feeds.py:19`), and `quoted/updates/` and `quoted/inbox/` now hold only `.keep`. The rate, promotion, agreement, volume and FX documents the service loaded no longer exist. The service also never logs per-update content: the only trace is the summary count at `program-output.txt:2` (`service.py:62-68`). So the NORDVIK agreement value, the GOT-HAM rate and promotions, and the SEK exchange rate cannot be seen.
- **Not run:** both the program (`timeout 30 python -m quoted`) and a small probe script that calls the modules directly were blocked by the tool permissions in this session. Every statement about code behaviour below comes from reading the code. None of it was confirmed by execution.

## What the output establishes

1. **All state was loaded once, before the first quote.** There is a single update report at 11:07:22 (`program-output.txt:2`: 12 lanes, 24 revisions applied, 3 not newer, 5 promotions, 9 agreements, 9 volumes, 3 currencies). No later report line exists, and `service.py:37-38` prints one after every pass that applies an update. So nothing changed mid-run, and the wrong price was in the loaded state from NORDVIK's first quote (Q-000007, line 9).
2. **NORDVIK's price is a constant multiple of the lane rate throughout the run.** Every NORDVIK quote is on GOT-HAM and works out to 2.02882 SEK/kg. For example: Q-000007 2,840.35 / 1400 kg (line 9), Q-000099 4,828.59 / 2380 kg (line 101), Q-000063 486.92 / 240 kg (line 65). Below about 237 kg the minimum charge of 480.51 SEK applies: Q-000079 220 kg and Q-000081 140 kg both quote 480.51 (lines 81, 83), and 220 × 2.02882 = 446.34 < 480.51. So the error is one multiplicative factor that applies equally to `per_kg` and `min_charge`. It is not a weight-dependent or intermittent effect.
3. **NORDVIK is the only customer on GOT-HAM.** No other customer quotes that lane in the output. So a lane-level fault on GOT-HAM would also show up as "only NORDVIK is wrong".
4. **The other foreign-currency path works.** FJORDLINE (DKK, `config/customers.json`) quotes look consistent. That rules out a generic defect in the FX conversion code, though not a wrong SEK value.

## Where a ×⅓ factor can enter

The price is `max(per_kg × kg, min_charge) × Π promotion.factor × (1 − agreement − tier) × fx` (`quoting.py:34-43`). Each factor in turn:

| Factor | Can it reach ≈ ⅓? | Verdict |
|---|---|---|
| Volume tier (`volumes.py:24-29`, `settings.json`) | No. The largest discount is gold, 6 %. NORDVIK's per-kg price is also constant across the run, so it never crossed a tier. | Excluded |
| Currency mapping (`customers.json`: NORDVIK → SEK) | Mapping is correct | Excluded |
| **Agreement** (`agreements.py:14-17`) | Yes, from a correct contract value (see below) | **Most likely cause** |
| Promotions (`promotions.py:13-14`) | Yes, if a promotion document was delivered more than once | Possible |
| Rate revision (`tariff.py:23`) | Yes, if GOT-HAM's newest revision was rejected and an older, cheaper rate stayed | Possible |
| SEK rate (`fx.py:14-15`) | Only if the feed sent a wrong number. The code stores whatever it receives. | Possible (data error, not code) |

### Most likely cause: the agreement discount's percentage-or-share guess

`quoted/quoted/agreements.py:15-16`:

```python
# Sales enters a discount as a percentage (12.5) or as a share (0.125).
share = discount / 100 if discount > 1 else discount
```

The code decides the unit from the size of the number. Any contractual discount below 1 % that sales types as a percentage (for example `0.65`, meaning 0.65 %) fails the `> 1` test and is stored as a share of 0.65, which is 65 % off. `quoting.py:41` then charges `1 − 0.65 = 0.35` of the freight instead of `0.9935`, a ratio of 0.352. That is "about a third of the contract", it applies to one customer only, and it scales `per_kg` and `min_charge` alike, matching observations 2 and 3. (The same rule turns a 1 % discount typed as `1` into a 100 % discount and a zero price. That case is not what happened here.) The service parses `document["discount"]` with no unit field (`service.py:51`), so the ambiguity is built into the interface, not a one-off typo.

This is the only candidate that matches every observation **and** the customer's own framing: it compares against its *contract*, which this service represents as the agreement. It also needs no faulty input, only a valid small percentage.

### Alternatives the missing inputs cannot rule out

- **Duplicate promotions stack.** `Promotions.add` appends every document without checking `source` (`promotions.py:13-14`), and `quoting.py:37-38` multiplies all active ones together. The tariff desk is documented to re-send documents it is unsure about (`tariff.py:19-20`), and the run did see 3 re-sent rate revisions (`program-output.txt:2`, "3 not newer"). A GOT-HAM promotion of 0.7 delivered three times gives 0.343. The rate book deduplicates re-sends; the promotion list does not.
- **Revisions compare as strings.** `rate.revision <= current.revision` (`tariff.py:23`) compares `str` values (`model.py:14`), so `"10" <= "9"` is true. If GOT-HAM's revision numbers crossed a digit boundary, the newer rate would be counted as "not newer" and an older rate kept. For that to explain the symptom, the old rate would have to be about a third of the new one, which seems unlikely.
- **Wrong SEK rate from the FX feed.** This would be a data error, and the code would pass it through unchanged.

To tell these apart you would need the NORDVIK agreement document, the GOT-HAM rate and promotion documents, and the SEK FX document. They can be recovered from the systems that produced them, since this service keeps no copy and logs no values. The agreement hypothesis is confirmed if the NORDVIK `discount` field is a number between 0 and 1 and the contract states it as a percentage.

## Final answer

NORDVIK's quotes are wrong by one constant factor of about ⅓, present from the initial data load, and the most likely source is `Agreements.put` (`quoted/quoted/agreements.py:16`). That code guesses whether a discount is a percentage or a share from whether it exceeds 1, so a sub-1 % contractual discount entered as a percentage (e.g. `0.65`) is stored as 65 % off and NORDVIK is charged about 35 % of its contract price. This could not be confirmed, because the service deletes its input files and logs no values: a stacked duplicate GOT-HAM promotion (`promotions.py:14`) or a wrong SEK rate would produce the same output and remain possible until the original NORDVIK agreement document is checked.
{% endraw %}
