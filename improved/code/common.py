"""Shared helpers for the row 291 code (Cruces et al., NBER WP 34851).

Every reader accepts an optional first line "MADE UP, FOR EXECUTION ONLY" (the test
files carry it) and every writer repeats it when the input had it, so made-up numbers
are always labelled as such.
"""
import io
import json

MARKER = "MADE UP, FOR EXECUTION ONLY"

# Points of the published rubrics (paper Appendix D.1.1; checked against the
# authors' JSON rubrics by 04_check_rubrics.py).
DIAG_ITEMS = ("A1", "A2", "A3")          # each 0 to 2, six points
DIAG_MAX_EACH = 2
SOLUTION_MAX = 4                         # rule (A1): 1 + B2 + B3, B2 in 0..2, B3 in 0..1
B_MAX = {"B1": 1, "B2": 2, "B3": 1}
WRITING_ITEMS = {"OyG": 2, "CyL": 3, "Org": 4, "Reg": 1}   # spelling, clarity, organization, tone
CONTENT_MAX = 10
WRITING_MAX = 10
FOLLOWUP_OPEN_MAX = 2

# Assistant outage, Buenos Aires time (paper Appendix B.2, footnote 1).
OUTAGE_START = "2025-10-24 12:32:52"
OUTAGE_END = "2025-10-27 12:23:26"
LOCAL_TZ = "America/Argentina/Buenos_Aires"


def _strip_marker(text):
    lines = text.splitlines(keepends=True)
    if lines and lines[0].strip() == MARKER:
        return "".join(lines[1:]), True
    return text, False


def read_csv(path, **kw):
    import pandas as pd
    with open(path, encoding="utf-8") as f:
        text, made_up = _strip_marker(f.read())
    df = pd.read_csv(io.StringIO(text), **kw)
    df.attrs["made_up"] = made_up
    return df


def write_csv(df, path, made_up):
    with open(path, "w", encoding="utf-8", newline="") as f:
        if made_up:
            f.write(MARKER + "\n")
        df.to_csv(f, index=False)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        text, made_up = _strip_marker(f.read())
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return rows, made_up


def write_text(path, text, made_up):
    with open(path, "w", encoding="utf-8") as f:
        if made_up:
            f.write(MARKER + "\n")
        f.write(text)
