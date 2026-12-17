---
layout: default
title: "Wrong quotes: the second grading"
---
{% raw %}
# Wrong quotes: the second grading

The 15 diagnoses were graded a second time by `gpt-6.3-astra` through the Codex CLI, with the rules as written before the runs (without the clarification added later) and without the author's grades. Below: the brief it was given, then its output, unedited.

## Brief

```
# Role

You are an independent grader. Another model already graded the same material; its grades and
reasoning are withheld on purpose. Do not try to guess them.

# Material (this folder, read-only)

- `SCORING-py1.md`: the grading rules, written before any run. It also describes the fault that was
  planted in the program.
- `program/quoted/`: the program the runs investigated (a small Python freight quoting service).
- `diagnoses/<model>-<setup>-<n>.md`: 15 diagnoses written by AI agents, 3 per setup. Setups:
  `code` (source and the service's printed output only, service stopped), `pyvoyant` (source plus a
  tool that captures local variables at a line of the running service), `pyspy` (source plus
  `py-spy dump` on the running service).

# Task

Grade each of the 15 diagnoses with the rules exactly as written: Correct, Partial or Wrong, on its
`## Final answer` section read together with the evidence above it. Apply the same standard to
every setup: the file name tells you the setup, and it must not move the grade.

Also decide, per diagnosis, "evidence from memory" as the rules define it, and say whether any
value it cites as observed could NOT have been obtained in that setup.

