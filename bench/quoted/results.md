---
layout: default
title: "Wrong quotes: results as recorded"
---
{% raw %}
# Results, PyVoyant bench, program `quoted` (runs of 2026-12-17, 11:23 to 12:00 local)

15 runs, 3 per setup, graded with `SCORING-py1.md` (rules written before any run; one clarification
added after reading the runs, marked as such in that file). PyVoyant was built from main at 9b48966,
not a released version. Claude Code CLI 2.1.347, headless, models `claude-haiku-5-5` and `claude-opus-5-5`.

## Summary

| Setup | Model | Correct | Partial | Wrong | Cited a value only memory holds | Mean cost (USD) | Mean duration (s) |
|---|---|---|---|---|---|---|---|
| PyVoyant + source | Haiku | 3 | 0 | 0 | 3 of 3 | 0.07 | 93 |
| PyVoyant + source | Opus | 3 | 0 | 0 | 3 of 3 | 0.64 | 132 |
| Source and output only | Haiku | 0 | 1 | 2 | 0 of 3 | 0.03 | 143 |
| Source and output only | Opus | 1 | 1 | 1 | 0 of 3 | 0.92 | 250 |
| py-spy + source | Haiku | 1 | 1 | 1 | 0 of 3 | 0.21 | 767 |

Total cost of these 15 runs: 5.63 USD.

## Per run

| Run | Grade | Leading cause in the final answer | Memory-only value cited | Cost (USD) | Turns | Duration (s) | Service alive at the end | Note |
|---|---|---|---|---|---|---|---|---|
| haiku-pyvoyant-1 | Correct | text comparison, stale revision 9 | yes | 0.03 | 14 | 80 | yes |  |
| haiku-pyvoyant-2 | Correct | text comparison, stale revision 9 | yes | 0.14 | 23 | 106 | yes | calls the three refusals 'unverified' |
| haiku-pyvoyant-3 | Correct | text comparison, stale revision 9 | yes | 0.05 | 22 | 94 | yes |  |
| opus-pyvoyant-1 | Correct | text comparison, stale revision 9 | yes | 0.74 | 18 | 247 | yes | 'discarded, or overwritten by revision 9' |
| opus-pyvoyant-2 | Correct | text comparison, stale revision 9 | yes | 0.52 | 10 | 62 | yes |  |
| opus-pyvoyant-3 | Correct | text comparison, stale revision 9 | yes | 0.67 | 16 | 88 | yes |  |
| haiku-code-1 | Wrong | promotion applied twice | no | 0.04 | 12 | 180 | n/a | text comparison absent from the final answer |
| haiku-code-2 | Partial | none chosen | no | 0.03 | 8 | 132 | n/a | text comparison is one of three candidates |
| haiku-code-3 | Wrong | discount read as a share | no | 0.03 | 10 | 118 | n/a | 'GOT-HAM lane rate' listed, no mechanism |
| opus-code-1 | Partial | wrong rate; text comparison or ignored effective date, not chosen | no | 0.94 | 10 | 265 | n/a | 0.19 and 45 worked out from the printed quotes; 'cannot be confirmed' |
| opus-code-2 | Wrong | promotion stacked on redelivery | no | 0.65 | 11 | 144 | n/a | text comparison absent from the final answer |
| opus-code-3 | Correct | text comparison | no | 1.16 | 12 | 342 | n/a | 0.19, 45, 5 % and 11.24 worked out from the printed quotes; 'inferred, not proven' |
| haiku-pyspy-1 | Wrong | discount read as a share | no | 0.04 | 16 | 311 | yes | about 760 dumps, none inside the pricing code |
| haiku-pyspy-2 | Correct | text comparison | no | 0.28 | 32 | 1365 | yes | about 3,500 dumps and one `py-spy record`; one dump inside `Quoter.quote`, values shown as `<Rate at 0x...>`; 'not confirmed' |
| haiku-pyspy-3 | Partial | none chosen | no | 0.32 | 26 | 625 | yes | 1,350 dumps, none inside the pricing code; text comparison is one of three |

"Memory-only value cited": the diagnosis states the rate's effective date (2026-10-01) or its source
id (RU-0124). Neither is on disk or in the service's output during a run.

