import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "examples"))
from tflqc import recompute, compare_table, write_findings
from make_example_data import build


def test_recompute_values():
    df = pd.DataFrame(dict(G="a", AVAL=[1.0, 10.0, 100.0]))
    r = recompute(df, ["G"]).set_index("STAT")["VALUE"]
    assert r["n"] == 3 and r["mean"] == pytest.approx(37) and r["median"] == 10
    assert r["geomean"] == pytest.approx(10)
    assert r["sd"] == pytest.approx(np.std([1, 10, 100], ddof=1))


def test_geo_stats_na_with_zero():
    r = recompute(pd.DataFrame(dict(G="a", AVAL=[0.0, 2.0])), ["G"]).set_index("STAT")["VALUE"]
    assert np.isnan(r["geomean"]) and np.isnan(r["geocv"])


def test_clean_table_has_no_findings():
    lst, _ = build()
    rep = recompute(lst, ["ARM", "AVISIT"]).rename(columns={"VALUE": "REPORTED"})
    _, f = compare_table(lst, rep, ["ARM", "AVISIT"], "T")
    assert f == []


def test_injected_discrepancies_detected():
    lst, rep = build()
    cmp_, f = compare_table(lst, rep, ["ARM", "AVISIT"], "T")
    bad = set(map(tuple, cmp_.loc[cmp_.STATUS == "MISMATCH", ["ARM", "AVISIT", "STAT"]].values))
    assert bad == {("Low dose", "Week 4", "n"), ("Placebo", "Week 4", "mean"), ("High dose", "Baseline", "max"),
                   ("High dose", "Week 4", "geomean"), ("Low dose", "Baseline", "sd")}
    assert any("scale" in x.analysis for x in f)
    assert sum(x.severity == "High" for x in f) == 2


def test_workbook_format(tmp_path):
    lst, rep = build()
    cmp_, f = compare_table(lst, rep, ["ARM", "AVISIT"], "T")
    p = write_findings(f, tmp_path / "qc.xlsx", scope="s", not_checked="n", comparison=cmp_)
    wb = openpyxl.load_workbook(p); ws = wb["QC Findings"]
    assert [c.value for c in ws[1]] == ["No.", "Output", "Issue", "Brief analysis", "Recommended fix", "Severity"]
    assert ws.freeze_panes == "A2" and ws.auto_filter.ref.startswith("A1:F")
    assert ws["C2"].font.name == "Times New Roman"
    assert ws["F2"].value == "High" and ws["F2"].fill.fgColor.rgb.endswith("F8CBAD")
    assert "Notes" in wb.sheetnames and wb.properties.creator == "Hanlin Song"
