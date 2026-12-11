# Improvement of "Does Generative AI Narrow Education-Based Productivity Gaps?" (Cruces, Fernández Meijide, Galiani, Gálvez and Lombardi)

NBER Working Paper 34851.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It was carried out on 11 December 2026. It holds code and no data.

## What is original and what is improved

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published the experiment's prompts and rubrics, and no data or analysis code | (their repository is linked, not copied) |
| `improved/` | Python code for the chain from the grading model's outputs to Table 1 (sample rules, the task and follow-up scores, the standardized outcomes, the regression of equation 1 with robust errors); a test on made-up files; the list of choices | the census project |

## How to get the data

The responses and grading outputs are the authors' and are not public. The rubric check (`code/04_check_rubrics.py`)
reads the authors' public rubrics: clone `github.com/ramirogalvez/ai-skill-gap-experiment-data` at commit c144fe6 into
`improved/inputs/repo/` (hashes in `improved/inputs/SOURCES.tsv`).

## Running

Python 3 with numpy and pandas. From `improved/`: `python3 test/run_tests.py` runs the test on made-up files, which are
made and deleted inside the test. The census project ran the test again from a separate copy: 53 of 53 checks passed.
