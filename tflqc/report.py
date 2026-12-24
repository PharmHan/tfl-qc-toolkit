"""Write the QC findings workbook."""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

FONT = "Times New Roman"
SEV_FILL = {"High": "F8CBAD", "Medium": "FFE699", "Low": "E2EFDA"}
SEV_ORDER = {"High": 0, "Medium": 1, "Low": 2}
HEADER = ["No.", "Output", "Issue", "Brief analysis", "Recommended fix", "Severity"]


def write_findings(findings, path, scope="", not_checked="", comparison=None, author="Hanlin Song", matching_rule=None):
    thin = Side(style="thin"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    hfill = PatternFill("solid", fgColor="D9E1F2")
    findings = sorted(findings, key=lambda f: SEV_ORDER[f.severity])
    wb = Workbook(); ws = wb.active; ws.title = "QC Findings"
    for j, h in enumerate(HEADER, 1):
        c = ws.cell(1, j, h); c.font = Font(name=FONT, bold=True, size=11); c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = bd
    for i, f in enumerate(findings, 2):
        for j, v in enumerate([i - 1, f.output, f.issue, f.analysis, f.fix, f.severity], 1):
            c = ws.cell(i, j, v); c.font = Font(name=FONT, size=10.5); c.border = bd
            c.alignment = Alignment(horizontal="center" if j in (1, 6) else "left", vertical="center", wrap_text=True)
        ws.cell(i, 6).fill = PatternFill("solid", fgColor=SEV_FILL[f.severity])
    for col, w in zip("ABCDEF", [6, 22, 48, 44, 40, 10]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:F{max(len(findings) + 1, 2)}"
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    cnt = {s: sum(f.severity == s for f in findings) for s in SEV_FILL}
    notes = [("Item", "Content"), ("Scope", scope),
             ("Summary", f"{len(findings)} findings: High {cnt['High']}, Medium {cnt['Medium']}, Low {cnt['Low']}"),
             ("Severity definitions", "High: wrong number or conclusion, must be corrected. "
              "Medium: affects interpretation or consistency, should be corrected. "
              "Low: formatting, wording or documentation."),
             ("Matching rule", matching_rule or "Counts must match exactly; other statistics match when equal after rounding to "
              "the reported decimals or within 0.1% relative difference."),
             ("Not checked", not_checked)]
    ns = wb.create_sheet("Notes")
    for i, (a, b) in enumerate(notes, 1):
        for j, v in enumerate((a, b), 1):
            c = ns.cell(i, j, v); c.border = bd; c.font = Font(name=FONT, size=10.5, bold=(i == 1 or j == 1))
            c.alignment = Alignment(vertical="center", wrap_text=True)
            if i == 1: c.fill = hfill
    ns.column_dimensions["A"].width = 22; ns.column_dimensions["B"].width = 90

    if comparison is not None:
        cs = wb.create_sheet("Comparison Detail")
        cs.append(list(comparison.columns))
        for row in comparison.itertuples(index=False):
            cs.append([None if (isinstance(v, float) and v != v) else v for v in row])
        for row in cs.iter_rows():
            for c in row:
                c.font = Font(name=FONT, size=10, bold=c.row == 1); c.border = bd
        cs.freeze_panes = "A2"; cs.auto_filter.ref = cs.dimensions
    wb.properties.creator = author; wb.properties.lastModifiedBy = author
    wb.save(path)
    return path

