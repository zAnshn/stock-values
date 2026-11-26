# Stock values instead of estimates

A small-sample study of decision scaffolds for language models, run in August 2026.

**Read the report: [PAPER.md](PAPER.md).**

## What this is

I tested whether an agent that explicitly searches over problem framings makes better decisions than a plain prompt. On 18 business decision cases it did not. Looking for the cause, I rebuilt eight classical decision procedures as executable modules, in which the model extracts and grades and code does the arithmetic.

The findings, in descending order of support:

1. A cheap variance check, run before any quality measurement, catches procedures that produce the same output on every case.
2. On the open-weight models tested, chiefly Llama 3.3 70B, graded judgements collapsed to a stock value. In one procedure, 157 of 180 elicited probabilities were exactly 0.8.
3. The collapse did not replicate on GPT-5, Gemini 3.1 Pro and Fable 5. The general claim from an earlier draft was withdrawn.
4. On one model, a random number worded as "externally computed" lowered decision scores from 0.94 to 0.50 of 2.

## What this is not

- Not peer reviewed.
- Not human-scored. One language model judged every answer. A blinded human ranking of six cases is prepared in `pfc-spike/human_eval/` and has not been done.
- Not large. Eighteen cases carry every quality result, and ten of them have a reference answer that was written together with the case.

Section 8 of the report lists the limitations in full.

## Recompute the numbers

Every number quoted in the report can be recomputed from the result files in this repository. Standard library only, no model calls, no network:

```
python pfc-spike/scripts/verify_paper_numbers.py
```

The script prints each recomputed value next to the value in the report and exits with code 0 if all of them match.

## Layout

| Path | Content |
|---|---|
| `PAPER.md` | the report |
| `pfc-spike/cases/` | 18 decision cases and their reference answers |
| `pfc-spike/cases_ttb/` | 90 generated cases with assigned features |
| `pfc-spike/conditions/` | the five scaffold conditions and their prompts |
| `pfc-spike/procedures/` | the eight decision procedures as executable modules |
| `pfc-spike/judge/` | scoring against the reference answers, and the rubric judges |
| `pfc-spike/harness/` | model client, content-hash cache, cost meter |
| `pfc-spike/results/` | run outputs, scores, gate artefacts and logs |
| `pfc-spike/results/REPORT.md` | the original verdict on the scaffold ablation |
| `pfc-spike/POSTMORTEM.md` | what the machinery got right and wrong |

Full request and response logs (`calls.jsonl`) are not included because of their size. Their accounting is preserved in `pfc-spike/results/cost_summary.json`.

## How it was built

The harness, the procedures and the analysis code were written by AI coding agents under my direction. I set the question, the stop criteria and the acceptance checks, and I am responsible for the claims in the report.

## Licence

Code: MIT, see [LICENSE](LICENSE). Report, cases and result data: CC BY 4.0.

## Contact

Eray Fedai · github.com/zAnshn