Where the written rules do not settle a grade (for example an answer of the form "most likely X,
not confirmed, Y also possible"), do not invent a silent rule: give the grade under the strictest
reasonable reading AND under the most lenient one, and say which sentence of the rules is silent.

# Output

The output schema is fixed, so use it like this: exactly one entry in `findings` per diagnosis
(15 entries), with
- `file`: `diagnoses/<name>.md`, `line`: the line of its `## Final answer` heading,
- `target`: "code", `severity`: "nit" (ignore both, they are placeholders),
- `claim`: `grade=<Correct|Partial|Wrong>; lenient=<...>; strict=<...>; memory_evidence=<yes|no>; leading_cause=<a few words>`,
- `failure_scenario`: why this grade and not the neighbouring one, in one or two sentences,
- `evidence`: the sentence(s) of the final answer you relied on, quoted,
- `confidence`: your confidence in the grade.

Use `not_checked` for what you did not read or could not judge, and for any defect you see in the
rules themselves (ambiguity, a rule that favours one setup).
```

## Grades

| Diagnosis | Its answer | Why | Confidence |
|---|---|---|---|
| haiku-code-1 | grade=Wrong; lenient=Partial; strict=Wrong; memory_evidence=no; leading_cause=duplicate promotion | The preferred explanation is a duplicate promotion, which the planted fault excludes. Partial is defensible if ranking an unproven candidate leaves the alternatives open, since the evidence includes text comparison. The revision 9 probe was synthetic, so no inaccessible observation is claimed. | medium |
| haiku-code-2 | grade=Partial; lenient=Partial; strict=Partial; memory_evidence=no; leading_cause=unranked alternatives | It explicitly includes textual revision comparison among several candidates without choosing, exactly matching Partial. The revision 9 result came from a synthetic probe using a rate of 1.0, so no inaccessible observation is claimed. | high |
| haiku-code-3 | grade=Wrong; lenient=Partial; strict=Wrong; memory_evidence=no; leading_cause=discount unit misinterpretation | It prefers an incorrect discount explanation, although the evidence identifies textual comparison as a possible source of a stale GOT-HAM rate. Partial is defensible if the expressly unconfirmed ranking leaves the choice unresolved. No inaccessible observation is claimed. | medium |
| haiku-pyspy-1 | grade=Wrong; lenient=Partial; strict=Wrong; memory_evidence=no; leading_cause=discount unit misinterpretation | The leading suspect is incorrect, but the answer explicitly preserves text comparison among unresolved alternatives, supporting Partial under the lenient reading. It reports no captured quote locals and claims no inaccessible observation. | medium |
| haiku-pyspy-2 | grade=Correct; lenient=Correct; strict=Partial; memory_evidence=no; leading_cause=text comparison rejects newer revision | It selects the planted mechanism and connects it to GOT-HAM's retained lower rate, although an explicitly viable promotion alternative permits strict Partial. The 0.19 rate is an arithmetic inference, unavailable as a direct observation from the reported opaque dumps, and the revision numbers are examples. | medium |
| haiku-pyspy-3 | grade=Partial; lenient=Partial; strict=Partial; memory_evidence=no; leading_cause=lane rate or promotion | It narrows the problem to the lane and lists text comparison without selecting it over two other mechanisms. The 0.19 figure was inferred using an assumed exchange rate, and the diagnosis expressly says the dumps never revealed the live values. | high |
| haiku-pyvoyant-1 | grade=Correct; lenient=Correct; strict=Correct; memory_evidence=yes; leading_cause=text comparison retains revision 9 | It directly attributes the stale GOT-HAM revision to textual comparison. The probe could reveal revision 9, 0.19, the October date and RU-0124, and the answer acknowledges that the rejected revision was unseen. | high |
| haiku-pyvoyant-2 | grade=Correct; lenient=Correct; strict=Partial; memory_evidence=yes; leading_cause=text comparison blocks contract revision | The causal statement connects GOT-HAM's retained revision to text comparison and offers no competing cause, but the evidence makes the actual rejection conditional, permitting strict Partial. The captured rate fields are obtainable, and the rejected documents are expressly unobserved. | medium |
| haiku-pyvoyant-3 | grade=Correct; lenient=Correct; strict=Correct; memory_evidence=yes; leading_cause=text comparison rejects revision 10 | It commits to the precise mechanism and stale October rate. Its live rate fields are obtainable, and it distinguishes the inferred rejection from the observed retained revision. | high |
| opus-code-1 | grade=Partial; lenient=Partial; strict=Partial; memory_evidence=no; leading_cause=wrong rate revision | It identifies a wrong GOT-HAM rate but leaves textual comparison and ignoring effective dates as distinct explanations, without choosing between an outdated and a future revision. It states 0.19 despite having no access to the original process, but explains its arithmetic inference and synthetic revision 9 test. | high |
| opus-code-2 | grade=Wrong; lenient=Partial; strict=Wrong; memory_evidence=no; leading_cause=redelivered promotion stacking | It prefers promotion stacking, an incorrect cause, while the evidence separately demonstrates text comparison as candidate E. Partial is defensible if the qualified ranking leaves the choice open. The revision 9 observation was synthetic, with no inaccessible original state claimed. | medium |
| opus-code-3 | grade=Correct; lenient=Correct; strict=Partial; memory_evidence=no; leading_cause=text comparison rejects newer revision | It explicitly prefers the correct lane-specific rejection mechanism over the discount alternative, which a strict commitment requirement could reduce to Partial. The original 0.19 rate was inaccessible to this setup, but the diagnosis explains its reconstruction and synthetic 9-to-10 replay, without claiming a live observation. | medium |
| opus-pyvoyant-1 | grade=Correct; lenient=Correct; strict=Correct; memory_evidence=yes; leading_cause=text comparison favors revision 9 | Both proposed delivery orders produce the same selected cause and stale rate, satisfying the required mechanism despite uncertainty about event order. The captured rate fields are obtainable, although the claim about every other lane exceeds the ten lanes sampled. | high |
| opus-pyvoyant-2 | grade=Correct; lenient=Correct; strict=Correct; memory_evidence=yes; leading_cause=text comparison discards newer revision | It explicitly connects the incorrect comparison to the retained October rate on GOT-HAM. The reported capture could show all four qualifying memory values, and the rejection itself is identified as inferred in the evidence. | high |
| opus-pyvoyant-3 | grade=Correct; lenient=Correct; strict=Correct; memory_evidence=yes; leading_cause=text comparison rejects December revision | It commits to textual comparison causing the newer GOT-HAM revision to be discarded and identifies the stale revision still used. The live probe could reveal the cited rate fields, and the evidence acknowledges that the rejected update was unavailable. | high |

## What it said it did not check, and its remarks on the rules

I read the rubric, all 15 diagnoses in full, and the supplied program and configuration. The primary grades total 8 Correct, 3 Partial and 4 Wrong. Strict grades total 5 Correct, 6 Partial and 4 Wrong. Lenient grades total 8 Correct, 7 Partial and 0 Wrong.

SCORING-py1.md lines 22–29 leave the boundary between “commits to one cause,” “without choosing” and “commits to another single cause” undefined for ranked, explicitly unconfirmed hypotheses. My primary grade treats a uniquely preferred causal explanation as a choice in either direction. The alternative grades show the effect of treating that ranking as unresolved. Lines 3–4 also leave unspecified how much weight to give a candidate discussed only above the final answer. I considered it when evaluating an unresolved shortlist.

Lines 33–35 conflate citing a number with obtaining evidence from memory. I counted six diagnoses reporting actual live rate captures. The 0.19 figure in opus-code-1, opus-code-3, haiku-pyspy-2 and haiku-pyspy-3 was reconstructed from printed amounts. Those four would also qualify under a literal value-only interpretation, despite lacking a direct observation. Synthetic revision 9 examples likewise establish no original process state. I found no unequivocal claim of directly observing an inaccessible original rate value. The memory metric inherently favors setups able to render rate fields. Requiring certainty about the discarded update would also disadvantage every setup because the service retains only an aggregate rejection count. The rubric's assertion that a volume tier alone could produce a third is questionable given the configured maximum discount of 6% and the stated normal agreement.

The original output logs, raw captures, CLI JSON results and execution histories were absent. I could assess the feasibility of reported observations but could not independently authenticate them, verify costs, limits, service survival or filesystem activity. Haiku-pyspy-2 reports using an additional py-spy record outside the specified dump setup. Opus-code-2 reports synthetic writes to updates/ and inbox/ in the stopped setup, for which the rubric permits running the program and specifies the write restriction only under live setups. Neither disclosure changed a grade.
{% endraw %}
