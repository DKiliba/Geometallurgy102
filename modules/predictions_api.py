"""Helpers for Flask prediction and experiment API routes."""

from __future__ import annotations

import os
from typing import Any

import pandas as pd

from modules.experiment_tracking import ExperimentTracker


def list_saved_experiments() -> list[dict[str, Any]]:
    tracker = ExperimentTracker()
    df = tracker.list_experiments()
    if df.empty:
        return []
    return df.to_dict(orient="records")


def predict_with_experiment(exp_id: str, input_values: dict[str, Any]) -> dict[str, Any]:
    tracker = ExperimentTracker()
    model = tracker.load_model(exp_id)
    meta_path = os.path.join(tracker.storage_dir, f"{exp_id}.json")
    import json
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    features = meta.get("features", list(input_values.keys()))
    row = {f: input_values.get(f) for f in features}
    X = pd.DataFrame([row])
    pred = model.predict(X)
    result = {"prediction": float(pred[0]) if hasattr(pred[0], "__float__") else pred[0], "experiment_id": exp_id, "features_used": features}

    if hasattr(model, "predict_proba"):
        try:
            proba = model.predict_proba(X)[0]
            result["probabilities"] = [float(p) for p in proba]
        except Exception:
            pass
    return result
