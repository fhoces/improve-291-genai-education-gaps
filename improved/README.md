# Row 291: code written from the paper

Cruces, Fernandez Meijide, Galiani, Galvez and Lombardi, "Does Generative AI Narrow
Education-Based Productivity Gaps? Evidence from a Randomized Experiment", NBER Working
Paper 34851 (revised October 2026). The authors published their grading prompts and
rubrics (github.com/ramirogalvez/ai-skill-gap-experiment-data, commit c144fe6) and no
data or analysis code. This folder holds code written from the paper that goes from the
grading model's outputs to Table 1. It has not been run on the authors' data, which are
private; it was tested on made-up files only (test/RESULT.txt).

Main output: Table 1, column 1, the difference in treatment effects between high- and
low-education participants on the overall task score, -0.408 SD (s.e. 0.122).

## Scripts (code/)

- `common.py`: constants of the rubrics (points per item), the outage window, and readers
  and writers that keep the "MADE UP, FOR EXECUTION ONLY" label on made-up files.
- `00_build_requests.py` (optional): writes the grading requests (the authors' system
  prompt, the rubric of the task version, the response), ten per response. It makes no
  network call; sending them needs an account with the model's provider.
- `01_sample.py`: the sample rules of Appendix B.2 in the order of Table B.1; writes
  `sample.csv` and `sample_counts.csv` (the count left after each rule).
- `02_scores.py`: rule (A1) for the solution score, content and writing totals, the
  writing-zero rule, the ten-grading average, overall score (2/3 content + 1/3 writing),
  root-cause share, follow-up score, duration top-coded at 20, and z-scores on the
  low-education control group; writes `scores.csv`.
- `03_table1.py`: equation (1) by OLS with robust errors; the nine rows of Table 1 for
  the six outcomes as linear combinations with their standard errors; writes `table1.csv`
  and `table1_wide.txt`.
- `04_check_rubrics.py`: compares the code's point constants with the authors' rubrics;
  writes `out/checks.txt`.

## How to run

    python3 code/01_sample.py DATA/participants.csv RUN
    python3 code/02_scores.py RUN/sample.csv DATA/gradings_task.jsonl DATA/gradings_followup.jsonl RUN
    python3 code/03_table1.py RUN/scores.csv RUN
    python3 code/04_check_rubrics.py inputs/repo out/checks.txt
    python3 test/run_tests.py          # execution test on made-up files

Python 3 with pandas, numpy, statsmodels and scipy.

## Switches (every one recorded in out/choices.tsv)

- `01_sample.py --outage-scope all|treated` (default all): which submissions in the
  assistant outage are dropped. `--eligibility`: also drop entries outside age 25 to 45 or
  outside the two education groups after the demographic questions (off by default).
- `02_scores.py --order per_iteration|average_first` (default per_iteration);
  `--sd-ddof 1|0` (default 1); `--iterations 10`; `--followup-open-scale unit|raw`
  (default unit, the open item divided by its top of 2 before the weight of one half).
- `03_table1.py --cov HC1|HC0|HC2|HC3` (default HC1); `--outcomes` (default the six
  columns of Table 1: overall_z, writing_z, content_z, root_cause, duration, followup_z).

## Input layout (all held by the authors)

`participants.csv`, one line per entry to the experimental platform:

| column | content |
|---|---|
| participant_id | the platform's id |
| panel, panelist_id | panel company and its panelist id |
| ip | IP address of the entry |
| entry_time | time of entry; Buenos Aires time, or ISO 8601 with an offset |
| device | `pc` for a personal computer, anything else otherwise |
| consented, demographics_done, finished | 0/1 |
| age | years (used only with `--eligibility`) |
| submit_time | time of the task submission, as entry_time |
| education | `hs_complete`, `post_lt_half` (low group); `post_ge_half`, `post_complete`, `graduate` (high group) |
| treatment | 1 if assigned to the assistant |
| task_version | `lunch` (cafeteria), `rest` (food delivery), `sales` (appliances), as in the authors' repository |
| flag_copied, flag_unintelligible | 0/1, the authors' judgments (Appendix B.2) |
| response_text | the task email as submitted (its length drives the writing rule) |
| fup_open_text | the follow-up open answer (only for 00_build_requests.py) |
| duration_min | minutes on the task |
| fup_mc1_correct, fup_mc2_correct | 0/1, the two multiple-choice follow-up items |

`gradings_task.jsonl` and `gradings_followup.jsonl`, one line per response and grading:
`{"participant_id": "...", "iteration": 1..10, "output": {...}}`, where `output` is the JSON
the model returned, in the contract of the authors' prompts
(`inputs/repo/system-prompts/task_grading_system_prompt.md` lines 60 to 82:
`diagnostic` A1 to A3, `writing` OyG, CyL, Org, Reg, `not_serious`, `evaluacion_acciones`
with B1 to B3 per action; `followup_grading_system_prompt.md` lines 34 to 39:
`follow_up.score`). Exactly ten gradings per kept participant are required.

## How to get every input

- `inputs/repo/`: the authors' system prompts and rubrics, public, fetched by script from
  GitHub at commit c144fe6 (`inputs/SOURCES.tsv`: address, date, sha256; each file matches
  the copy saved on the project's disk on 18 November 2026). These files are the authors'
  work under GPL-3.0 (`inputs/repo/LICENSE`), copied unchanged.
- Participants, responses and grading outputs: private, held by the authors (contacts in
  the paper's title page). The AEA RCT Registry entry AEARCTR-0016607 says no public data.
  Re-grading the responses would need the responses and paid calls to OpenAI's
  GPT-5-mini, and would not reproduce the scores exactly (Appendix D.2).

## Checks

- `out/checks.txt`: the code's constants against the authors' rubrics (all match),
  written by `04_check_rubrics.py`.
- `out/targets.txt`: the paper's printed counts (Table B.1, Table A.3) and Table 1 values,
  targets for a run on the real data. Match rule for the main output: within 4 percent of
  -0.408, same sign.
- `test/RESULT.txt`: the execution test, results only (passed or failed). Every check
  is exact (counts fixed by construction, identities, independent loops compared to 1e-9,
  a hand sandwich for the robust errors), so a correct program cannot fail by chance.
  `test/make_made_up.py` writes the made-up files inside the test's temporary folder;
  the test deletes that folder, so no made-up file stays in `test/`.
