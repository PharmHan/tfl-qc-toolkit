"""Simulate a lab-style listing and a 'reported' table with injected discrepancies."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tflqc.recompute import recompute

HERE = Path(__file__).resolve().parent


def build(seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    for arm, shift in [("Placebo", 1.0), ("Low dose", 1.1), ("High dose", 1.3)]:
        for k in range(10):
            subj = f"{arm[:1]}{k + 1:02d}"
            for visit in ["Baseline", "Week 4"]:
                val = round(float(50 * shift * np.exp(rng.normal(0, 0.2))), 1)
                rows.append(dict(SUBJID=subj, ARM=arm, AVISIT=visit, PARAM="Analyte A (U/L)", AVAL=val))
    listing = pd.DataFrame(rows)
    listing.loc[(listing.SUBJID == "H03") & (listing.AVISIT == "Week 4"), "AVAL"] = 0.0  # BLQ set to 0
    rep = recompute(listing, ["ARM", "AVISIT"]).rename(columns={"VALUE": "REPORTED"})
    dec = {"n": 0, "mean": 2, "sd": 3, "median": 2, "min": 1, "max": 1, "geomean": 2, "geocv": 1}
    rep["REPORTED"] = [round(v, dec[s]) if v == v else v for v, s in zip(rep.REPORTED, rep.STAT)]

    def setv(arm, visit, stat, fn):
        i = rep.index[(rep.ARM == arm) & (rep.AVISIT == visit) & (rep.STAT == stat)][0]
        rep.loc[i, "REPORTED"] = fn(rep.loc[i, "REPORTED"])

    setv("Low dose", "Week 4", "n", lambda v: v + 1)            # count error
    setv("Placebo", "Week 4", "mean", lambda v: round(v * 100, 2))  # x100 scale error
    setv("High dose", "Baseline", "max", lambda v: round(v - 7.3, 1))  # wrong max
    setv("High dose", "Week 4", "geomean", lambda v: 61.37)     # geomean shown despite a zero value
    setv("Low dose", "Baseline", "sd", lambda v: round(v * 1.04, 3))  # stale data
    return listing, rep


if __name__ == "__main__":
    lst, rep = build()
    lst.to_csv(HERE / "listing.csv", index=False)
    with pd.ExcelWriter(HERE / "reported_table.xlsx") as w:
        rep.to_excel(w, index=False)
    print("example data written")
