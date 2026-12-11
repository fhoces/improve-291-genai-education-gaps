"""Step 1: the analysis sample (paper Appendix B.2, Table B.1).

Input: participants.csv, one line per entry to the experimental platform (layout in
README.md). Output: sample.csv (the kept participants, with the education group) and
sample_counts.csv (the count left after each rule, in the order of Table B.1).

Usage: python3 01_sample.py participants.csv OUTDIR [--outage-scope all|treated]
       [--eligibility]
"""
import argparse
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import LOCAL_TZ, OUTAGE_END, OUTAGE_START, read_csv, write_csv  # noqa: E402

LOW = {"hs_complete", "post_lt_half"}
HIGH = {"post_ge_half", "post_complete", "graduate"}


def to_local(series):
    """Timestamps to Buenos Aires local time, naive. Strings with an offset are
    converted; strings with none are read as Buenos Aires time already."""
    out = []
    for s in series.astype(str):
        t = pd.Timestamp(s)
        if t.tzinfo is not None:
            t = t.tz_convert(LOCAL_TZ).tz_localize(None)
        out.append(t)
    return pd.Series(out, index=series.index)


def build_sample(df, outage_scope="all", eligibility=False):
    counts = [("entries", len(df))]
    df = df.copy()
    df["entry_local"] = to_local(df["entry_time"])
    df = df.sort_values(["entry_local", "participant_id"], kind="mergesort")

    # Rule 1: first observation per IP address.
    df = df.drop_duplicates("ip", keep="first")
    counts.append(("first entry per IP address", len(df)))
    # Rule 2: first observation per panelist id within a panel company.
    df = df.drop_duplicates(["panel", "panelist_id"], keep="first")
    counts.append(("first entry per panelist", len(df)))
    df = df[df["device"] == "pc"]
    counts.append(("entered using a computer", len(df)))
    df = df[df["consented"] == 1]
    counts.append(("consented", len(df)))
    df = df[df["demographics_done"] == 1]
    counts.append(("completed demographic questions", len(df)))
    if eligibility:
        ok = df["age"].between(25, 45) & df["education"].isin(LOW | HIGH)
        df = df[ok]
        counts.append(("met the demographic criteria (switch)", len(df)))
    df = df[df["finished"] == 1]
    counts.append(("finished the experiment", len(df)))
    df = df[df["flag_copied"] != 1]
    counts.append(("excluding copied responses", len(df)))
    sub = to_local(df["submit_time"])
    in_outage = (sub >= pd.Timestamp(OUTAGE_START)) & (sub <= pd.Timestamp(OUTAGE_END))
    if outage_scope == "treated":
        in_outage &= df["treatment"] == 1
    df = df[~in_outage]
    counts.append(("excluding submissions in the assistant outage", len(df)))
    df = df[df["flag_unintelligible"] != 1]
    counts.append(("excluding unintelligible submissions", len(df)))

    bad = ~df["education"].isin(LOW | HIGH)
    if bad.any():
        raise ValueError(f"{int(bad.sum())} kept participants have an education code outside the two groups")
    df = df.assign(high_education=df["education"].isin(HIGH).astype(int))
    keep = ["participant_id", "treatment", "high_education", "education", "task_version",
            "response_text", "duration_min", "fup_mc1_correct", "fup_mc2_correct"]
    if "fup_open_text" in df.columns:   # needed only by the optional 00_build_requests.py
        keep.append("fup_open_text")
    return df[keep].reset_index(drop=True), pd.DataFrame(counts, columns=["rule", "n_left"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("participants")
    ap.add_argument("outdir")
    ap.add_argument("--outage-scope", choices=["all", "treated"], default="all")
    ap.add_argument("--eligibility", action="store_true")
    a = ap.parse_args()
    df = read_csv(a.participants, dtype={"participant_id": str, "panelist_id": str, "ip": str},
                  keep_default_na=False, na_values=[""])
    made_up = df.attrs["made_up"]
    sample, counts = build_sample(df, a.outage_scope, a.eligibility)
    os.makedirs(a.outdir, exist_ok=True)
    write_csv(sample, os.path.join(a.outdir, "sample.csv"), made_up)
    write_csv(counts, os.path.join(a.outdir, "sample_counts.csv"), made_up)


if __name__ == "__main__":
    main()
