# Human evaluation - 10 minutes, please do not skip

**Do this BEFORE you read `results/REPORT.md`.** That report contains the
orchestrator's verdict and the model judges' rankings. Once you have read either
one, your own ranking is anchored to it and stops being independent evidence -
which is the entire reason this exercise exists. Rank first, read second.

You are the control on whether the automated judging means anything. Two model
judges scored these same answers, and they agreed with each other only weakly:
correlation 0.34, and they reversed their preference on 26% of pairs when the two
answers simply swapped position. That is weak enough that the model judges cannot
carry the conclusion on their own. If your ranking disagrees with theirs, the
rubric numbers are weak evidence and the report has to say so.

## What to do

1. Open each `case_*.md` file in this folder. There are 6, 2 per
   difficulty tier.
2. Read the decision case at the top, then the 5 anonymous answers labelled
   A-E.
3. Fill in the ranking block at the bottom of the same file: **1 = best,
   5 = worst**, no ties. One line of reasoning is plenty. Save the file.
4. Aim for about 90 seconds per case. First instinct is fine and is arguably the
   point - you are approximating a busy operator, not a grader.

## The only question

> Handed this answer and nothing else, would a competent operator make a better
> decision than they would have made unaided?

Not which is best written. Not which is most thorough. Not which is longest - the
answers were written under the same word budget, though they did not all comply
with it equally, so length here is not a measure of effort.

## Please do not

- Read `results/REPORT.md`, or any analysis output, before you finish.
- Open `.key.json` before you finish. It maps labels back to systems, and knowing
  which is which is exactly the bias this exercise exists to exclude.
- Go back and revise earlier cases after you notice a pattern across files. The
  label order is reshuffled per case specifically to stop cross-case learning; if
  you calibrate against a pattern you think you have spotted, that protection is
  gone.
- Skip a case because the answers look similar. "These are indistinguishable" is
  a finding, and an important one. Rank them anyway and say so in the notes.

## What happens next

Your ranking is compared against the model judges' pairwise results. Agreement
supports the automated numbers; disagreement is reported as a judge-validity
threat rather than quietly dropped.
