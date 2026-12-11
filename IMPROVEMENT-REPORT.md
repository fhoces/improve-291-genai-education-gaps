# Improvement report: Does Generative AI Narrow Education-Based Productivity Gaps?

| | |
|---|---|
| Study | Does Generative AI Narrow Education-Based Productivity Gaps? Evidence from a Randomized Experiment |
| Authors | Guillermo Cruces, Diego Fernández Meijide, Sebastian Galiani, Ramiro H. Gálvez and María Lombardi |
| Version used | NBER Working Paper 34851 |
| Census score before | 3 of 7: method described in detail, no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the authors' data; mark "our code" |
| Date | 11 December 2026 |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 5.31 dollars at list prices (search, plan, code and checks) |

## 1. Summary
The experiment in Argentina gave some participants generative AI for writing tasks. Its main output (Table 1, column 1)
is that AI narrows the gap between more and less educated participants by 0.408 standard deviations: the gap falls from
0.548 among controls to 0.139 among the treated. The authors published the prompts and rubrics, not the responses or the
analysis code. This repository adds Python code for the chain from the grading outputs to Table 1. The study moves from
3 to 4 of 7: code now exists, though it cannot run without the data.

## 2. What the authors published
The prompts and grading rubrics. See `original/README.md`.

## 3. What was improved
Scripts for the sample rules of Table B.1, the scores (the rubric totals, the writing rule, the average of ten gradings,
the overall score and its standardization on the low-education control group) and equation (1) with the nine rows of
Table 1 for all six outcomes. An optional script writes the grading requests in the authors' prompt format.

## 4. How it was checked
The code's point values match all six of the authors' rubrics. A test on made-up files passed all 53 checks, each exact
(counts fixed by construction, identities, independent loops, a hand-computed robust variance), so a correct program
cannot fail it by chance; four deliberate errors put into the code each made it fail. The census project ran the test
again from a separate copy, with the same result. No number from the made-up files is kept. If the data were shared,
the match rule would be -0.408 within 4 percent, and the printed counts of Table B.1 and the four cells (276, 244, 336,
318) would test the sample rules.

## 5. What it does not do
It does not reproduce Table 1: the responses and grading outputs are private.

## 6. Choices the paper does not state
All 19 in `improved/out/choices.tsv`, each with a switch. The main ones: each grading is totalled before the ten are
averaged; the writing rule counts characters on the response as submitted; robust errors are HC1; the standardizing
deviation uses n - 1; the follow-up open item is scaled to 0 to 1 before its weight.

## 7. How to get the data
The data are the authors'; see the README for the public rubrics.

## 8. How to run it
See the README and `improved/README.md`.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts. `improved/out/`: the choices, checks and
targets. `improved/test/`: the test on made-up files.
