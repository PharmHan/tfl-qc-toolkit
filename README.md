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

Descriptive continuous summaries only; categorical n (%) tables, figures, titles/footnotes and programming code are out of scope. Not a validated system.

## License

MIT © 2026 Hanlin Song