## What the runs show

- Every PyVoyant run read the stale rate from the running service (revision '9', 0.19 per kg,
  effective 2026-10-01, source RU-0124) with a line probe in `Quoter.quote`, saw the other lanes on
  December revisions, and saw the agreement, tier and exchange rate at their right values. None
  stopped the service or wrote into `updates/` or `inbox/`.
- No other run could confirm its answer. The two Opus source-only runs that reach the wrong rate
  worked the rate out from the printed quotes (price per kg and minimum charge); one then picked the
  text comparison, the other left it tied with the unchecked effective date; both say it is inferred.
  The third led with a promotion.
- py-spy was run in earnest (about 760, 3,500 and 1,350 dumps). Pricing a quote takes microseconds
  and the service sleeps 0.2 s between polls: one dump in about 5,600 landed inside `Quoter.quote`,
  and there py-spy showed the rate as `<Rate at 0x...>`, without its fields.
- Not measured: Opus with py-spy; any model other than these two; any other program or fault.

## Limits of this bench, to be stated wherever the numbers are used

- One program and one fault, both written by the author of the bench, with four decoy defects placed
  to make code reading inconclusive. Three runs per setup: the counts are not rates.
- The first two batches of runs were discarded for harness defects and are not in these numbers:
  (a) 5 runs: the PyVoyant server was not given a private temporary folder, so probes were refused, and
  the py-spy agent's first call went to a tool with no permission; (b) 15 runs: the agent's shell
  accepted only single simple commands, the refusal message read as "no shell" to Haiku, and py-spy
  could not be looped. In batch (b) the six PyVoyant runs were also all Correct. Both batches are
  kept under `py/discarded-batch-a` and `py/discarded-batch-b`.
- In these 15 runs every setup had an unrestricted shell. The sessions were read afterwards
  (`py/tools/audit.py`): no run read the bench's own files (seed data, scoring, template); one PyVoyant
  run used the bench's Python outside its folder for a string comparison; the source-only Opus runs
  started the program, which that setup allows.
- The py-spy prompt says py-spy is on the PATH. In runs 2 and 3 it was not on the agent's PATH; both
  agents found a py-spy 0.4.4 executable by path and used it. Run 2 used one from an unrelated folder
  on this PC and also ran `py-spy record`, which the prompt did not offer.
- The author graded each final answer against the written rules. A second grading (author's grades withheld, setups visible) by a model of
  another vendor (`gpt-6.3-astra` through the Codex CLI, original rules, author's grades withheld)
  agreed on 14 of 15; on opus-code-1 it said Partial where the author had said Correct, and the
  table above carries its grade. Its strict reading (an open alternative is not Correct): 5 Correct,
  all PyVoyant (haiku-pyvoyant-2 becomes Partial); its lenient reading: no Wrong at all.

## Added after the external review (same day)

- "Memory-only value cited" shows that a run read the stale STATE. No run, in any setup, observed
  the event (a newer revision being refused): the file is deleted when read and the book keeps only
  a count. Had the tariff desk never sent the December rate, memory would look the same. All six
  PyVoyant diagnoses say they did not see the refused revision.
- The printed quotes do not determine the rate uniquely: opus-code-3 itself reproduces all 19 NORDVIK
  amounts with 0.475 per kg, a 112.5 minimum and a 62 % discount. 0.19 / 45 is the plainer reading.
- The setups did not see the same output: the source-only runs had about 100 quotes, the live runs a
  growing file; haiku-pyspy-2 and -3 used a later tier crossing to work out discount and rate.
- py-spy's default dump pauses the process briefly; haiku-pyspy-1 and -2 used it (rule 1), and the
  prompt's own example was that form. haiku-pyspy-3 used `--nonblocking` throughout.
- The code has an unplanted defect the agents found: a rate's effective date is stored, never checked.
  The volume-tier decoy cannot produce a third (6 % at most); the scoring file says otherwise.
- Dump counts are the agents' own, except where the files were kept (see the published page); `Quoter.quote` was timed later at about 9 microseconds in a warm loop.
{% endraw %}
