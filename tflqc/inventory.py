"""Read-only reconciliation of expected and observed TFL output manifests."""
from collections import defaultdict
import re

import pandas as pd

from .compare import Finding

KEYS = ("ARM", "VOLUME", "OUTPUT_ID")
META = ("TITLE", "PAGE_LABEL", "PDF_INDEX")
COLUMNS = [*KEYS, "EXPECTED_ROWS", "OBSERVED_ROWS", "EXPECTED_TITLE", "OBSERVED_TITLE",
           "EXPECTED_PAGE_LABEL", "OBSERVED_PAGE_LABEL", "EXPECTED_PDF_INDEX",
           "OBSERVED_PDF_INDEX", "STATUS"]


def _text(value):
    """Keep exact string identity; empty/whitespace-only means unknown."""
    return value if isinstance(value, str) and value.strip() else None


def _index(value):
    """Positive one-based PDF-viewer page index; never a printed page label."""
    if pd.isna(value) or isinstance(value, bool):
        return None
    s = str(value)
    # Accept integer-valued numbers (including spreadsheet float representation).
    if re.fullmatch(r"[0-9]+(?:\.0+)?", s) and int(s.split(".")[0]) > 0:
        return int(s.split(".")[0])
    return None


def reconcile_inventory(expected, observed, *, check_order=True):
    """Compare unique exact (ARM, VOLUME, OUTPUT_ID) keys across manifests.

    Each input is a DataFrame in intended/observed order within arm and volume.
    Optional TITLE and PAGE_LABEL must be strings; PDF_INDEX is a positive,
    one-based viewer index. Page labels and indexes are checked separately.
    No source modification. Ambiguous keys are never paired; unknown values
    are explicitly flagged, not treated as equal. Returns (detail, findings).
    """
    found = []
    detail = []
    maps = []
    orders = []
    for side, df in (("EXPECTED", expected), ("OBSERVED", observed)):
        if not df.columns.is_unique or any(k not in df for k in KEYS):
            raise ValueError(f"{side}: unique required columns {KEYS}")
        index = defaultdict(list)
        order = defaultdict(list)
        for row_num, row in enumerate(df.to_dict("records"), start=1):
            key = tuple(_text(row[k]) for k in KEYS)
            if any(k is None for k in key):
                found.append(Finding(side, f"INVALID KEY at manifest row {row_num}",
                    "Identity requires nonblank exact string keys; numeric or missing keys are ambiguous.",
                    "Check the manifest identity against its source.", "High"))
                detail.append({**dict(zip(KEYS, key)), f"{side}_ROWS": str(row_num),
                               "STATUS": f"INVALID {side} KEY"})
                continue
            index[key].append((row_num, row))
            order[key[:2]].append(key)
        maps.append(index)
        orders.append(order)

    left, right = maps
    unique = {k for k in left.keys() & right.keys()
              if len(left[k]) == len(right[k]) == 1}
    out_of_order = set()
    if check_order:
        for group in orders[0].keys() & orders[1].keys():
            # Exclude unmatched and ambiguous keys; their absence must not
            # shift all following positions and masquerade as reordering.
            a = [k for k in orders[0][group] if k in unique]
            b = [k for k in orders[1][group] if k in unique]
            if a != b:
                out_of_order.update(x for x, y in zip(a, b) if x != y)

    active = [m for m in META if m in expected or m in observed]
    for key in dict.fromkeys([*left, *right]):
        l, r = left.get(key, []), right.get(key, [])
        label = " / ".join(key)
        d = {**dict(zip(KEYS, key)),
             "EXPECTED_ROWS": ", ".join(str(n) for n, _ in l) or None,
             "OBSERVED_ROWS": ", ".join(str(n) for n, _ in r) or None}
        statuses = []
        def flag(status, analysis, fix, severity="High"):
            statuses.append(status)
            found.append(Finding(label, status, analysis, fix, severity))

        if len(l) > 1 or len(r) > 1:
            flag("AMBIGUOUS DUPLICATE KEY", f"Expected rows: {len(l)}; observed rows: {len(r)}.",
                 "Resolve duplicates or define distinct identifiers before pairing.")
        if not l:
            flag("EXTRA OUTPUT", "No expected identity matches.", "Check scope and archive/exclusion rules.")
        if not r:
            flag("MISSING OUTPUT", "No observed identity matches.", "Check the deliverable and intended scope.")
        if key in unique:
            a, b = l[0][1], r[0][1]
            for m in active:
                parse = _index if m == "PDF_INDEX" else _text
                x, y = parse(a.get(m)), parse(b.get(m))
                d[f"EXPECTED_{m}"] = x
                d[f"OBSERVED_{m}"] = y
                if x is None or y is None:
                    flag(f"{m} NOT VERIFIED", "One or both manifest values missing or invalid.",
                         "Recover the exact value from the corresponding source.", "Medium")
                elif x != y:
                    flag(f"{m} MISMATCH", f"Expected {x!r}; observed {y!r}.",
                         "Verify against intended output and original page locator.", "Medium")
            if key in out_of_order:
                flag("ORDER MISMATCH", "Relative position differs among uniquely matched outputs.",
                     "Review intended order within the arm and volume.", "Medium")
        d["STATUS"] = "; ".join(statuses) if statuses else "MATCH"
        detail.append(d)

    return pd.DataFrame(detail, columns=COLUMNS), found

