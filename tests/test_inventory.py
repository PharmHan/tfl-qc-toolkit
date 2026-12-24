"""All manifest rows are fictional; no real study material."""
import unittest
from io import BytesIO
import openpyxl
import pandas as pd
from tflqc import reconcile_inventory, compare_table, write_findings


def manifest(ids, **kwargs):
    return pd.DataFrame({"ARM": ["A"] * len(ids), "VOLUME": ["V1"] * len(ids),
                         "OUTPUT_ID": ids, **kwargs})


class InventoryTests(unittest.TestCase):
    def test_identical_counts_hide_wrong_id(self):
        expected = manifest(["T-01", "T-02"], PAGE_LABEL=["i", "ii"], PDF_INDEX=[4, 5])
        observed = manifest(["T-01", "T-03"], PAGE_LABEL=["i", "ii"], PDF_INDEX=[4, 5])
        detail, _ = reconcile_inventory(expected, observed)
        self.assertEqual(set(detail.STATUS), {"MATCH", "MISSING OUTPUT", "EXTRA OUTPUT"})

    def test_printed_page_and_index_separate(self):
        a = manifest(["T-01"], PAGE_LABEL=["iv"], PDF_INDEX=[5])
        b = manifest(["T-01"], PAGE_LABEL=["iv"], PDF_INDEX=[6])
        detail, _ = reconcile_inventory(a, b)
        self.assertEqual(detail.STATUS.iloc[0], "PDF_INDEX MISMATCH")
        b["PAGE_LABEL"] = None
        detail, _ = reconcile_inventory(a, b)
        self.assertIn("PAGE_LABEL NOT VERIFIED", detail.STATUS.iloc[0])

    def test_duplicates_never_paired(self):
        a = manifest(["T-01", "T-01"], TITLE=["first", "second"])
        b = manifest(["T-01"], TITLE=["first"])
        detail, _ = reconcile_inventory(a, b)
        self.assertEqual(len(detail), 1)
        self.assertEqual(detail.STATUS.iloc[0], "AMBIGUOUS DUPLICATE KEY")

    def test_missing_and_numeric_keys_invalid(self):
        detail, _ = reconcile_inventory(manifest([None, 1, "01"]), manifest(["01"]))
        self.assertEqual(sum(detail.STATUS == "INVALID EXPECTED KEY"), 2)
        self.assertEqual(sum(detail.STATUS == "MATCH"), 1)

    def test_order_matching_relative(self):
        a = manifest(["T-01", "T-02", "T-03"])
        b = manifest(["T-01", "T-03"])
        detail, _ = reconcile_inventory(a, b)
        self.assertNotIn("ORDER MISMATCH", " ".join(detail.STATUS))
        b = manifest(["T-03", "T-01"])
        detail, _ = reconcile_inventory(a, b)
        self.assertEqual(sum(detail.STATUS.str.contains("ORDER MISMATCH")), 2)

    def test_workbook_roundtrip(self):
        detail, findings = reconcile_inventory(manifest(["T-01"]), manifest(["T-02"]))
        stream = BytesIO()
        write_findings(findings, stream, comparison=detail, matching_rule="Exact key")
        stream.seek(0)
        wb = openpyxl.load_workbook(stream)
        self.assertEqual(wb["Notes"]["B5"].value, "Exact key")
        self.assertEqual(wb["Comparison Detail"].max_row, 3)
        self.assertEqual(wb["QC Findings"].max_row, 3)

    def test_same_output_id_in_different_volume(self):
        a = manifest(["T-01", "T-01"])
        a["VOLUME"] = ["V1", "V2"]
        detail, findings = reconcile_inventory(a, a)
        self.assertEqual(list(detail.STATUS), ["MATCH", "MATCH"])
        self.assertEqual(findings, [])


class NumericRegressions(unittest.TestCase):
    def test_fractional_n(self):
        listing = pd.DataFrame({"G": ["a"], "AVAL": [2.0]})
        reported = pd.DataFrame({"G": ["a"], "STAT": ["n"], "REPORTED": [1.9]})
        detail, _ = compare_table(listing, reported, ["G"], "synthetic")
        self.assertEqual(detail.loc[detail.STAT == "n", "STATUS"].iloc[0], "MISMATCH")

    def test_zero_reported(self):
        listing = pd.DataFrame({"G": ["a"], "AVAL": [2.0]})
        reported = pd.DataFrame({"G": ["a"], "STAT": ["mean"], "REPORTED": [0.0]})
        detail, _ = compare_table(listing, reported, ["G"], "synthetic")
        self.assertEqual(detail.loc[detail.STAT == "mean", "STATUS"].iloc[0], "MISMATCH")

    def test_extreme_ratio_never_crashes(self):
        for actual, displayed in [(1e-200, 1e200), (1e200, 1e-200)]:
            listing = pd.DataFrame({"G": ["a"], "AVAL": [actual]})
            reported = pd.DataFrame({"G": ["a"], "STAT": ["mean"], "REPORTED": [displayed]})
            detail, findings = compare_table(listing, reported, ["G"], "synthetic")
            self.assertEqual(detail.loc[detail.STAT == "mean", "STATUS"].iloc[0], "MISMATCH")
            self.assertTrue(any("scale error" in f.analysis for f in findings))

    def test_duplicate_reported_rejected(self):
        listing = pd.DataFrame({"G": ["a"], "AVAL": [2.0]})
        reported = pd.DataFrame({"G": ["a", "a"], "STAT": ["n", "n"], "REPORTED": [1, 1]})
        with self.assertRaises(ValueError):
            compare_table(listing, reported, ["G"], "synthetic")



