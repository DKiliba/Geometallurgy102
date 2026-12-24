"""Experiment tracking and model persistence."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
from datetime import datetime
from typing import Any

import pandas as pd


class ExperimentTracker:
    """Save, list, and compare ML experiments."""

    def __init__(self, storage_dir: str | None = None):
        base = storage_dir or os.path.join(os.path.dirname(os.path.dirname(__file__)), "experiments")
        os.makedirs(base, exist_ok=True)
        self.storage_dir = base
        self.index_path = os.path.join(base, "index.json")

    def _load_index(self) -> list[dict]:
        if os.path.exists(self.index_path):
            with open(self.index_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def _save_index(self, index: list[dict]) -> None:
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2, default=str)

    @staticmethod
    def data_hash(df: pd.DataFrame) -> str:
        return hashlib.md5(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()[:12]

    def save_experiment(
        self,
        name: str,
        metrics: dict[str, Any],
        features: list[str],
        target: str,
        task: str,
        model=None,
        notes: str = "",
        df: pd.DataFrame | None = None,
    ) -> str:
        exp_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        record = {
            "id": exp_id,
            "name": name,
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
            "features": features,
            "target": target,
            "task": task,
            "notes": notes,
            "data_hash": self.data_hash(df) if df is not None else None,
        }

        if model is not None:
            model_path = os.path.join(self.storage_dir, f"{exp_id}_model.pkl")
            with open(model_path, "wb") as f:
                pickle.dump(model, f)
            record["model_path"] = model_path

        if df is not None:
            snapshot_path = os.path.join(self.storage_dir, f"{exp_id}_dataset.csv")
            df.to_csv(snapshot_path, index=False)
            record["dataset_snapshot"] = snapshot_path

        meta_path = os.path.join(self.storage_dir, f"{exp_id}.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, default=str)

        index = self._load_index()
        index.insert(0, {k: v for k, v in record.items() if k != "model_path"})
        self._save_index(index)
        return exp_id

    def list_experiments(self) -> pd.DataFrame:
        index = self._load_index()
        if not index:
            return pd.DataFrame()
        return pd.DataFrame(index)

    def load_model(self, exp_id: str):
        path = os.path.join(self.storage_dir, f"{exp_id}_model.pkl")
        if not os.path.exists(path):
            raise FileNotFoundError(f"No model for experiment {exp_id}")
        with open(path, "rb") as f:
            return pickle.load(f)

    def compare_experiments(self, exp_ids: list[str]) -> pd.DataFrame:
        rows = []
        for exp_id in exp_ids:
            meta_path = os.path.join(self.storage_dir, f"{exp_id}.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as f:
                    rows.append(json.load(f))
        return pd.DataFrame(rows)
