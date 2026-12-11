"""Step 3: equation (1) and the rows of Table 1 (paper section 3.3 and Table 1).

Y = b0 + b1 HighEducation + b2 Treatment + b3 HighEducation x Treatment + u, OLS with
heteroskedasticity-robust standard errors. The nine rows of Table 1 are linear
combinations of the coefficients; their standard errors come from the robust covariance.

Input: scores.csv (from 02_scores.py). Output: table1.csv (long: outcome, row, estimate,
se, p, stars, n) and table1_wide.txt (Table 1 laid out as in the paper).

Usage: python3 03_table1.py scores.csv OUTDIR [--cov HC1|HC0|HC2|HC3]
       [--outcomes overall_z,writing_z,content_z,root_cause,duration,followup_z]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_csv, write_csv, write_text  # noqa: E402

DEFAULT_OUTCOMES = ["overall_z", "writing_z", "content_z", "root_cause", "duration", "followup_z"]

# Coefficient order: const, high, treat, high_x_treat.
ROWS = [
    ("Y_CL", [1, 0, 0, 0]),                  # low education, control mean
    ("Y_TL", [1, 0, 1, 0]),                  # low education, treated mean
    ("Y_TL - Y_CL", [0, 0, 1, 0]),           # effect, low education
    ("Y_CH", [1, 1, 0, 0]),
    ("Y_TH", [1, 1, 1, 1]),
    ("Y_TH - Y_CH", [0, 0, 1, 1]),           # effect, high education
    ("Y_CH - Y_CL", [0, 1, 0, 0]),           # gap among controls
    ("Y_TH - Y_TL", [0, 1, 0, 1]),           # gap among treated
    ("(Y_TH - Y_CH) - (Y_TL - Y_CL)", [0, 0, 0, 1]),   # difference in treatment effects
]


def stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def design(df):
    X = pd.DataFrame({"const": 1.0, "high": df["high_education"].astype(float),
                      "treat": df["treatment"].astype(float)})
    X["high_x_treat"] = X["high"] * X["treat"]
    return X


def estimate(df, outcome, cov):
    d = df[["high_education", "treatment", outcome]].dropna()
    X = design(d)
    fit = sm.OLS(d[outcome].astype(float), X).fit(cov_type=cov)
    b, V = fit.params.values, fit.cov_params().values
    out = []
    for name, L in ROWS:
        L = np.asarray(L, float)
        est = float(L @ b)
        se = float(np.sqrt(L @ V @ L))
        p = float(2 * stats.t.sf(abs(est / se), fit.df_resid)) if se > 0 else float("nan")
        out.append({"outcome": outcome, "row": name, "estimate": est, "se": se, "p": p,
                    "stars": stars(p), "n": int(fit.nobs)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scores")
    ap.add_argument("outdir")
    ap.add_argument("--cov", choices=["HC0", "HC1", "HC2", "HC3"], default="HC1")
    ap.add_argument("--outcomes", default=",".join(DEFAULT_OUTCOMES))
    a = ap.parse_args()
    df = read_csv(a.scores, dtype={"participant_id": str})
    made_up = df.attrs["made_up"]
    rows = []
    for o in a.outcomes.split(","):
        rows += estimate(df, o, a.cov)
    long = pd.DataFrame(rows)
    os.makedirs(a.outdir, exist_ok=True)
    write_csv(long, os.path.join(a.outdir, "table1.csv"), made_up)
    lines = []
    outs = a.outcomes.split(",")
    lines.append("row".ljust(34) + "".join(o.rjust(16) for o in outs))
    for name, _ in ROWS:
        r = long[long["row"] == name].set_index("outcome")
        lines.append(name.ljust(34) + "".join(f"{r.loc[o, 'estimate']:.3f}{r.loc[o, 'stars']}".rjust(16) for o in outs))
        lines.append("".ljust(34) + "".join(f"({r.loc[o, 'se']:.3f})".rjust(16) for o in outs))
    lines.append("Observations".ljust(34) + "".join(str(long[long.outcome == o].n.iloc[0]).rjust(16) for o in outs))
    lines.append(f"Robust standard errors: {a.cov}. Stars: two-sided t test, 10, 5, 1 percent.")
    write_text(os.path.join(a.outdir, "table1_wide.txt"), "\n".join(lines) + "\n", made_up)


if __name__ == "__main__":
    main()
