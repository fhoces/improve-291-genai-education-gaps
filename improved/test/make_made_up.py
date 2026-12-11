"""Write tiny made-up input files for an execution test of the row 291 code.

Every file starts with the line "MADE UP, FOR EXECUTION ONLY". The values are drawn at
random with a fixed seed; they carry no information about the experiment. Each row of
participants.csv also gets, in a separate file (expected_drop.csv), the rule at which it
must leave the sample, assigned by construction, so the test can count drops without
using the code under test.

Usage: python3 make_made_up.py OUTDIR
"""
import csv
import json
import os
import random
import sys

MARKER = "MADE UP, FOR EXECUTION ONLY"
FIELDS = ["participant_id", "panel", "panelist_id", "ip", "entry_time", "device", "consented",
          "demographics_done", "age", "finished", "submit_time", "education", "treatment",
          "task_version", "flag_copied", "flag_unintelligible", "response_text", "fup_open_text",
          "duration_min", "fup_mc1_correct", "fup_mc2_correct"]
LOW = ["hs_complete", "post_lt_half"]
HIGH = ["post_ge_half", "post_complete", "graduate"]


def text_of_length(n, rng):
    words = "el informe muestra que la sede norte vende menos los viernes porque".split()
    s = ""
    while len(s) < n:
        s += rng.choice(words) + " "
    return s[:n]


def main(outdir):
    rng = random.Random(20261211)
    os.makedirs(outdir, exist_ok=True)
    rows, expect = [], []
    k = [0]

    def add(drop, **over):
        k[0] += 1
        i = k[0]
        cell = over.pop("cell", (i % 2, (i // 2) % 2))   # (high, treat)
        r = {"participant_id": f"P{i:04d}", "panel": rng.choice(["A", "B", "C"]), "panelist_id": f"N{i:05d}",
             "ip": f"10.0.{i // 250}.{i % 250}", "entry_time": f"2025-10-{1 + i % 20:02d} 09:{i % 60:02d}:00",
             "device": "pc", "consented": 1, "demographics_done": 1, "age": rng.randint(25, 45), "finished": 1,
             "submit_time": f"2025-10-{1 + i % 20:02d} 10:{i % 60:02d}:00",
             "education": rng.choice(HIGH if cell[0] else LOW), "treatment": cell[1],
             "task_version": rng.choice(["lunch", "rest", "sales"]), "flag_copied": 0, "flag_unintelligible": 0,
             "response_text": text_of_length(rng.randint(250, 900), rng), "fup_open_text": text_of_length(80, rng),
             "duration_min": round(rng.uniform(3, 35), 2), "fup_mc1_correct": rng.randint(0, 1),
             "fup_mc2_correct": rng.randint(0, 1)}
        r.update(over)
        rows.append(r)
        expect.append({"participant_id": r["participant_id"], "drop": drop})
        return r

    base = [add("keep") for _ in range(160)]
    # Rule 1: a later entry from an IP address already seen.
    for b in base[:3]:
        add("first entry per IP address", ip=b["ip"], entry_time="2025-10-28 09:00:00")
    # Rule 2: the same panelist of the same company, another IP, later.
    for b in base[3:5]:
        add("first entry per panelist", panel=b["panel"], panelist_id=b["panelist_id"], entry_time="2025-10-28 10:00:00")
    for _ in range(4):
        add("entered using a computer", device="mobile")
    for _ in range(2):
        add("consented", consented=0)
    for _ in range(3):
        add("completed demographic questions", demographics_done=0)
    for _ in range(5):
        add("finished the experiment", finished=0)
    add("excluding copied responses", flag_copied=1)
    # Outage window edges, Buenos Aires time (UTC-3). Two treated, one control inside.
    add("excluding submissions in the assistant outage", submit_time="2025-10-24 12:32:52", cell=(0, 1))
    add("excluding submissions in the assistant outage", submit_time="2025-10-27 12:23:26", cell=(1, 1))
    add("excluding submissions in the assistant outage", submit_time="2025-10-24T15:40:00+00:00", cell=(0, 0))
    add("keep", submit_time="2025-10-24 12:32:51")
    add("keep", submit_time="2025-10-27 12:23:27")
    add("keep", submit_time="2025-10-24T15:30:00+00:00")
    for _ in range(2):
        add("excluding unintelligible submissions", flag_unintelligible=1)
    # Writing-rule cases (kept participants, see gradings below).
    add("keep", response_text=text_of_length(199, rng))    # W199: content 0 in every grading
    add("keep", response_text=text_of_length(200, rng))    # W200: content 0 in every grading
    add("keep", response_text=text_of_length(199, rng))    # W199C: content above 0
    add("keep", response_text=text_of_length(150, rng))    # MIX: content 0 in half the gradings

    special = {rows[-4]["participant_id"]: "W199", rows[-3]["participant_id"]: "W200",
               rows[-2]["participant_id"]: "W199C", rows[-1]["participant_id"]: "MIX"}
    rng.shuffle(rows)   # file order must not matter, entry times decide "first"

    with open(os.path.join(outdir, "participants.csv"), "w", newline="", encoding="utf-8") as f:
        f.write(MARKER + "\n")
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(outdir, "expected_drop.csv"), "w", newline="", encoding="utf-8") as f:
        f.write(MARKER + "\n")
        w = csv.DictWriter(f, fieldnames=["participant_id", "drop"])
        w.writeheader()
        w.writerows(expect)
    with open(os.path.join(outdir, "special.json"), "w", encoding="utf-8") as f:
        f.write(MARKER + "\n")
        json.dump(special, f)

    def sc(lo, hi):
        return {"score": rng.randint(lo, hi), "exp": "made up"}

    def grading(kind):
        zero_content = kind in ("W199", "W200", "ZERO")
        diag = {q: ({"score": 0, "exp": "made up"} if zero_content else sc(0, 2)) for q in ("A1", "A2", "A3")}
        acts = []
        for _ in range(rng.randint(0, 3)):
            acts.append({"accion": "made up", "B1": {"score": 0, "exp": ""} if zero_content else sc(0, 1),
                         "B2": sc(0, 2), "B3": sc(0, 1)})
        if kind in ("W199C", "POS"):
            diag["A1"] = {"score": 2, "exp": "made up"}
        writing = {"OyG": sc(1, 2), "CyL": sc(1, 3), "Org": sc(1, 4), "Reg": sc(0, 1)}   # never all zero
        return {"diagnostic": diag, "writing": writing, "not_serious": 0, "evaluacion_acciones": acts}

    with open(os.path.join(outdir, "gradings_task.jsonl"), "w", encoding="utf-8") as ft, \
            open(os.path.join(outdir, "gradings_followup.jsonl"), "w", encoding="utf-8") as ff:
        ft.write(MARKER + "\n")
        ff.write(MARKER + "\n")
        for r in rows:   # gradings for every entry, also the dropped ones: the code must ignore those
            kind = special.get(r["participant_id"], "BASE")
            for it in range(1, 11):
                g = kind
                if kind == "MIX":
                    g = "ZERO" if it <= 5 else "POS"
                ft.write(json.dumps({"participant_id": r["participant_id"], "iteration": it,
                                     "output": grading(g)}) + "\n")
                ff.write(json.dumps({"participant_id": r["participant_id"], "iteration": it,
                                     "output": {"follow_up": {"score": rng.randint(0, 2), "exp": "made up"}}}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
