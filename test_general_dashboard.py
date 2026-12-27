import io
import json
import unittest

import pandas as pd

from ui.general_dashboard_charts import (
    build_chart, csv_bytes, excel_bytes, html_report, kpi_table,
)
from ui.general_dashboard_data import (
    CHART_TYPES, Dataset, aggregate_value, apply_filters, default_config,
    evaluate_alerts, inspect_columns, kpi_result, make_chart, next_id, normalize,
    reconcile_config, summary_table, validate_config,
)


class GeneralDashboardTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({
            "Date": ["2025-01-01", "2025-01-01", "2025-01-03", "2025-02-01"],
            "Plant": ["North", "South", "North", "South"],
            "Output tonnes": [10.0, 30.0, 20.0, 40.0],
            "Recovery %": [80.0, 90.0, 70.0, 95.0],
            "Target tonnes": [12.0, 28.0, 25.0, 35.0],
        })
        self.config = default_config(self.df)

    def dataset(self, frequency="Daily"):
        return Dataset.create(self.df, "Date", frequency)

    def test_mapping_and_aggregation(self):
        info = inspect_columns(self.df)
        self.assertEqual(info["default_date"], "Date")
        self.assertEqual(info["categories"], ["Plant"])
        ds = self.dataset()
        self.assertEqual(aggregate_value(ds, "Output tonnes", "Sum"), 100)
        self.assertEqual(aggregate_value(ds, "Recovery %", "Mean"), 83.75)
        self.assertAlmostEqual(
            aggregate_value(ds, "Recovery %", "Weighted mean", "Output tonnes"),
            (10 * 80 + 30 * 90 + 20 * 70 + 40 * 95) / 100,
        )
        self.assertEqual(aggregate_value(ds, "Output tonnes", "Latest"), 40)
        daily = summary_table(ds, self.config)
        missing = daily[daily["Period"] == "2025-01-02"].iloc[0]
        self.assertEqual(missing["Records"], 0)
        self.assertTrue(pd.isna(missing["Output tonnes (Sum)"]))
        monthly = summary_table(self.dataset("Monthly"), self.config)
        self.assertEqual(monthly["Output tonnes (Sum)"].tolist(), [60, 40])

    def test_filters_targets_and_alerts(self):
        c = self.config
        c["filters"]["groups"] = {"Plant": ["North"]}
        c["filters"]["numeric"] = [{"id": next_id(c), "parameter": "Output tonnes", "min": 15, "max": None}]
        filtered, start, end = apply_filters(self.dataset(), c["filters"])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered.raw.iloc[0]["Output tonnes"], 20)

        c["targets"] = [{
            "id": next_id(c), "parameter": "Output tonnes", "source": "Data column",
            "value": 0.0, "column": "Target tonnes", "basis": "Constant level",
        }]
        kpi = next(k for k in c["kpis"] if k["parameter"] == "Output tonnes")
        c["period_mode"] = "Entire filtered range"
        result = kpi_result(self.dataset(), c, kpi)
        self.assertEqual(result["target"], 100)
        self.assertEqual(result["attainment"], 100)
        filtered_result = kpi_result(filtered, c, kpi, start, end)
        self.assertEqual(filtered_result["value"], 20)
        self.assertEqual(filtered_result["target"], 25)
        self.assertEqual(filtered_result["attainment"], 80)

        c["targets"][0].update(source="Fixed value", value=5.0, basis="Daily total", column=None)
        result = kpi_result(self.dataset(), c, kpi)
        self.assertEqual(result["target"], 32 * 5)

        c["alerts"] = [{
            "id": next_id(c), "parameter": "Recovery %", "operator": "Below",
            "threshold": 85.0, "severity": "Critical", "basis": "Individual records",
            "aggregation": "Mean", "weight": None, "group": "Plant",
            "message": "", "enabled": True,
        }]
        alerts = evaluate_alerts(self.dataset(), c)
        self.assertEqual(len(alerts), 2)
        c["alerts"][0]["basis"] = "Aggregated periods"
        alerts = evaluate_alerts(self.dataset("Monthly"), c)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts.iloc[0]["Value"], 75)

    def test_all_chart_types(self):
        for frequency in ("Daily", "Weekly", "Monthly"):
            ds = self.dataset(frequency)
            for kind in CHART_TYPES:
                for axis in ("Time", "Category"):
                    ch = make_chart(self.config, ["Output tonnes"], kind=kind, axis=axis, group="Plant")
                    ch["x"] = "Recovery %"
                    if kind == "Combination":
                        ch["secondary"] = ["Recovery %"]
                    with self.subTest(frequency=frequency, kind=kind, axis=axis):
                        fig, notes = build_chart(ds, self.config, ch)
                        self.assertIsNotNone(fig, notes)

    def test_data_without_dates_and_invalid_dates(self):
        df = self.df.drop(columns=["Date"])
        c = default_config(df)
        self.assertIsNone(c["date"])
        ds = Dataset.create(df, None, c["frequency"])
        for ch in c["charts"]:
            fig, notes = build_chart(ds, c, ch)
            self.assertIsNotNone(fig, notes)

        df = self.df.copy()
        df.loc[0, "Date"] = "invalid"
        self.assertEqual(inspect_columns(df)["default_date"], "Date")
        ds = Dataset.create(df, "Date", "Daily")
        filtered, _, _ = apply_filters(ds, default_config(df)["filters"])
        self.assertEqual(len(filtered), 3)

    def test_configuration_round_trip_and_removed_columns(self):
        restored = validate_config(json.dumps(self.config), self.df)
        self.assertEqual(restored["kpis"], self.config["kpis"])
        with self.assertRaises(ValueError):
            validate_config(b"not json", self.df)
        with self.assertRaises(ValueError):
            validate_config(json.dumps(self.config), self.df.drop(columns=["Recovery %"]))
        reduced = self.df.drop(columns=["Recovery %"])
        reconciled, changed = reconcile_config(self.config, reduced)
        self.assertTrue(changed)
        self.assertNotIn("Recovery %", reconciled["parameters"])
        validate_config(reconciled, reduced)

    def test_exports_escape_user_content(self):
        frame = pd.DataFrame({"Name": ["=1+1", "<script>alert(1)</script>"], "Value": [1, 2]})
        self.assertIn("'=1+1", csv_bytes(frame).decode("utf-8-sig"))
        workbook = excel_bytes({"Data": frame})
        loaded = pd.read_excel(io.BytesIO(workbook), sheet_name="Data")
        self.assertEqual(loaded.loc[0, "Name"], "'=1+1")
        ds = self.dataset()
        kpis = [kpi_result(ds, self.config, k) for k in self.config["kpis"]]
        report = html_report(
            "<script>alert(1)</script>", [("Dataset", "test.csv")], kpis, [],
            evaluate_alerts(ds, self.config), kpi_table(kpis),
        ).decode("utf-8")
        self.assertNotIn("<script>alert(1)</script>", report)
        self.assertIn("&lt;script&gt;", report)

    def test_normalize_duplicate_names(self):
        df = pd.DataFrame([[1, 2, 3]], columns=[1, "1", "1 (2)"])
        out = normalize(df)
        self.assertEqual(len(set(out.columns)), 3)
        self.assertEqual(df.columns.tolist(), [1, "1", "1 (2)"])


if __name__ == "__main__":
    unittest.main()
