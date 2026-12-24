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
    keys = list(by) + ["STAT"]
    if reported.duplicated(keys).any():
        raise ValueError("Reported table contains duplicate group/statistic keys; resolve before comparison.")
    m = reported.merge(rec, on=keys, how="outer", indicator=True, validate="one_to_one")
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
            ok = math.isfinite(float(rep)) and float(rep) == float(val)
        else:
            d = _decimals(rep)
            ok = round(val, d) == round(float(rep), d) or math.isclose(val, float(rep), rel_tol=rel_tol)
        status.append("MATCH" if ok else "MISMATCH")
        if not ok:
            sev = "High" if r["STAT"] in ("n", "mean", "geomean") else "Medium"
            a, b = float(rep), float(val)
            rel = abs(a - b) / abs(b) * 100 if b else float("inf")
            # Subtract logs rather than divide: very large/small finite
            # values can overflow/underflow a ratio before log10 is called.
            ratio_log = (math.log10(abs(a)) - math.log10(abs(b))
                         if a and b and math.isfinite(a) and math.isfinite(b) else None)
            scale = (ratio_log is not None and abs(ratio_log - round(ratio_log)) < 0.01
                     and round(ratio_log) != 0)
            hint = ("Possible unit/scale error (ratio ~ power of 10)." if scale
                    else "Count differs: check subject inclusion/exclusion." if r["STAT"] == "n"
                    else f"Relative difference {rel:.1f}%; check source data version and derivation.")
            findings.append(Finding(output_name, f"{label}: {r['STAT']} reported {rep}, recomputed {val:.6g}.", hint,
                                    "Correct the derivation and regenerate the table from the final listing data.", sev))
    m["STATUS"] = status
    return m.drop(columns="_merge"), findings


