"""Step 2: from the grading model's outputs to the outcomes of Table 1.

Inputs: sample.csv (from 01_sample.py), gradings_task.jsonl and gradings_followup.jsonl.
Each grading line is {"participant_id": ..., "iteration": 1..10, "output": <the JSON the
model returned>}, the output in the contract of the authors' published system prompts
(task_grading_system_prompt.md lines 60 to 82, followup_grading_system_prompt.md lines
34 to 39).

Output: scores.csv, one line per participant: raw outcomes and z-scores standardized on
the low-education control group (paper section 2.3).

Usage: python3 02_scores.py sample.csv gradings_task.jsonl gradings_followup.jsonl OUTDIR
       [--order per_iteration|average_first] [--sd-ddof 1|0] [--iterations 10]
       [--followup-open-scale unit|raw] [--length-field response_text]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (B_MAX, DIAG_ITEMS, DIAG_MAX_EACH, FOLLOWUP_OPEN_MAX,  # noqa: E402
                    WRITING_ITEMS, read_csv, read_jsonl, write_csv)

Z_OUTCOMES = ["overall", "writing", "content", "followup", "followup_open", "followup_mc"]


def _score(block, key, lo, hi):
    v = block[key]["score"]
    if not isinstance(v, (int, np.integer)) or isinstance(v, bool) or v < lo or v > hi:
        raise ValueError(f"score {key}={v!r} outside {lo}..{hi}")
    return int(v)


def solution_score(actions):
    """Rule (A1), paper Appendix D.1.1: 0 if no action addresses the root cause,
    otherwise the best 1 + B2 + B3 among the actions with B1 = 1."""
    best = 0
    for a in actions:
        b1 = _score(a, "B1", 0, B_MAX["B1"])
        b2 = _score(a, "B2", 0, B_MAX["B2"])
        b3 = _score(a, "B3", 0, B_MAX["B3"])
        if b1 == 1:
            best = max(best, 1 + b2 + b3)
    return best


def root_cause(actions):
    """Detected root cause in one grading: some action has B1 = 1."""
    return int(any(_score(a, "B1", 0, B_MAX["B1"]) == 1 for a in actions))


def writing_rule(content, writing, length):
    """Preregistered rule: content 0 and fewer than 200 characters gives writing 0."""
    return 0.0 if (content == 0 and length < 200) else writing


def task_iteration(out):
    diag = sum(_score(out["diagnostic"], k, 0, DIAG_MAX_EACH) for k in DIAG_ITEMS)
    acts = out.get("evaluacion_acciones") or []
    sol = solution_score(acts)
    wri = sum(_score(out["writing"], k, 0, m) for k, m in WRITING_ITEMS.items())
    return {"content": diag + sol, "writing_raw": wri, "root_cause": root_cause(acts)}


def task_scores(sample, gradings, order, n_iter):
    length = sample.set_index("participant_id")["response_text"].fillna("").astype(str).str.len()
    rows = []
    for g in gradings:
        r = task_iteration(g["output"])
        r["participant_id"] = str(g["participant_id"])
        r["iteration"] = int(g["iteration"])
        rows.append(r)
    it = pd.DataFrame(rows)
    it = it[it["participant_id"].isin(length.index)]
    check_iterations(it, length.index, n_iter, "task")
    it["length"] = it["participant_id"].map(length)
    if order == "per_iteration":
        it["writing"] = [writing_rule(c, w, n) for c, w, n in zip(it["content"], it["writing_raw"], it["length"])]
        it["overall"] = 2 / 3 * it["content"] + 1 / 3 * it["writing"]
        out = it.groupby("participant_id")[["overall", "content", "writing", "root_cause"]].mean()
    else:  # average_first: average the totals, then apply the writing rule once
        m = it.groupby("participant_id")[["content", "writing_raw", "root_cause", "length"]].mean()
        m["writing"] = [writing_rule(c, w, n) for c, w, n in zip(m["content"], m["writing_raw"], m["length"])]
        m["overall"] = 2 / 3 * m["content"] + 1 / 3 * m["writing"]
        out = m[["overall", "content", "writing", "root_cause"]]
    return out


def check_iterations(it, ids, n_iter, label):
    c = it.groupby("participant_id")["iteration"].nunique().reindex(ids).fillna(0)
    dup = it.duplicated(["participant_id", "iteration"]).sum()
    if (c != n_iter).any() or dup:
        raise ValueError(f"{label}: {int((c != n_iter).sum())} participants without exactly {n_iter} "
                         f"distinct gradings, {int(dup)} duplicated gradings")


def followup_scores(sample, gradings, n_iter, scale):
    ids = sample["participant_id"]
    rows = [{"participant_id": str(g["participant_id"]), "iteration": int(g["iteration"]),
             "open": _score(g["output"], "follow_up", 0, FOLLOWUP_OPEN_MAX)} for g in gradings]
    it = pd.DataFrame(rows)
    it = it[it["participant_id"].isin(set(ids))]
    check_iterations(it, ids, n_iter, "follow-up")
    open_mean = it.groupby("participant_id")["open"].mean()
    s = sample.set_index("participant_id")
    mc = s[["fup_mc1_correct", "fup_mc2_correct"]].astype(float)
    open_part = open_mean / FOLLOWUP_OPEN_MAX if scale == "unit" else open_mean
    out = pd.DataFrame({
        "followup_open": open_mean,
        "followup_mc": mc.mean(axis=1),
    })
    out["followup"] = 0.5 * open_part.reindex(out.index) + 0.25 * mc["fup_mc1_correct"] + 0.25 * mc["fup_mc2_correct"]
    return out


def standardize(df, cols, ddof):
    ref = df[(df["high_education"] == 0) & (df["treatment"] == 0)]
    for c in cols:
        mu, sd = ref[c].mean(), ref[c].std(ddof=ddof)
        df[c + "_z"] = (df[c] - mu) / sd
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("gradings_task")
    ap.add_argument("gradings_followup")
    ap.add_argument("outdir")
    ap.add_argument("--order", choices=["per_iteration", "average_first"], default="per_iteration")
    ap.add_argument("--sd-ddof", type=int, choices=[0, 1], default=1)
    ap.add_argument("--iterations", type=int, default=10)
    ap.add_argument("--followup-open-scale", choices=["unit", "raw"], default="unit")
    a = ap.parse_args()
    sample = read_csv(a.sample, dtype={"participant_id": str}, keep_default_na=False, na_values=[""])
    made_up = sample.attrs["made_up"]
    gt, mu1 = read_jsonl(a.gradings_task)
    gf, mu2 = read_jsonl(a.gradings_followup)
    made_up = made_up or mu1 or mu2
    t = task_scores(sample, gt, a.order, a.iterations)
    f = followup_scores(sample, gf, a.iterations, a.followup_open_scale)
    s = sample.set_index("participant_id")
    df = s[["treatment", "high_education", "task_version"]].join(t).join(f)
    df["duration"] = s["duration_min"].astype(float).clip(upper=20)   # top-coded at 20 minutes
    df = standardize(df.reset_index(), Z_OUTCOMES, a.sd_ddof)
    os.makedirs(a.outdir, exist_ok=True)
    write_csv(df, os.path.join(a.outdir, "scores.csv"), made_up)


if __name__ == "__main__":
    main()
