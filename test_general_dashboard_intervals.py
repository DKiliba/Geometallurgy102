import json
import unittest

import pandas as pd

from ui.general_dashboard_charts import build_chart, chart_title, kpi_table
from ui.general_dashboard_data import (
    Dataset, add_record_count, alert_rule_summary, apply_filters, automatic_title, available_periods, is_partial,
    default_config, evaluate_alerts, inspect_columns, kpi_result, make_chart,
    next_id, normalize, reporting_scope, statistics_table, validate_config,
)


class DashboardIntervalTests(unittest.TestCase):
    def setUp(self):
        dates = pd.date_range("2025-01-01", "2025-02-28")
        self.df = pd.DataFrame({
            "Date": dates.strftime("%Y-%m-%d"),
            "Region": ["East" if i % 2 else "West" for i in range(len(dates))],
            "Sales": [float(i + 1) for i in range(len(dates))],
            "Score": [float(50 + i % 10) for i in range(len(dates))],
        })
        self.c = default_config(self.df)
        self.sales = next(k for k in self.c["kpis"] if k["parameter"] == "Sales")

    def ds(self, frequency):
        return Dataset.create(self.df, "Date", frequency)

    def rule(self, operator, threshold, basis="Aggregated periods", enabled=True):
        return {
            "id": next_id(self.c), "parameter": "Sales", "operator": operator,
            "threshold": float(threshold), "severity": "Warning", "basis": basis,
            "aggregation": "Sum", "weight": None, "group": None,
            "message": "", "enabled": enabled,
        }

    def test_kpis_targets_and_charts_follow_interval(self):
        self.c["targets"] = [{
            "id": next_id(self.c), "parameter": "Sales", "source": "Fixed value",
            "value": 10.0, "column": None, "basis": "Daily total",
        }]
        expected = {"Daily": (59.0, 1), "Weekly": (285.0, 5), "Monthly": (sum(range(32, 60)), 28)}
        for frequency, (value, days) in expected.items():
            with self.subTest(frequency=frequency):
                ds = self.ds(frequency)
                k = kpi_result(ds, self.c, self.sales)
                self.assertEqual(k["value"], value)
                self.assertEqual(k["latest"], value)
                self.assertEqual(k["target"], 10 * days)
                self.assertEqual(kpi_table([k]).iloc[0]["Time interval"], frequency)
                indexed = self.df.assign(Date=pd.to_datetime(self.df["Date"])).set_index("Date")
                rule = {"Daily": "D", "Weekly": "W-SUN", "Monthly": "MS"}[frequency]
                sales = indexed["Sales"].resample(rule).sum().tolist()
                scores = indexed["Score"].resample(rule).mean().tolist()
                for kind, axis, group in [
                    ("Histogram", "Time", None), ("Box", "Time", None),
                    ("Scatter", "Time", None),
                ]:
                    ch = make_chart(self.c, ["Sales"], kind=kind, axis=axis, group=group)
                    ch["x"] = "Score"
                    fig, _ = build_chart(ds, self.c, ch)
                    trace = fig.data[0]
                    values = trace.y if kind == "Box" else trace.x
                    self.assertEqual(len(values), ds.periods().nunique())
                    if kind == "Scatter":
                        self.assertEqual(list(trace.y), sales)
                        self.assertEqual(list(trace.x), scores)
                    else:
                        self.assertEqual(list(values), sales)
                ch = make_chart(self.c, ["Sales"], kind="Bar", axis="Category", group="Region")
                fig, _ = build_chart(ds, self.c, ch)
                self.assertEqual(sum(fig.data[0].y), value)
                self.assertIn(k["scope"], chart_title(ch, ds, self.c))
                stats = statistics_table(ds, self.c)
                self.assertEqual(stats.iloc[0]["Periods"], ds.periods().nunique())

    def test_first_and_last_partial_periods(self):
        self.df = self.df.iloc[1:].reset_index(drop=True)
        for frequency in ("Weekly", "Monthly"):
            ds = self.ds(frequency)
            filtered, start, end = apply_filters(ds, self.c["filters"])
            periods = available_periods(ds)
            self.assertTrue(is_partial(ds, periods[-1]))
            self.assertTrue(is_partial(filtered, periods[-1], start, end))
        weekly = self.ds("Weekly")
        self.assertFalse(is_partial(weekly, pd.Timestamp("2025-01-06")))
        self.assertTrue(is_partial(weekly, pd.Timestamp("2025-02-24")))

    def test_selected_period_and_entire_range(self):
        self.c.update(period_mode="Selected period", selected_period="2025-01-10")
        k = kpi_result(self.ds("Daily"), self.c, self.sales)
        self.assertEqual((k["value"], k["previous"]), (10, 9))
        k = kpi_result(self.ds("Monthly"), self.c, self.sales)
        self.assertEqual(k["value"], sum(range(1, 32)))
        self.c.update(period_mode="Entire filtered range", selected_period=None)
        k = kpi_result(self.ds("Monthly"), self.c, self.sales)
        self.assertEqual(k["value"], self.df["Sales"].sum())
        self.assertEqual(k["comparison"], "")

    def test_upper_lower_alerts_filters_and_intervals(self):
        self.c["alerts"] = [
            self.rule("Above", 40), self.rule("Below", 10),
            self.rule("Above", 100000), self.rule("Below", -1),
            self.rule("Above", 0, enabled=False),
        ]
        daily = self.ds("Daily")
        summary = alert_rule_summary(daily, self.c)
        self.assertEqual(summary["Triggered"].tolist(), [19, 9, 0, 0, 0])
        self.assertEqual(summary["Status"].tolist(),
                         ["Triggered", "Triggered", "Not triggered", "Not triggered", "Disabled"])
        monthly = alert_rule_summary(self.ds("Monthly"), self.c)
        self.assertEqual(monthly["Triggered"].tolist(), [2, 0, 0, 0, 0])

        self.c["filters"]["groups"] = {"Region": ["East"]}
        filtered, start, end = apply_filters(daily, self.c["filters"])
        alerts = evaluate_alerts(filtered, self.c)
        east = self.df[self.df.Region == "East"]["Sales"]
        self.assertEqual(len(alerts), int(((east > 40) | (east < 10)).sum()))
        scope, _, _, _ = reporting_scope(filtered, self.c, start, end)
        self.assertEqual(len(evaluate_alerts(scope, self.c)), 1)

    def test_inclusive_thresholds_and_undated_aggregates(self):
        df = self.df.drop(columns=["Date"])
        c = default_config(df)
        ds = Dataset.create(df, None, "Daily")
        c["alerts"] = [
            self.rule("At or above", 59, basis="Individual records"),
            self.rule("At or below", 1, basis="Individual records"),
            self.rule("Above", 100),
        ]
        self.assertEqual(alert_rule_summary(ds, c)["Triggered"].tolist(), [1, 1, 1])

    def test_titles_and_saved_configuration(self):
        self.assertEqual(self.c["title"], "Sales and revenue dashboard")
        self.c.update(title="Board review", title_mode="Custom")
        restored = validate_config(json.dumps(self.c), self.df)
        self.assertEqual((restored["title"], restored["title_mode"]), ("Board review", "Custom"))
        legacy = dict(self.c)
        for key in ("title_mode", "period_mode", "selected_period"):
            legacy.pop(key)
        legacy["title"] = "Operations performance dashboard"
        restored = validate_config(legacy, self.df)
        self.assertEqual(restored["title_mode"], "Automatic")
        self.assertEqual(restored["period_mode"], "Latest period")
        legacy["title"] = "My previous title"
        self.assertEqual(validate_config(legacy, self.df)["title"], "My previous title")
        generic = pd.DataFrame({"Alpha": [1, 2], "Beta": [3, 4]})
        self.assertEqual(default_config(generic)["title"], "Alpha and Beta dashboard")
        patients = pd.DataFrame({"Patient": ["A", "B"], "Temperature": [36.5, 37.0]})
        self.assertEqual(automatic_title(patients, default_config(patients)), "Healthcare dashboard")

    def test_universal_dataset_detection(self):
        df = normalize(pd.DataFrame({
            "Month": ["Jan 2025", "Feb 2025", "Mar 2025"],
            "Revenue": ["$1,200", "$1,500", "-$20"],
        }))
        info = inspect_columns(df)
        self.assertEqual(info["default_date"], "Month")
        self.assertEqual(info["numbers"], ["Revenue"])
        ds = Dataset.create(df, "Month", "Monthly")
        self.assertEqual(ds.num("Revenue").tolist(), [1200, 1500, -20])

        text = normalize(pd.DataFrame({"Department": ["A", "B", "A"]}))
        text, info = add_record_count(text, inspect_columns(text))
        c = default_config(text, info)
        ds = Dataset.create(text, None, "Daily")
        self.assertEqual(kpi_result(ds, c, c["kpis"][0])["value"], 3)
        validate_config(c, text)


if __name__ == "__main__":
    unittest.main()
