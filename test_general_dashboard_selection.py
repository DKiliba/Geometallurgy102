import copy
import json
import unittest

import pandas as pd

from ui.general_dashboard_charts import build_chart, chart_title, kpi_html, kpi_table
from ui.general_dashboard_data import (
    Dataset, default_config, evaluate_alerts, inspect_columns, kpi_result,
    reconcile_config, source_records, statistics_table, summary_table, validate_config,
)
from ui.general_dashboard_selection import (
    category_summary, column_types, display_config, ensure_selection, update_categories,
)


class DashboardSelectionTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({
            "Date": ["2025-01-01", "2025-01-02", "2025-02-01", "2025-02-02"],
            "Region": ["East", "West", "East", "East"],
            "Sales": [10.0, 20.0, 30.0, 40.0],
            "Orders": [1.0, 2.0, 3.0, 4.0],
            "Score": [5.0, 6.0, 7.0, 8.0],
        })
        self.info = inspect_columns(self.df)
        self.c = default_config(self.df, self.info)
        self.c["alerts"] = [
            {"id": 100 + i, "parameter": p, "operator": "Above", "threshold": 0.0,
             "severity": "Warning", "basis": "Aggregated periods", "aggregation": "Sum",
             "weight": None, "group": None, "message": "", "enabled": True}
            for i, p in enumerate(["Sales", "Orders"])
        ]

    def choose(self, columns, **kwargs):
        s = ensure_selection(self.c)
        s.update(mode="Custom", columns=list(columns), **kwargs)
        update_categories(self.c, column_types(self.df, self.info, self.c))
        return display_config(self.c)

    def test_automatic_default_and_restore(self):
        self.assertIs(display_config(self.c), self.c)
        self.choose(["Orders"])
        self.c.pop("selection")
        self.assertIs(display_config(self.c), self.c)

    def test_order_categories_intervals_alerts_and_records(self):
        shown = self.choose(["Region", "Orders", "Sales"])
        self.assertEqual([k["parameter"] for k in shown["kpis"]], ["Region", "Orders", "Sales"])
        self.assertEqual(shown["parameters"], ["Orders", "Sales"])
        self.assertEqual(shown["groups"], ["Region"])
        for frequency in ("Daily", "Weekly", "Monthly"):
            ds = Dataset.create(self.df, "Date", frequency)
            kpis = [kpi_result(ds, shown, k) for k in shown["kpis"]]
            self.assertEqual(kpis[0]["value"], "East")
            self.assertIn("Most frequent category", kpi_html(kpis[0]))
            self.assertIn('title="East">East</div>', kpi_html(kpis[0]))
            self.assertEqual(len(kpi_table(kpis)), 3)
            for ch in shown["charts"]:
                fig, notes = build_chart(ds, shown, ch)
                self.assertIsNotNone(fig, (chart_title(ch, ds, shown), notes))
                self.assertEqual(len(fig.data), 1)
                trace = fig.data[0]
                if ch.get("group") == "Region":
                    self.assertEqual(list(trace.y), ["East"])
                    self.assertEqual(sum(trace.x), 4.0 if frequency == "Daily" else 7.0)
                else:
                    parameter = ch["parameters"][0]
                    self.assertEqual(trace.name, parameter)
                    self.assertEqual(float(pd.Series(trace.y, dtype=float).sum()), float(self.df[parameter].sum()))
            self.assertEqual(statistics_table(ds, shown)["Parameter"].tolist(), ["Orders", "Sales"])
            self.assertEqual(summary_table(ds, shown).columns.tolist(),
                             ["Period", "Records", "Region (Most frequent)", "Orders (Sum)", "Sales (Sum)"])
            self.assertEqual(source_records(ds, shown).columns.tolist(), ["Date", "Region", "Orders", "Sales"])
        shown = self.choose(["Orders"])
        ds = Dataset.create(self.df, "Date", "Daily")
        self.assertEqual(evaluate_alerts(ds, shown)["Parameter"].unique().tolist(), ["Orders"])
        self.assertEqual(len(self.c["alerts"]), 2)
        self.assertEqual(shown["_hidden_alerts"], 1)

    def test_independent_kpis_and_charts(self):
        first = self.c["charts"][0]
        s = ensure_selection(self.c)
        s["kpis"] = ["Score", "Region"]
        s["charts"] = {f"chart:{first['id']}": {"columns": ["Orders", "Region"]}}
        update_categories(self.c, column_types(self.df, self.info, self.c))
        original = copy.deepcopy(self.c)
        shown = display_config(self.c)
        self.assertEqual([k["parameter"] for k in shown["kpis"]], ["Score", "Region"])
        self.assertEqual(shown["charts"][0]["parameters"], ["Orders"])
        self.assertEqual(shown["charts"][0]["group"], "Region")
        self.assertEqual(shown["parameters"], original["parameters"])
        self.assertEqual(self.c, original)

        shown = self.choose(["Sales"], kpis=["Orders"])
        self.assertEqual([k["parameter"] for k in shown["kpis"]], ["Orders"])

    def test_empty_and_category_only(self):
        shown = self.choose([])
        self.assertEqual(shown["kpis"], [])
        self.assertEqual(shown["charts"], [])
        self.assertEqual(shown["alerts"], [])
        ds = Dataset.create(self.df.drop(columns=["Date"]), None, "Daily")
        self.c["date"] = None
        shown = self.choose(["Region"])
        self.assertTrue(shown["charts"][0]["count_category"])
        fig, notes = build_chart(ds, shown, shown["charts"][0])
        self.assertIsNotNone(fig, notes)
        self.assertEqual(category_summary(ds, shown).iloc[0]["Most frequent"], "East")
        self.assertEqual(summary_table(ds, shown).iloc[0]["Value"], "East")
        shown = self.choose([])
        self.assertTrue(source_records(ds, shown).empty or len(source_records(ds, shown).columns) == 0)

    def test_save_restore_legacy_and_removed_columns(self):
        self.choose(["Orders", "Region"], kpis=["Sales"])
        restored = validate_config(json.dumps(self.c), self.df)
        self.assertEqual(restored["selection"], self.c["selection"])
        legacy = dict(self.c)
        legacy.pop("selection")
        self.assertNotIn("selection", validate_config(legacy, self.df))
        bad = json.loads(json.dumps(self.c))
        bad["selection"]["columns"] = ["Unknown"]
        with self.assertRaises(ValueError):
            validate_config(bad, self.df)
        adapted = validate_config(bad, self.df, reconcile_missing=True)
        self.assertEqual(adapted["selection"]["columns"], [])
        bad["selection"]["columns"] = [123]
        with self.assertRaises(ValueError):
            validate_config(bad, self.df, reconcile_missing=True)

        # A selected column need not be part of the original mapping.
        self.c["parameters"].remove("Score")
        self.c["kpis"] = [k for k in self.c["kpis"] if k["parameter"] != "Score"]
        self.c["charts"] = []
        self.choose(["Score", "Orders"])
        reduced, changed = reconcile_config(self.c, self.df.drop(columns=["Score"]))
        self.assertTrue(changed)
        self.assertEqual(reduced["selection"]["columns"], ["Orders"])

    def test_multiple_chart_categories_and_cleared_groups(self):
        self.df["Channel"] = ["Online", "Online", "Store", "Online"]
        self.info = inspect_columns(self.df)
        ds = Dataset.create(self.df, "Date", "Monthly")
        shown = self.choose(["Orders"], charts={"extra:1": {"columns": ["Region", "Channel"]}})
        ch = shown["charts"][-1]
        fig, notes = build_chart(ds, shown, ch)
        self.assertIsNotNone(fig, notes)
        self.assertEqual(set(fig.data[0].y), {"East / Store", "East / Online"})
        self.assertIn("Region / Channel", chart_title(ch, ds, shown))
        self.assertEqual(source_records(ds, shown).columns.tolist(), ["Date", "Orders", "Region", "Channel"])

        shown = self.choose(["Orders"], charts={"extra:1": {"columns": ["Sales", "Region", "Channel"]}})
        fig, notes = build_chart(ds, shown, shown["charts"][-1])
        self.assertIsNotNone(fig, notes)
        self.assertEqual(set(fig.data[0].x), {"East / Store", "East / Online"})
        self.assertEqual(sum(fig.data[0].y), 70.0)

        shown = self.choose(["Region"], charts={
            "column:Region": {"columns": ["Region"], "clear_group": True, "axis": "Time"}
        })
        fig, notes = build_chart(ds, shown, shown["charts"][0])
        self.assertIsNotNone(fig, notes)
        self.assertEqual(list(fig.data[0].y), ["East"])

        reduced = self.df.drop(columns=["Channel"])
        saved = copy.deepcopy(self.c)
        saved["selection"]["columns"] = ["Channel", "Orders"]
        saved["selection"]["charts"] = {"extra:1": {"columns": ["Channel", "Sales"], "group": "Channel"}}
        restored = validate_config(saved, reduced, reconcile_missing=True)
        self.assertEqual(restored["selection"]["columns"], ["Orders"])
        self.assertEqual(restored["selection"]["charts"]["extra:1"]["columns"], ["Sales"])
        self.assertNotIn("group", restored["selection"]["charts"]["extra:1"])


if __name__ == "__main__":
    unittest.main()
