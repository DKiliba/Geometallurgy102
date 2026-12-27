import copy
import json
import unittest

import pandas as pd

from ui.general_dashboard_charts import build_chart, chart_title
from ui.general_dashboard_data import (
    Dataset, add_record_count, default_config, inspect_columns, make_chart,
    set_chart_columns, validate_config,
)


class ChartSelectionTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({
            "Date": pd.date_range("2025-01-01", periods=8, freq="D"),
            "ore1": [1., 2., 3., 4., 5., 6., 7., 8.],
            "ore2": [2., 3., 4., 5., 6., 7., 8., 9.],
            "Feed tons": [10., 20., 30., 40., 50., 60., 70., 80.],
            "Dry tons": [9., 18., 27., 36., 45., 54., 63., 72.],
            "Recovery_%": [80., 81., 82., 83., 84., 85., 86., 87.],
            "SAG Power": [100., 110., 120., 130., 140., 150., 160., 170.],
        })
        self.c = default_config(self.df)

    def test_changes_only_one_chart_and_preserves_types_across_intervals(self):
        original = copy.deepcopy(self.c)
        types = [ch["type"] for ch in self.c["charts"]]
        self.assertEqual(types[0], "Combination")
        self.assertIn("Stacked area", types)
        self.assertIn("Histogram", types)
        ch = self.c["charts"][1]
        set_chart_columns(self.c, ch, "parameters", ["SAG Power", "Recovery_%"])
        self.assertEqual(ch["title"], "")
        for i in range(len(types)):
            if i != 1:
                self.assertEqual(self.c["charts"][i], original["charts"][i])
        for frequency in ("Daily", "Weekly", "Monthly"):
            ds = Dataset.create(self.df, "Date", frequency)
            for chart in self.c["charts"]:
                fig, notes = build_chart(ds, self.c, chart)
                self.assertIsNotNone(fig, (chart_title(chart, ds, self.c), notes))
                self.assertTrue(fig.data)
            fig, _ = build_chart(ds, self.c, ch)
            self.assertEqual([t.name for t in fig.data], ["SAG Power", "Recovery_%"])
        self.assertEqual([ch["type"] for ch in self.c["charts"]], types)
        self.assertEqual([ch["wide"] for ch in self.c["charts"]], [ch["wide"] for ch in original["charts"]])
        self.assertEqual(self.c["kpis"], original["kpis"])

    def test_aggregation_combination_and_scatter(self):
        ch = self.c["charts"][0]
        set_chart_columns(self.c, ch, "parameters", ["Recovery_%"])
        self.assertEqual(ch["type"], "Combination")
        self.assertEqual(ch["parameters"], ["Recovery_%"])
        self.assertEqual(ch["secondary"], ["Feed tons"])
        self.assertEqual(ch["aggregation"], "Mean")
        set_chart_columns(self.c, ch, "secondary", ["SAG Power"])
        self.assertEqual(ch["secondary"], ["SAG Power"])

        scatter = make_chart(self.c, ["SAG Power"], kind="Scatter")
        scatter["x"] = "Feed tons"
        self.c["charts"].append(scatter)
        set_chart_columns(self.c, scatter, "x", "SAG Power")
        self.assertEqual((scatter["x"], scatter["parameters"]), ("SAG Power", ["Feed tons"]))
        self.assertEqual(scatter["type"], "Scatter")

        ch["title"] = "My custom chart"
        set_chart_columns(self.c, ch, "parameters", [])
        ds = Dataset.create(self.df, "Date", "Daily")
        fig, notes = build_chart(ds, self.c, ch)
        self.assertIsNone(fig)
        self.assertTrue(notes)
        set_chart_columns(self.c, ch, "parameters", ["Dry tons"])
        self.assertEqual(ch["title"], "My custom chart")

    def test_saved_configurations_from_previous_versions(self):
        set_chart_columns(self.c, self.c["charts"][0], "parameters", ["Dry tons"])
        restored = validate_config(json.dumps(self.c), self.df)
        self.assertEqual(restored["charts"], self.c["charts"])

        legacy = copy.deepcopy(self.c)
        for field in ("title_mode", "period_mode", "selected_period"):
            legacy.pop(field, None)
        legacy["title"] = "Operations performance dashboard"
        restored = validate_config(json.dumps(legacy), self.df)
        self.assertEqual(restored["charts"], legacy["charts"])

        previous = copy.deepcopy(self.c)
        previous["selection"] = {
            "mode": "Custom", "columns": ["Removed column"], "categories": [],
            "kpis": None, "charts": {},
        }
        restored = validate_config(json.dumps(previous), self.df)
        self.assertNotIn("selection", restored)
        self.assertEqual(restored["charts"], self.c["charts"])

    def test_scatter_axes_remain_distinct(self):
        scatter = make_chart(self.c, ["SAG Power"], kind="Scatter")
        scatter["x"] = "Feed tons"
        self.c["parameters"] = ["SAG Power", "Feed tons"]
        set_chart_columns(self.c, scatter, "parameters", ["SAG Power", "Feed tons"],
                          available=["SAG Power", "Feed tons", "Dry tons"])
        self.assertEqual(scatter["x"], "Dry tons")

        scatter["x"] = "Feed tons"
        scatter["parameters"] = ["SAG Power"]
        set_chart_columns(self.c, scatter, "parameters", ["SAG Power", "Feed tons"])
        self.assertEqual((scatter["x"], scatter["parameters"]), ("SAG Power", ["Feed tons"]))

        scatter["x"] = "Feed tons"
        scatter["parameters"] = []
        set_chart_columns(self.c, scatter, "parameters", ["Feed tons"])
        self.assertNotEqual(scatter["x"], "Feed tons")
        self.assertNotIn(scatter["x"], scatter["parameters"])

    def test_legacy_configuration_removes_missing_columns(self):
        previous = copy.deepcopy(self.c)
        previous["selection"] = {"mode": "Custom", "columns": [], "categories": [], "kpis": None, "charts": {}}
        previous["charts"][0]["parameters"] = ["Removed column"]
        restored = validate_config(json.dumps(previous), self.df)
        self.assertEqual(restored["charts"][0]["parameters"], [])
        self.assertEqual(restored["charts"][1:], self.c["charts"][1:])
        previous.pop("selection")
        with self.assertRaises(ValueError):
            validate_config(json.dumps(previous), self.df)

    def test_undated_and_categorical_datasets(self):
        for df in (
            pd.DataFrame({"Region": ["A", "B", "A"], "Channel": ["X", "Y", "Y"],
                          "Sales": [1., 2., 3.], "Orders": [2., 3., 4.]}),
            pd.DataFrame({"Department": ["A", "B", "A"], "Status": ["Open", "Closed", "Open"]}),
        ):
            info = inspect_columns(df)
            prepared, info = add_record_count(df, info)
            c = default_config(prepared, info)
            ds = Dataset.create(prepared, None, "Daily")
            ch = c["charts"][0]
            kind = ch["type"]
            set_chart_columns(c, ch, "group", df.columns[1])
            fig, notes = build_chart(ds, c, ch)
            self.assertIsNotNone(fig, notes)
            self.assertEqual(ch["type"], kind)
            self.assertIn(df.columns[1], chart_title(ch, ds, c))


if __name__ == "__main__":
    unittest.main()
