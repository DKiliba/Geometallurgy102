import json
import os
import unittest
from pathlib import Path

import pandas as pd

from modules.review_engine import (
    add_review_note,
    append_new_rows,
    build_project,
    dated_forecast,
    freeze_pack,
    interpret_period,
    load_pack,
    load_project,
    management_pack_text,
    recommend_actions,
    reconcile_streams,
    run_full_review,
)
from modules.review_schema import infer_schema


STORE_GEOMET = Path("/cursor/stores/bc-e20f201b-c41b-434c-b009-5cee7acb2a5b/uploads/geomet.csv")
TELECOM = Path("/tmp/review-datasets/Dataset_01/Baseband_02/Dataset_01_LTE_2100.csv")
AGRI = Path("/tmp/review-datasets/crop_yield.csv")


def _load(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    return pd.read_csv(path)


class UniversalReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geomet = _load(STORE_GEOMET)
        cls.telecom = _load(TELECOM)
        cls.agri = _load(AGRI)
        if cls.telecom is not None and len(cls.telecom) > 20000:
            cls.telecom = cls.telecom.sample(n=20000, random_state=7)
        if cls.agri is not None and len(cls.agri) > 8000:
            cls.agri = cls.agri.sample(n=8000, random_state=7)

    def test_empty_and_error_states(self):
        empty = pd.DataFrame()
        self.assertEqual(interpret_period(empty)["error"][:6], "Upload")
        self.assertIn("error", reconcile_streams(empty))
        self.assertIn("error", dated_forecast(empty))
        self.assertIn("error", recommend_actions(empty))
        with self.assertRaises(ValueError):
            load_project({"kind": "not-a-project"})
        with self.assertRaises(ValueError):
            load_pack({"kind": "not-a-pack"})

        no_date = pd.DataFrame({"measure": [1.0, 2.0, 3.0, 4.0, 5.0] * 6, "driver": list(range(30))})
        schema = infer_schema(no_date, "generic.csv")
        self.assertEqual(schema["domain"], "general")
        forecast = dated_forecast(no_date, schema, "generic.csv")
        self.assertIn("date", forecast["error"].lower())

    def test_geomet_uses_mining_language_only_when_supported(self):
        if self.geomet is None:
            self.skipTest("geomet.csv is not available")
        schema = infer_schema(self.geomet, "geomet.csv")
        self.assertEqual(schema["domain"], "mining")
        self.assertTrue(schema["mining_supported"])
        self.assertIn("Recovery", schema["roles"]["outcome"] or "")
        recon = reconcile_streams(self.geomet, schema, "geomet.csv")
        self.assertTrue(recon["checks"])
        titles = " ".join(check["title"] for check in recon["checks"]).lower()
        self.assertTrue("stream" in titles or "blend" in titles or "share" in titles)
        interpretation = interpret_period(self.geomet, schema, "geomet.csv", frequency="Monthly", selected_period="2025-07-01")
        self.assertIn("finding", interpretation)
        self.assertTrue(interpretation["finding"])
        self.assertNotIn("error", interpretation)
        self.assertEqual(interpretation["comparison"]["period_label"], "Jun 2025")
        self.assertTrue(interpretation["comparison"]["latest_partial"])
        self.assertNotEqual(interpretation["comparison"]["change_pct"], -46.5)
        fines = recommend_actions(self.geomet, schema, "geomet.csv", change_column="Percentage_fines")
        self.assertIn("error", fines)
        self.assertIn("uncertainty", fines["error"].lower())
        self.assertIn("outside 0 to 100", fines["error"])

    def test_telecom_dataset_stays_in_telecom_language(self):
        if self.telecom is None:
            self.skipTest("telecom dataset is not available")
        schema = infer_schema(self.telecom, "Dataset_01_LTE_2100.csv")
        self.assertEqual(schema["domain"], "telecom")
        self.assertFalse(schema["mining_supported"])
        blob = json.dumps(schema).lower()
        self.assertNotIn("cil", blob)
        interpretation = interpret_period(self.telecom, schema, "lte.csv", frequency="Daily")
        self.assertNotIn("error", interpretation)
        self.assertIn("Telecom", interpretation["finding"])
        self.assertNotIn("recovery", interpretation["finding"].lower())
        monthly = interpret_period(self.telecom, schema, "lte.csv", frequency="Monthly")
        self.assertNotIn("error", monthly)
        energy = [row for row in monthly["drivers"] if "energy" in row["driver"].lower()]
        self.assertTrue(energy)
        self.assertTrue(all(abs(row["change_pct"] or 0) < 25 for row in energy))
        recon = reconcile_streams(self.telecom, schema, "lte.csv")
        self.assertNotIn("error", recon)
        forecast = dated_forecast(self.telecom, schema, "lte.csv", frequency="Daily", horizon=5)
        if "error" in forecast:
            self.assertIn("skip calendar periods", forecast["error"])
        else:
            self.assertTrue(forecast["forecast"][0]["date"])
            self.assertIsNotNone(forecast["miss_probability_pct"])
            self.assertNotEqual(forecast.get("frequency"), "Daily")
        recs = recommend_actions(self.telecom, schema, "lte.csv")
        if "error" not in recs:
            self.assertTrue(recs["inside_historical_range"])
            self.assertGreaterEqual(
                abs(recs["recommendation"]["expected_change"]),
                recs["recommendation"]["uncertainty"],
            )
            change_to = recs["recommendation"]["change_to"]
            env = recs["envelope"][recs["change_column"]]
            self.assertGreaterEqual(change_to, env["p05"] - 1e-6)
            self.assertLessEqual(change_to, env["p95"] + 1e-6)
        else:
            self.assertIn("uncertainty", recs["error"].lower())

    def test_agriculture_dataset_stays_in_agriculture_language(self):
        if self.agri is None:
            self.skipTest("agriculture dataset is not available")
        schema = infer_schema(self.agri, "crop_yield.csv")
        self.assertEqual(schema["domain"], "agriculture")
        self.assertFalse(schema["mining_supported"])
        interpretation = interpret_period(self.agri, schema, "crop_yield.csv", frequency="Monthly")
        self.assertNotIn("error", interpretation)
        self.assertIn("Agriculture", interpretation["finding"])
        self.assertNotIn("grind", interpretation["finding"].lower())
        self.assertEqual(interpretation["comparison"]["frequency"], "Yearly")
        self.assertIsNone(interpretation["comparison"]["year_ago_change_pct"])
        self.assertEqual(interpretation["comparison"]["period_label"], "2019")
        fertilizer = next(row for row in interpretation["drivers"] if row["driver"] == "fertilizer")
        year_2019 = float(self.agri.loc[self.agri["year"] == 2019, "fertilizer"].sum())
        year_2018 = float(self.agri.loc[self.agri["year"] == 2018, "fertilizer"].sum())
        self.assertAlmostEqual(fertilizer["current"], year_2019, delta=1.0)
        self.assertAlmostEqual(fertilizer["previous"], year_2018, delta=1.0)
        self.assertLess(fertilizer["current"], float(self.agri["fertilizer"].sum()) / 2)
        recon = reconcile_streams(self.agri, schema, "crop_yield.csv")
        kinds = {check["kind"] for check in recon.get("checks") or []}
        self.assertTrue(kinds)
        forecast = dated_forecast(self.agri, schema, "crop_yield.csv", frequency="Monthly", horizon=3)
        self.assertNotIn("error", forecast)
        self.assertEqual(forecast["frequency"], "Yearly")
        self.assertGreater(forecast["expected"], 50)
        recs = recommend_actions(self.agri, schema, "crop_yield.csv")
        if "error" in recs:
            self.assertIn("uncertainty", recs["error"].lower())
        else:
            self.assertGreaterEqual(abs(recs["recommendation"]["expected_change"]), recs["recommendation"]["uncertainty"])

    def test_project_pack_and_shared_review_do_not_need_a_model(self):
        source = self.geomet if self.geomet is not None else self.agri
        if source is None:
            source = pd.DataFrame({
                "Date": pd.date_range("2024-01-01", periods=40, freq="D"),
                "availability": [90 + (i % 5) for i in range(40)],
                "traffic": [10 + i * 0.2 for i in range(40)],
            })
        project = run_full_review(source.head(400), filename="review.csv", finding="Edited finding")
        self.assertFalse(project["requires_trained_model"])
        self.assertEqual(project["finding"], "Edited finding")
        text = management_pack_text(project)
        self.assertIn("does not require a trained machine-learning model", text)
        restored = load_project(json.dumps(project))
        self.assertIsNotNone(restored["_table"])
        self.assertEqual(len(restored["_table"]), min(400, len(source)))
        pack = freeze_pack(project)
        self.assertEqual(pack["pack_version"], 1)
        loaded = load_pack(json.dumps(pack))
        updated = add_review_note(loaded, "Alex", "Challenge", "Please check the missing periods.")
        self.assertEqual(updated["pack_version"], 2)
        self.assertEqual(updated["review_notes"][-1]["decision"], "Challenge")
        extra = source.tail(5).copy()
        combined = append_new_rows(source.head(20), extra, infer_schema(source, "review.csv"))
        self.assertGreater(len(combined), 20)
        self.assertEqual(len(combined), 25)

    def test_general_table_does_not_use_mining_terms(self):
        df = pd.DataFrame({
            "Date": pd.date_range("2024-01-01", periods=36, freq="MS"),
            "output": range(36),
            "input": [v + 2 for v in range(36)],
            "quality": [80 + (i % 4) for i in range(36)],
        })
        schema = infer_schema(df, "operations.csv")
        self.assertEqual(schema["domain"], "general")
        finding = interpret_period(df, schema, "operations.csv")["finding"].lower()
        for word in ("recovery", "grind", "ore", "cil", "sag"):
            self.assertNotIn(word, finding)

    def test_filename_does_not_override_column_evidence(self):
        df = pd.DataFrame({
            "Date": pd.date_range("2024-01-01", periods=12, freq="D"),
            "output": range(12),
            "input": [v + 1 for v in range(12)],
        })
        schema = infer_schema(df, "mining.csv")
        self.assertEqual(schema["domain"], "general")
        self.assertFalse(schema["mining_supported"])

    def test_pack_hash_and_append_keep_distinct_rows(self):
        df = pd.DataFrame({
            "Date": pd.date_range("2024-01-01", periods=4, freq="D"),
            "measure": [1.0, 2.0, 3.0, 4.0],
            "note": ["a", "b", "c", "d"],
        })
        project = run_full_review(df, filename="review.csv")
        pack = freeze_pack(project)
        loaded = load_pack(json.dumps(pack))
        self.assertEqual(loaded["hash"], pack["hash"])
        tampered = dict(pack)
        tampered["pack_version"] = 9
        with self.assertRaises(ValueError):
            load_pack(tampered)
        incoming = df.iloc[[0]].copy()
        incoming["note"] = "changed"
        combined = append_new_rows(df, incoming, infer_schema(df, "review.csv"))
        self.assertEqual(len(combined), 5)


if __name__ == "__main__":
    unittest.main()
