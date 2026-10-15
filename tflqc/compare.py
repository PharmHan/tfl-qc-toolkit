"""Compare reported table values with independently recomputed values."""
from dataclasses import dataclass
import math
import pandas as pd

from .recompute import recompute


@dataclass
class Finding:
    output: str
    issue: str
    analysis: str
    fix: str
    severity: str  # High / Medium / Low


def _decimals(x):
    s = f"{x}"
    return len(s.split(".")[1]) if "." in s else 0


def compare_table(listing, reported, by, output_name, value_col="AVAL", rel_tol=1e-3):
    """Compare a reported table (long format: by-columns, STAT, REPORTED) with recomputation.

    A reported value matches if it equals the recomputed value rounded to the reported
    number of decimals, or lies within rel_tol. Counts (n) must match exactly.
    Returns (comparison DataFrame, list[Finding]).
    """
    rec = recompute(listing, by, value_col)
    m = reported.merge(rec, on=list(by) + ["STAT"], how="outer", indicator=True)
    status, findings = [], []
    for _, r in m.iterrows():
        label = ", ".join(f"{b}={r[b]}" for b in by)
        if r["_merge"] == "left_only":
            status.append("NOT IN LISTING")
            findings.append(Finding(output_name, f"{label}: '{r['STAT']}' reported but group not found in listing.",
                                    "The table row has no source records; possible wrong grouping or filter.",
                                    "Check the population/grouping derivation and regenerate.", "High"))
            continue
        if r["_merge"] == "right_only":
            if pd.isna(r["VALUE"]):
                status.append("NOT REPORTED (NA)"); continue
            status.append("MISSING IN TABLE")
            findings.append(Finding(output_name, f"{label}: '{r['STAT']}' not presented in the table (recomputed {r['VALUE']:.4g}).",
                                    "Statistic required for this group is missing.", "Add the statistic or document why it is omitted.", "Medium"))
            continue
        rep, val = r["REPORTED"], r["VALUE"]
        if pd.isna(rep) and pd.isna(val):
            status.append("MATCH"); continue
        if pd.isna(val) and not pd.isna(rep):
            status.append("MISMATCH")
            findings.append(Finding(output_name, f"{label}: {r['STAT']} reported as {rep} but is not estimable from the listing.",
                                    "Geometric statistics are undefined when any value is 0 or negative (e.g. BLQ set to 0); "
                                    "the table probably dropped those values without a footnote.",
                                    "Present as NE, or exclude non-positive values and state the rule in a footnote.", "Medium"))
            continue
        if pd.isna(rep):
            status.append("MISSING IN TABLE")
            findings.append(Finding(output_name, f"{label}: {r['STAT']} blank in table (recomputed {val:.4g}).",
                                    "Value is estimable but not shown.", "Populate the cell.", "Low"))
            continue
        if r["STAT"] == "n":
            ok = int(rep) == int(val)
        else:
            d = _decimals(rep)
            ok = round(val, d) == round(float(rep), d) or math.isclose(val, float(rep), rel_tol=rel_tol)
        status.append("MATCH" if ok else "MISMATCH")
        if not ok:
            sev = "High" if r["STAT"] in ("n", "mean", "geomean") else "Medium"
            rel = abs(float(rep) - val) / abs(val) * 100 if val else float("inf")
            hint = ("Possible unit/scale error (ratio ~ power of 10)." if val and
                    abs(math.log10(abs(float(rep) / val)) - round(math.log10(abs(float(rep) / val)))) < 0.01
                    and round(math.log10(abs(float(rep) / val))) != 0
                    else "Count differs: check subject inclusion/exclusion." if r["STAT"] == "n"
                    else f"Relative difference {rel:.1f}%; check source data version and derivation.")
            findings.append(Finding(output_name, f"{label}: {r['STAT']} reported {rep}, recomputed {val:.6g}.", hint,
                                    "Correct the derivation and regenerate the table from the final listing data.", sev))
    m["STATUS"] = status
    return m.drop(columns="_merge"), findings
