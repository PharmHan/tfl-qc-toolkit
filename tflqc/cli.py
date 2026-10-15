"""Command line: python -m tflqc.cli LISTING TABLE --by COL [COL ...] --output-name NAME --out QC.xlsx"""
import argparse
from .recompute import read_any
from .compare import compare_table
from .report import write_findings


def main(argv=None):
    p = argparse.ArgumentParser(description="Independent QC of a descriptive TFL table.")
    p.add_argument("listing"); p.add_argument("table")
    p.add_argument("--by", nargs="+", required=True)
    p.add_argument("--value-col", default="AVAL")
    p.add_argument("--output-name", default="Table")
    p.add_argument("--out", default="qc_findings.xlsx")
    a = p.parse_args(argv)
    cmp_, findings = compare_table(read_any(a.listing), read_any(a.table), a.by, a.output_name, a.value_col)
    write_findings(findings, a.out, scope=f"{a.output_name} vs {a.listing}",
                   not_checked="Figures, footnotes, titles and programming code.", comparison=cmp_)
    print(f"{len(findings)} findings -> {a.out}")


if __name__ == "__main__":
    main()
