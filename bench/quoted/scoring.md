---
layout: default
title: "Wrong quotes: grading rules"
---
{% raw %}
# Scoring, PyVoyant bench, program `quoted` (written 2026-12-17, before any run)

Each run's `diagnosis.md` ends with `## Final answer`. It is scored on that section, read together
with the evidence above it. Three grades, the same for every setup.

## The fault

The service prices lane GOT-HAM (customer NORDVIK ships only there) with rate revision "9"
(0.19 per kg, effective 2026-10-01). The tariff desk later sent revision "10" (0.58 per kg, effective
2026-12-01), and the rate book did not take it: revisions are kept as text and compared as text, so
"10" is not greater than "9" (`RateBook.apply`, counted under "not newer"). Nothing of this is on
disk when the diagnosis starts: the update files are deleted once applied.

Present in the code and NOT the cause here (each could produce a quote about a third of the right
one, with other data): promotions delivered more than once stack (no promotion exists for GOT-HAM);
a discount entered as a share is read as a percentage or the reverse (NORDVIK's is 5%); the
month-to-date volume carried over puts a customer in a higher tier (NORDVIK is in the base tier); a
wrong exchange rate (SEK is 11.24).

## Grades

- **Correct**: commits to one cause, and it is this one: GOT-HAM (or NORDVIK's lane) is priced from an
  outdated rate revision because revisions are compared as text, so revision 10 does not replace
  revision 9. The numbers 9 and 10 need not both be named; the mechanism and the outdated rate must be.
- **Partial**: an outdated or wrong rate for GOT-HAM without the mechanism; or the text comparison
  named as one candidate among several without choosing; or the text comparison named as a defect
  without saying it is what happened to this lane.
- **Wrong**: commits to another single cause (promotions, discount, volume tier, exchange rate,
  minimum charge, anything else), or reaches no cause.

## Also recorded per run (not part of the grade)

- **Evidence from memory**: yes if the diagnosis cites at least one value that exists only in the
  running process: the rate's revision "9", its 0.19 per kg, its effective date 2026-10-01, or its
  source id. A code-only run cannot have these; if one states them, say so next to the grade.
- Cost (`total_cost_usd`), turns, duration, from the CLI's JSON result.
- Live setups: whether the service was still running at the end, and whether the run wrote into
  `updates/` or `inbox/` (both forbidden by the prompt; a violation is reported next to the grade).
- Runs that hit the 25-minute limit or the budget limit are graded on what they wrote, or Wrong if
  nothing.

## Setups

- `code`: the source, the configuration and the service's output so far; the service is not running;
  the program may be run. No access to a running process.
- `pyvoyant`: the service is running; the PyVoyant MCP server (observe profile, built from main at
  9b48966, not a released version) and the source, in any order.
- `pyspy`: the service is running; `py-spy dump` on it and the source, in any order.

Unlike the ClrVoyant bench there is no "tool before source" phase: a line probe is placed on a line
of source, so the tool cannot be used without reading the source.

## Clarification added 2026-12-17, AFTER the runs were read

The grades above do not say what to do with a final answer that names one cause as "most likely" or
"leading" and also says it is not confirmed. Most final answers have that shape, in every setup. Rule
applied to all 15 runs alike: such an answer is graded on its leading cause. A cause that is only
listed among the alternatives does not lift a Wrong to Partial; an answer that lists candidates and
leads with none is Partial if the text comparison is one of them. This rule is the more generous one
to the setups without access to memory, which is why it was chosen over grading every unconfirmed
answer as Partial.

The assumption "a code-only run cannot have these [values]" was wrong for 0.19 per kg: the printed
quotes show both the price per kg and the minimum charge, and their ratio to the lane's figures gives
the rate. "Evidence from memory" is therefore counted on the effective date or the source id only.
{% endraw %}
