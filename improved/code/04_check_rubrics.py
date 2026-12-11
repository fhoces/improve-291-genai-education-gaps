"""Check the code's point constants against the authors' published rubrics.

Reads the six JSON rubrics in inputs/repo/rubrics (authors' repository, commit c144fe6)
and compares the maximum points they state with the constants in common.py. Writes
out/checks.txt. These are the authors' numbers, not made-up ones.

Usage: python3 04_check_rubrics.py REPO_DIR OUT_FILE
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (B_MAX, CONTENT_MAX, DIAG_ITEMS, DIAG_MAX_EACH,  # noqa: E402
                    FOLLOWUP_OPEN_MAX, SOLUTION_MAX, WRITING_ITEMS, WRITING_MAX)

WRITING_ORDER = ["OyG", "CyL", "Org", "Reg"]   # rubric criteria 1 to 4: spelling, clarity, organization, register


def main():
    repo, out_file = sys.argv[1], sys.argv[2]
    lines, ok_all = [], True

    def check(label, rubric_value, code_value):
        nonlocal ok_all
        ok = rubric_value == code_value
        ok_all &= ok
        lines.append(f"{label}\trubric {rubric_value}\tcode {code_value}\t{'match' if ok else 'MISMATCH'}")

    for v in ("lunch", "rest", "sales"):
        with open(os.path.join(repo, "rubrics", "task", f"{v}_task_guides.json"), encoding="utf-8") as f:
            d = json.load(f)
        c, w = d["content"], d["writing"]
        check(f"{v} diagnosis max points", c["diagnosis"]["max_points"], DIAG_MAX_EACH * len(DIAG_ITEMS))
        check(f"{v} diagnosis items", sorted(c["diagnosis"]["questions"]), sorted(DIAG_ITEMS))
        for q, o in c["diagnosis"]["questions"].items():
            check(f"{v} {q} top score", max(int(k) for k in o["scores"]), DIAG_MAX_EACH)
        check(f"{v} solution max points", c["solution"]["max_points"], SOLUTION_MAX)
        for q, o in c["solution"]["criteria"].items():
            check(f"{v} {q} top score", max(int(k) for k in o["scores"]), B_MAX[q])
        crit = c["solution"]["criteria"]
        top = {q: max(int(k) for k in crit[q]["scores"]) for q in ("B2", "B3")}
        check(f"{v} rule (A1) top, 1 + top B2 + top B3 of the rubric, against solution max", 1 + top["B2"] + top["B3"], SOLUTION_MAX)
        check(f"{v} content total", c["total_max_points"], CONTENT_MAX)
        check(f"{v} writing total", w["total_max_points"], WRITING_MAX)
        for i, key in enumerate(WRITING_ORDER, start=1):
            crit = w["criteria"][str(i)]
            check(f"{v} writing {i} ({crit['name']}) top score", max(int(k) for k in crit["scores"]), WRITING_ITEMS[key])
        check(f"{v} writing items sum", sum(WRITING_ITEMS.values()), w["total_max_points"])
        with open(os.path.join(repo, "rubrics", "followup", f"{v}_fup_guides.json"), encoding="utf-8") as f:
            fu = json.load(f)
        check(f"{v} follow-up open top score", max(int(x["score"]) for x in fu["content_rubric"]), FOLLOWUP_OPEN_MAX)
    header = ("Checks of the code's constants against the authors' published rubrics "
              "(github.com/ramirogalvez/ai-skill-gap-experiment-data, commit c144fe6)\n"
              "check\tvalue in the rubric\tvalue in the code\tverdict\n")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + f"\nAll match: {'yes' if ok_all else 'NO'}\n")
    print("all match" if ok_all else "MISMATCH")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
