from pathlib import Path
import sys
import openpyxl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tflqc.cli import main

out = HERE / "output" / "qc_findings.xlsx"
out.parent.mkdir(exist_ok=True)
main([str(HERE / "listing.csv"), str(HERE / "reported_table.xlsx"), "--by", "ARM", "AVISIT",
      "--output-name", "Table 1 (simulated)", "--out", str(out)])
for p in HERE.glob("**/*.xlsx"):  # ensure author metadata on all example workbooks
    wb = openpyxl.load_workbook(p); wb.properties.creator = wb.properties.lastModifiedBy = "Hanlin Song"; wb.save(p)
