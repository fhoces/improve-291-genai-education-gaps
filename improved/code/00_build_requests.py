"""Step 0 (optional): write the grading requests to a file. It makes no network call and
needs no key: sending them to a model is left to whoever holds the data and an account.

Each request pairs the authors' published system prompt with the rubric of the
participant's task version and the participant's response, ten times per response
(paper section 2.3 and Appendix D.1). How the authors put the rubric and the response
into the message, and the model's settings, are not stated: see out/choices.tsv.

Input: sample.csv (from 01_sample.py, it needs response_text, task_version and the
follow-up open answer column fup_open_text) and the folder inputs/repo of the authors'
files. Output: requests_task.jsonl and requests_followup.jsonl.

Usage: python3 00_build_requests.py sample.csv REPO_DIR OUTDIR [--iterations 10]
       [--model gpt-5-mini]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MARKER, read_csv  # noqa: E402

VERSIONS = {"lunch", "rest", "sales"}   # repo README: lunch cafeteria, rest food delivery, sales appliances


def user_message(rubric_text, response):
    return "GRILLA_JSON:\n" + rubric_text + "\n\nRESPUESTA:\n" + response


def build(sample, repo, iterations, model, kind):
    sys_file = {"task": "task_grading_system_prompt.md", "followup": "followup_grading_system_prompt.md"}[kind]
    with open(os.path.join(repo, "system-prompts", sys_file), encoding="utf-8") as f:
        system = f.read()
    rubrics = {}
    for v in VERSIONS:
        name = f"{v}_task_guides.json" if kind == "task" else f"{v}_fup_guides.json"
        with open(os.path.join(repo, "rubrics", kind, name), encoding="utf-8") as f:
            rubrics[v] = f.read()
    col = "response_text" if kind == "task" else "fup_open_text"
    out = []
    for _, r in sample.iterrows():
        if r["task_version"] not in VERSIONS:
            raise ValueError(f"unknown task version {r['task_version']!r}")
        resp = "" if r[col] != r[col] else str(r[col])
        for i in range(1, iterations + 1):
            out.append({"participant_id": r["participant_id"], "iteration": i, "kind": kind,
                        "model": model,
                        "messages": [{"role": "system", "content": system},
                                     {"role": "user", "content": user_message(rubrics[r["task_version"]], resp)}]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("repo")
    ap.add_argument("outdir")
    ap.add_argument("--iterations", type=int, default=10)
    ap.add_argument("--model", default="gpt-5-mini")
    a = ap.parse_args()
    sample = read_csv(a.sample, dtype={"participant_id": str}, keep_default_na=False, na_values=[""])
    os.makedirs(a.outdir, exist_ok=True)
    for kind in ("task", "followup"):
        reqs = build(sample, a.repo, a.iterations, a.model, kind)
        with open(os.path.join(a.outdir, f"requests_{kind}.jsonl"), "w", encoding="utf-8") as f:
            if sample.attrs["made_up"]:
                f.write(MARKER + "\n")
            for q in reqs:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
