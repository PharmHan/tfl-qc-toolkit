# tfl-qc-toolkit

Independent (double-programming style) QC of clinical **Tables, Figures and Listings (TFL)**: recompute descriptive statistics from listing data, compare them with the reported table, flag mismatches, and write a reviewer-friendly Excel findings workbook.

> All example data are **simulated**, with a few deliberately injected discrepancies.

## What it does

1. Reads listing data and a reported descriptive table (CSV or XLSX).
2. Recomputes, per group: n, mean, SD, median, min, max, geometric mean and geometric CV% (geometric statistics are not estimable when any value ≤ 0).
3. Compares with tolerance: n must match exactly; other statistics match if equal after rounding to the reported number of decimals, or within 0.1% relative difference.
4. Classifies findings (e.g. count differences, ×10<sup>k</sup> scale errors, geometric statistics shown despite zero values, missing statistics).
5. Writes `qc_findings.xlsx`:
   - **QC Findings**: `No. | Output | Issue | Brief analysis | Recommended fix | Severity`, severity color-coded (High / Medium / Low), frozen header, autofilter, Times New Roman, landscape fit-to-width.
   - **Notes**: scope, summary counts, severity definitions, matching rule, items not checked.
   - **Comparison Detail**: every reported vs. recomputed cell with status.

## Input format

Listing (long): one row per subject/visit with grouping columns and a numeric value column (default `AVAL`).

Reported table (long): grouping columns, `STAT` (one of `n, mean, sd, median, min, max, geomean, geocv`) and `REPORTED`.

## Usage

```bash
pip install -r requirements.txt
python examples/make_example_data.py      # writes examples/listing.csv and reported_table.xlsx
python examples/run_example.py            # writes examples/output/qc_findings.xlsx
# or directly
python -m tflqc.cli examples/listing.csv examples/reported_table.xlsx \
    --by ARM AVISIT --output-name "Table 1" --out qc_findings.xlsx
```

```python
from tflqc import compare_table, write_findings
comparison, findings = compare_table(listing_df, table_df, by=["ARM", "AVISIT"], output_name="Table 1")
write_findings(findings, "qc_findings.xlsx", scope="Table 1 vs listing", not_checked="Figures", comparison=comparison)
```

## Output inventory QC (v0.2)

Use two independently prepared manifests to reconcile the intended and delivered
outputs. This is a **read-only** identity, order and locator check, not a PDF parser
or a completeness claim based only on equal totals. Use exact text keys
`ARM, VOLUME, OUTPUT_ID` (all three required); keep leading zeros and do not
silently normalize IDs. Manifest rows are ordered within each arm and volume.
Optional fields are `TITLE` (text), `PAGE_LABEL` (printed label as text, e.g.
"iv" or "12"), and `PDF_INDEX` (positive one-based PDF-viewer page index).
The two page fields are independently compared; they are not interchangeable.
If a metadata field is provided on either side, an absent/invalid value is
reported as not verified. Neither missing metadata nor duplicate keys is treated
as a match. Duplicate keys on either side must be resolved before pairing.
Relative order is checked among unique outputs present on both sides, so an
omission alone does not create spurious order errors.

```python
import pandas as pd
from tflqc import reconcile_inventory, write_findings

# Fictional example: same output count and same page coverage, wrong output ID.
expected = pd.DataFrame({
    "ARM": ["A", "A"], "VOLUME": ["V1", "V1"],
    "OUTPUT_ID": ["T-01", "T-02"], "PAGE_LABEL": ["iv", "v"],
    "PDF_INDEX": [4, 5],
})
observed = expected.copy()
observed.loc[1, "OUTPUT_ID"] = "T-03"
detail, findings = reconcile_inventory(expected, observed)
write_findings(findings, "inventory_findings.xlsx",
               scope="Fictional manifest comparison",
               not_checked="PDF body, actual page content, links and approval status",
               comparison=detail,
               matching_rule="Exact ARM, VOLUME, OUTPUT_ID; printed label and PDF index compared separately")
```

For CSV input, specify text dtypes for keys/title/printed page labels (for
example, `pd.read_csv(path, dtype={"ARM": str, "VOLUME": str,
"OUTPUT_ID": str, "TITLE": str, "PAGE_LABEL": str})`). Excel numeric cells
with display-only leading zeros must be converted from independently verified
text IDs before comparison. Optional metadata is a locator claim from the
manifest, not proof that a PDF actually contains that output. Confirm page
content, page labels, navigation/bookmarks, completeness and version pairing
against the actual approved sources separately. QC does not edit an output.

## Safe local data handling

Use only the provided fictional examples or your own synthetic fixtures in
commits. Do not commit project originals, participant data, generated clinical
reports or credentials. Keep local inputs/outputs outside the repository;
.gitignore adds common safeguards but does not protect tracked files, and it
is not a privacy guarantee. Inspect every staged diff and file list before
publication. This toolkit is for educational and independent review and is not
validated regulatory software.

## Example result

The simulated table contains five injected errors, all detected: an n off by one, a mean scaled ×100, a wrong maximum, a geometric mean presented although the group includes a zero (BLQ) value, and an SD from stale data.

## Severity definitions

| Severity | Meaning |
|---|---|
| High | Wrong number or conclusion (n, mean, geometric mean); must be corrected |
| Medium | Affects interpretation or consistency; should be corrected |
| Low | Formatting, wording or documentation |

## Tests

```bash
pytest -q
```

## Limitations

Descriptive continuous summaries and manifest reconciliation; categorical n (%) table recomputation, figure content, actual title/footnote content, and programming code are out of scope. Not a validated system.

## License

MIT © 2026 Hanlin Song

