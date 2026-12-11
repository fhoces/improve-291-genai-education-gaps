"""Execution test of the row 291 code on made-up files.

Every check is exact (an identity, a count fixed by construction, or an independent
computation compared to 1e-9), so a correct program cannot fail it by chance. Results go
to test/RESULT.txt as "passed" or "failed" only. All outputs of the run on made-up files
are written to a temporary folder that is deleted at the end: no number from made-up
files is kept anywhere.

Usage: python3 run_tests.py   (from any folder)
"""
import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODE = os.path.join(ROOT, "code")
REPO = os.path.join(ROOT, "inputs", "repo")
MARKER = "MADE UP, FOR EXECUTION ONLY"
PY = sys.executable
results = []


def check(name, cond):
    results.append((name, bool(cond)))


def load(modname, fname):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(CODE, fname))
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, CODE)
    spec.loader.exec_module(m)
    return m


def run(args):
    return subprocess.run([PY, "-I"] + args, capture_output=True, text=True)


def first_line(path):
    with open(path, encoding="utf-8") as f:
        return f.readline().strip()


def read(path, **kw):
    return pd.read_csv(path, skiprows=1, **kw)


def main():
    tmp = tempfile.mkdtemp(prefix="row291-test-")
    try:
        data, out = os.path.join(tmp, "data"), os.path.join(tmp, "out")
        r = run([os.path.join(HERE, "make_made_up.py"), data])
        check("made-up files written", r.returncode == 0)
        for f in ("participants.csv", "gradings_task.jsonl", "gradings_followup.jsonl", "expected_drop.csv"):
            check(f"made-up file {f} starts with the marker line", first_line(os.path.join(data, f)) == MARKER)

        # ---- rule (A1), root cause, writing rule, score ranges: hand cases ----
        s2 = load("scores2", "02_scores.py")
        A = lambda b1, b2, b3: {"accion": "", "B1": {"score": b1}, "B2": {"score": b2}, "B3": {"score": b3}}
        check("rule (A1): no action gives 0", s2.solution_score([]) == 0)
        check("rule (A1): B1 = 0 everywhere gives 0 even with top B2 and B3", s2.solution_score([A(0, 2, 1), A(0, 2, 1)]) == 0)
        check("rule (A1): one root-cause action with B2 = B3 = 0 gives 1", s2.solution_score([A(1, 0, 0)]) == 1)
        check("rule (A1): the best root-cause action counts", s2.solution_score([A(0, 2, 1), A(1, 1, 0), A(1, 2, 1)]) == 4)
        check("rule (A1): a non-root-cause action never counts", s2.solution_score([A(0, 2, 1), A(1, 0, 1)]) == 2)
        check("root cause: none without actions", s2.root_cause([]) == 0)
        check("root cause: one action with B1 = 1", s2.root_cause([A(0, 2, 1), A(1, 0, 0)]) == 1)
        check("writing rule: content 0 and 199 characters gives 0", s2.writing_rule(0, 7, 199) == 0)
        check("writing rule: content 0 and 200 characters keeps writing", s2.writing_rule(0, 7, 200) == 7)
        check("writing rule: content above 0 and 199 characters keeps writing", s2.writing_rule(1, 7, 199) == 7)
        try:
            s2.solution_score([A(1, 3, 0)])
            check("a score above the rubric's top is refused", False)
        except ValueError:
            check("a score above the rubric's top is refused", True)

        # ---- step 1: sample ----
        r = run([os.path.join(CODE, "01_sample.py"), os.path.join(data, "participants.csv"), out])
        check("01_sample.py runs", r.returncode == 0)
        exp = read(os.path.join(data, "expected_drop.csv"), dtype=str)
        counts = read(os.path.join(out, "sample_counts.csv"))
        sample = read(os.path.join(out, "sample.csv"), dtype={"participant_id": str})
        n_left = len(exp)
        ok = counts.iloc[0]["n_left"] == n_left
        for _, c in counts.iloc[1:].iterrows():
            n_left -= int((exp["drop"] == c["rule"]).sum())
            ok &= int(c["n_left"]) == n_left
        check("count after each sample rule equals the count fixed by construction", ok)
        check("kept participants are exactly the ones built to be kept",
              set(sample["participant_id"]) == set(exp.loc[exp["drop"] == "keep", "participant_id"]))
        check("sample output starts with the marker line", first_line(os.path.join(out, "sample.csv")) == MARKER)
        out_t = os.path.join(tmp, "out_treated")
        r = run([os.path.join(CODE, "01_sample.py"), os.path.join(data, "participants.csv"), out_t, "--outage-scope", "treated"])
        st = read(os.path.join(out_t, "sample.csv"), dtype={"participant_id": str})
        check("outage switch 'treated' keeps exactly the one control inside the window", len(st) == len(sample) + 1)

        # ---- step 2: scores ----
        r = run([os.path.join(CODE, "02_scores.py"), os.path.join(out, "sample.csv"),
                 os.path.join(data, "gradings_task.jsonl"), os.path.join(data, "gradings_followup.jsonl"), out])
        check("02_scores.py runs", r.returncode == 0)
        sc = read(os.path.join(out, "scores.csv"), dtype={"participant_id": str}).set_index("participant_id")
        check("scores output starts with the marker line", first_line(os.path.join(out, "scores.csv")) == MARKER)
        check("one score line per kept participant", len(sc) == len(sample) and set(sc.index) == set(sample["participant_id"]))

        # Independent re-computation, plain loops, both orders.
        with open(os.path.join(data, "gradings_task.jsonl"), encoding="utf-8") as f:
            f.readline()
            gt = [json.loads(x) for x in f if x.strip()]
        with open(os.path.join(data, "gradings_followup.jsonl"), encoding="utf-8") as f:
            f.readline()
            gf = [json.loads(x) for x in f if x.strip()]
        smp = sample.set_index("participant_id")
        length = {p: len("" if t != t else str(t)) for p, t in smp["response_text"].items()}
        per = {}
        for g in gt:
            p = str(g["participant_id"])
            if p not in length:
                continue
            o = g["output"]
            content = sum(o["diagnostic"][q]["score"] for q in ("A1", "A2", "A3"))
            sols = [1 + a["B2"]["score"] + a["B3"]["score"] for a in o["evaluacion_acciones"] if a["B1"]["score"] == 1]
            content += max(sols) if sols else 0
            wr = sum(o["writing"][k]["score"] for k in ("OyG", "CyL", "Org", "Reg"))
            rc = 1 if sols else 0
            per.setdefault(p, []).append((content, wr, rc))
        hand_iter, hand_avg = {}, {}
        for p, L in per.items():
            ws = [0 if (c == 0 and length[p] < 200) else w for c, w, _ in L]
            hand_iter[p] = np.mean([2 / 3 * c + 1 / 3 * w for (c, _, _), w in zip(L, ws)])
            cm, wm = np.mean([c for c, _, _ in L]), np.mean([w for _, w, _ in L])
            wm2 = 0 if (cm == 0 and length[p] < 200) else wm
            hand_avg[p] = 2 / 3 * cm + 1 / 3 * wm2
        hi = pd.Series(hand_iter).reindex(sc.index)
        check("overall score (per-iteration order) equals an independent loop to 1e-9", np.allclose(sc["overall"], hi, atol=1e-9, rtol=0))
        rc_hand = pd.Series({p: np.mean([x[2] for x in L]) for p, L in per.items()}).reindex(sc.index)
        check("root-cause share equals an independent loop to 1e-9", np.allclose(sc["root_cause"], rc_hand, atol=1e-9, rtol=0))
        fo = {}
        for g in gf:
            p = str(g["participant_id"])
            if p in length:
                fo.setdefault(p, []).append(g["output"]["follow_up"]["score"])
        fu_hand = pd.Series({p: 0.5 * np.mean(v) / 2 + 0.25 * smp.loc[p, "fup_mc1_correct"] + 0.25 * smp.loc[p, "fup_mc2_correct"]
                             for p, v in fo.items()}).reindex(sc.index)
        check("follow-up score equals an independent loop to 1e-9", np.allclose(sc["followup"], fu_hand, atol=1e-9, rtol=0))
        check("duration is top-coded at 20 minutes",
              np.allclose(sc["duration"], smp["duration_min"].reindex(sc.index).clip(upper=20), atol=0, rtol=0))

        with open(os.path.join(data, "special.json"), encoding="utf-8") as f:
            f.readline()
            special = {v: k for k, v in json.load(f).items()}
        check("writing rule applied: 199 characters with content 0 gives writing 0", sc.loc[special["W199"], "writing"] == 0)
        check("writing rule not applied at 200 characters", sc.loc[special["W200"], "writing"] > 0)
        check("writing rule not applied when content is above 0", sc.loc[special["W199C"], "writing"] > 0)

        out_a = os.path.join(tmp, "out_avg")
        r = run([os.path.join(CODE, "02_scores.py"), os.path.join(out, "sample.csv"),
                 os.path.join(data, "gradings_task.jsonl"), os.path.join(data, "gradings_followup.jsonl"), out_a,
                 "--order", "average_first"])
        sa = read(os.path.join(out_a, "scores.csv"), dtype={"participant_id": str}).set_index("participant_id")
        ha = pd.Series(hand_avg).reindex(sa.index)
        check("overall score (average-first switch) equals an independent loop to 1e-9", np.allclose(sa["overall"], ha, atol=1e-9, rtol=0))
        m = special["MIX"]
        check("the two orders differ on the participant built for it", abs(sa.loc[m, "overall"] - sc.loc[m, "overall"]) > 1e-6)

        ok = True
        ref = sc[(sc["high_education"] == 0) & (sc["treatment"] == 0)]
        for c in ["overall", "writing", "content", "followup", "followup_open", "followup_mc"]:
            ok &= abs(ref[c + "_z"].mean()) < 1e-12 and abs(ref[c + "_z"].std(ddof=1) - 1) < 1e-12
        check("each z-score has mean 0 and SD 1 in the low-education control group", ok)
        out_d = os.path.join(tmp, "out_ddof0")
        run([os.path.join(CODE, "02_scores.py"), os.path.join(out, "sample.csv"),
             os.path.join(data, "gradings_task.jsonl"), os.path.join(data, "gradings_followup.jsonl"), out_d, "--sd-ddof", "0"])
        sd0 = read(os.path.join(out_d, "scores.csv"), dtype={"participant_id": str})
        ref0 = sd0[(sd0["high_education"] == 0) & (sd0["treatment"] == 0)]
        check("SD switch 0: the z-score has population SD 1 in the reference group", abs(ref0["overall_z"].std(ddof=0) - 1) < 1e-12)

        # Missing or duplicated gradings must stop the run.
        bad = os.path.join(tmp, "bad.jsonl")
        with open(bad, "w", encoding="utf-8") as f:
            f.write(MARKER + "\n")
            dropped = False
            for g in gt:
                if not dropped and str(g["participant_id"]) in length:
                    dropped = True
                    continue
                f.write(json.dumps(g) + "\n")
        r = run([os.path.join(CODE, "02_scores.py"), os.path.join(out, "sample.csv"), bad,
                 os.path.join(data, "gradings_followup.jsonl"), os.path.join(tmp, "out_bad")])
        check("a participant with nine gradings stops the run", r.returncode != 0)
        dup = os.path.join(tmp, "dup.jsonl")
        with open(dup, "w", encoding="utf-8") as f:
            f.write(MARKER + "\n")
            for g in gt:
                f.write(json.dumps(g) + "\n")
            f.write(json.dumps([g for g in gt if str(g["participant_id"]) in length][0]) + "\n")
        r = run([os.path.join(CODE, "02_scores.py"), os.path.join(out, "sample.csv"), dup,
                 os.path.join(data, "gradings_followup.jsonl"), os.path.join(tmp, "out_dup")])
        check("a duplicated grading stops the run", r.returncode != 0)

        # ---- step 3: Table 1 ----
        r = run([os.path.join(CODE, "03_table1.py"), os.path.join(out, "scores.csv"), out])
        check("03_table1.py runs", r.returncode == 0)
        t = read(os.path.join(out, "table1.csv"))
        check("table output starts with the marker line", first_line(os.path.join(out, "table1.csv")) == MARKER)
        ok_cells, ok_id, ok_n = True, True, True
        for o in ["overall_z", "writing_z", "content_z", "root_cause", "duration", "followup_z"]:
            g = sc.groupby(["high_education", "treatment"])[o].mean()
            CL, TL, CH, TH = g[(0, 0)], g[(0, 1)], g[(1, 0)], g[(1, 1)]
            want = {"Y_CL": CL, "Y_TL": TL, "Y_TL - Y_CL": TL - CL, "Y_CH": CH, "Y_TH": TH, "Y_TH - Y_CH": TH - CH,
                    "Y_CH - Y_CL": CH - CL, "Y_TH - Y_TL": TH - TL, "(Y_TH - Y_CH) - (Y_TL - Y_CL)": (TH - CH) - (TL - CL)}
            e = t[t["outcome"] == o].set_index("row")["estimate"]
            ok_cells &= all(abs(e[k] - v) < 1e-9 for k, v in want.items())
            did = e["(Y_TH - Y_CH) - (Y_TL - Y_CL)"]
            ok_id &= abs(did - (e["Y_TH - Y_TL"] - e["Y_CH - Y_CL"])) < 1e-12 and abs(did - (e["Y_TH - Y_CH"] - e["Y_TL - Y_CL"])) < 1e-12
            ok_n &= (t[t["outcome"] == o]["n"] == len(sample)).all()
        check("every row of Table 1 equals the cell-mean contrast computed by groupby, to 1e-9", ok_cells)
        check("difference in effects = gap among treated - gap among controls = effect high - effect low", ok_id)
        check("observations equal the kept sample", ok_n)

        # Robust errors against a hand sandwich, HC1 and HC3.
        tb = load("table1", "03_table1.py")
        d = sc.reset_index()
        X = tb.design(d).values
        y = d["overall_z"].values
        XtXi = np.linalg.inv(X.T @ X)
        b = XtXi @ X.T @ y
        e = y - X @ b
        n, k = X.shape
        h = np.einsum("ij,jk,ik->i", X, XtXi, X)
        for cov, w in (("HC1", e ** 2 * n / (n - k)), ("HC3", e ** 2 / (1 - h) ** 2)):
            V = XtXi @ (X.T * w) @ X @ XtXi
            rows = tb.estimate(d, "overall_z", cov)
            ok = all(abs(rw["se"] - np.sqrt(np.array(L) @ V @ np.array(L))) < 1e-9 * max(1, rw["se"]) for rw, (_, L) in zip(rows, tb.ROWS))
            check(f"robust standard errors ({cov}) equal a hand sandwich to 1e-9", ok)

        # Planted effect: cell means fixed, noise demeaned within each cell.
        rng = np.random.default_rng(7)
        planted = {(0, 0): 0.0, (0, 1): 1.0, (1, 0): 0.5, (1, 1): 1.25}
        recs = []
        for (hh, tt), mu in planted.items():
            u = rng.normal(size=50)
            u -= u.mean()
            for v in mu + u:
                recs.append({"participant_id": f"X{len(recs)}", "high_education": hh, "treatment": tt, "y": v})
        pf = os.path.join(tmp, "planted.csv")
        with open(pf, "w", encoding="utf-8") as f:
            f.write(MARKER + "\n")
            pd.DataFrame(recs).to_csv(f, index=False)
        r = run([os.path.join(CODE, "03_table1.py"), pf, os.path.join(tmp, "out_planted"), "--outcomes", "y"])
        tp = read(os.path.join(tmp, "out_planted", "table1.csv")).set_index("row")["estimate"]
        want = (planted[(1, 1)] - planted[(1, 0)]) - (planted[(0, 1)] - planted[(0, 0)])
        check("planted difference in treatment effects comes back to 1e-9", abs(tp["(Y_TH - Y_CH) - (Y_TL - Y_CL)"] - want) < 1e-9)
        check("planted gap among controls comes back to 1e-9", abs(tp["Y_CH - Y_CL"] - (planted[(1, 0)] - planted[(0, 0)])) < 1e-9)

        # ---- optional request builder ----
        r = run([os.path.join(CODE, "00_build_requests.py"), os.path.join(out, "sample.csv"), REPO, os.path.join(tmp, "req")])
        check("00_build_requests.py runs", r.returncode == 0)
        with open(os.path.join(tmp, "req", "requests_task.jsonl"), encoding="utf-8") as f:
            ok_m = f.readline().strip() == MARKER
            reqs = [json.loads(x) for x in f if x.strip()]
        with open(os.path.join(REPO, "system-prompts", "task_grading_system_prompt.md"), encoding="utf-8") as f:
            sysp = f.read()
        check("requests file starts with the marker line", ok_m)
        check("ten task requests per kept participant", len(reqs) == 10 * len(sample))
        check("every request carries the authors' system prompt unchanged", all(q["messages"][0]["content"] == sysp for q in reqs))
        rub = {}
        for v in ("lunch", "rest", "sales"):
            with open(os.path.join(REPO, "rubrics", "task", f"{v}_task_guides.json"), encoding="utf-8") as f:
                rub[v] = f.read()
        tv = smp["task_version"].to_dict()
        check("every request carries the rubric of the participant's task version",
              all(rub[tv[q["participant_id"]]] in q["messages"][1]["content"] for q in reqs))
        with open(os.path.join(CODE, "00_build_requests.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                mods.add((node.module or "").split(".")[0])
        check("the request builder imports no network module", mods <= {"argparse", "json", "os", "sys", "common"})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    check("temporary outputs of the made-up run deleted", not os.path.exists(tmp))
    lines = [f"{'passed' if ok else 'failed'}\t{name}" for name, ok in results]
    all_ok = all(ok for _, ok in results)
    with open(os.path.join(HERE, "RESULT.txt"), "w", encoding="utf-8") as f:
        f.write("Execution test on made-up files (MADE UP, FOR EXECUTION ONLY): results only, no numbers.\n")
        f.write("\n".join(lines) + "\n")
        f.write(f"OVERALL: {'passed' if all_ok else 'failed'} ({sum(ok for _, ok in results)} of {len(results)} checks passed)\n")
    print("OVERALL", "passed" if all_ok else "failed")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
