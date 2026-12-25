"""Load tables, join them, and rerun a saved cleaning recipe."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from typing import Any

import numpy as np
import pandas as pd


RECIPE_VERSION = 1
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED = 80 * 1024 * 1024
MAX_TABLE_ROWS = 200_000
MAX_TABLE_COLS = 400
MAX_JOIN_ROWS = 250_000


def upload_bytes(uploaded_file) -> bytes:
    return uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()


def content_token(uploaded_file, extra: str = "") -> str:
    raw = upload_bytes(uploaded_file)
    digest = hashlib.sha256(raw).hexdigest()
    name = str(getattr(uploaded_file, "name", "") or "")
    return f"{name}:{len(raw)}:{digest}:{extra}"


def _check_table_shape(df: pd.DataFrame) -> pd.DataFrame:
    if df.shape[0] > MAX_TABLE_ROWS or df.shape[1] > MAX_TABLE_COLS:
        raise ValueError(
            f"Table is larger than the local limit of {MAX_TABLE_ROWS} rows and {MAX_TABLE_COLS} columns."
        )
    return df


def _guard_excel_bytes(name: str, raw: bytes) -> None:
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError(f"Upload is larger than the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB local limit.")
    if name.endswith(".xlsx"):
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as book:
                total = 0
                for info in book.infolist():
                    total += int(info.file_size)
                    if info.file_size > MAX_XLSX_UNCOMPRESSED or total > MAX_XLSX_UNCOMPRESSED:
                        raise ValueError("Workbook expands beyond the local uncompressed-size limit.")
        except zipfile.BadZipFile as exc:
            raise ValueError("The .xlsx upload is not a readable workbook.") from exc
    elif name.endswith(".xls"):
        try:
            import xlrd  # noqa: F401
        except ImportError as exc:
            raise ValueError("Reading .xls needs the xlrd package.") from exc


def read_uploaded_table(uploaded_file, sheet_name: str | int | None = 0) -> pd.DataFrame:
    """Read a CSV or Excel upload into a DataFrame."""
    name = str(getattr(uploaded_file, "name", "") or "").lower()
    raw = upload_bytes(uploaded_file)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError(f"Upload is larger than the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB local limit.")
    buffer = io.BytesIO(raw)
    if name.endswith((".xlsx", ".xls")):
        _guard_excel_bytes(name, raw)
        frame = pd.read_excel(buffer, sheet_name=0 if sheet_name is None else sheet_name)
        return _check_table_shape(frame)
    return _check_table_shape(pd.read_csv(buffer))


def excel_sheet_names(uploaded_file) -> list[str]:
    name = str(getattr(uploaded_file, "name", "") or "").lower()
    if not name.endswith((".xlsx", ".xls")):
        return []
    raw = upload_bytes(uploaded_file)
    _guard_excel_bytes(name, raw)
    book = pd.ExcelFile(io.BytesIO(raw))
    return list(book.sheet_names)


def estimate_join_rows(
    left: pd.DataFrame,
    right: pd.DataFrame,
    left_on: list[str],
    right_on: list[str],
    how: str,
) -> int:
    left_keys = left.loc[:, left_on].copy()
    right_keys = right.loc[:, right_on].copy()
    key_names = [f"k{i}" for i in range(len(left_on))]
    left_keys.columns = key_names
    right_keys.columns = key_names
    left_counts = left_keys.groupby(key_names, dropna=False).size().rename("l")
    right_counts = right_keys.groupby(key_names, dropna=False).size().rename("r")
    paired = pd.concat([left_counts, right_counts], axis=1)
    left_n = paired["l"].fillna(0)
    right_n = paired["r"].fillna(0)
    if how == "inner":
        estimate = (left_n * right_n).sum()
    elif how == "left":
        estimate = np.where(right_n > 0, left_n * right_n, left_n).sum()
    elif how == "right":
        estimate = np.where(left_n > 0, left_n * right_n, right_n).sum()
    else:
        estimate = np.where((left_n > 0) & (right_n > 0), left_n * right_n, left_n + right_n).sum()
    return int(estimate)


def join_tables(
    left: pd.DataFrame,
    right: pd.DataFrame,
    left_on: list[str],
    right_on: list[str] | None = None,
    how: str = "left",
) -> pd.DataFrame:
    """Join a second table onto the working table."""
    if how not in {"left", "inner", "right", "outer"}:
        raise ValueError("Join type must be left, inner, right, or outer")
    if not left_on:
        raise ValueError("Choose at least one join key")
    right_keys = list(right_on) if right_on else list(left_on)
    if len(left_on) != len(right_keys):
        raise ValueError("Left and right join keys must have the same length")
    missing_left = [c for c in left_on if c not in left.columns]
    missing_right = [c for c in right_keys if c not in right.columns]
    if missing_left or missing_right:
        raise ValueError(f"Missing join keys: left {missing_left}, right {missing_right}")
    estimated = estimate_join_rows(left, right, left_on, right_keys, how)
    if estimated > MAX_JOIN_ROWS:
        raise ValueError(
            f"This join would produce about {estimated:,} rows, above the local limit of {MAX_JOIN_ROWS:,}."
        )
    joined = left.merge(right, how=how, left_on=left_on, right_on=right_keys, suffixes=("", "_joined"))
    return _check_table_shape(joined)


def recipe_to_json(steps: list[dict[str, Any]]) -> str:
    payload = {"version": RECIPE_VERSION, "steps": steps}
    return json.dumps(payload, indent=2)


def recipe_from_json(text: str) -> list[dict[str, Any]]:
    payload = json.loads(text)
    if isinstance(payload, list):
        steps = payload
    else:
        steps = payload.get("steps", [])
    if not isinstance(steps, list):
        raise ValueError("Recipe steps must be a list")
    return steps


def _column_or_all(df: pd.DataFrame, column: str | None) -> list[str]:
    if not column or column == "<ALL>":
        return list(df.columns)
    if column not in df.columns:
        raise ValueError(f"Column {column} is not in the table")
    return [column]


def apply_recipe_step(
    df: pd.DataFrame,
    step: dict[str, Any],
    join_tables_by_name: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """Apply one recorded cleaning or join step."""
    op = step.get("op")
    out = df.copy()
    join_tables_by_name = join_tables_by_name or {}

    if op == "missing":
        strategy = step.get("strategy")
        column = step.get("column", "<ALL>")
        if strategy == "Drop Rows":
            return out.dropna() if column == "<ALL>" else out.dropna(subset=[column])
        if strategy == "Drop Columns":
            return out.dropna(axis=1)
        if strategy == "Fill with Mean":
            cols = out.select_dtypes(include=np.number).columns if column == "<ALL>" else [column]
            for col in cols:
                numeric = pd.to_numeric(out[col], errors="coerce")
                out[col] = numeric.fillna(numeric.mean())
            return out
        if strategy == "Fill with Median":
            cols = out.select_dtypes(include=np.number).columns if column == "<ALL>" else [column]
            for col in cols:
                numeric = pd.to_numeric(out[col], errors="coerce")
                out[col] = numeric.fillna(numeric.median())
            return out
        if strategy == "Fill with Mode":
            cols = _column_or_all(out, column)
            for col in cols:
                mode = out[col].mode(dropna=True)
                if not mode.empty:
                    out[col] = out[col].fillna(mode.iloc[0])
            return out
        if strategy == "Forward Fill":
            return out.ffill() if column == "<ALL>" else out.assign(**{column: out[column].ffill()})
        if strategy == "Backward Fill":
            return out.bfill() if column == "<ALL>" else out.assign(**{column: out[column].bfill()})
        raise ValueError(f"Unknown missing-value strategy: {strategy}")

    if op == "drop_duplicates":
        return out.drop_duplicates()

    if op == "iqr":
        column = step["column"]
        action = step.get("action")
        series = pd.to_numeric(out[column], errors="coerce")
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        if action == "Remove Outliers":
            return out[(series >= lower) & (series <= upper)].copy()
        if action == "Clip Outliers":
            out[column] = series.clip(lower, upper)
            return out
        raise ValueError(f"Unknown IQR action: {action}")

    if op == "convert":
        column = step["column"]
        target = step.get("target")
        if target == "Numeric":
            out[column] = pd.to_numeric(out[column], errors="coerce")
        elif target == "Datetime":
            out[column] = pd.to_datetime(out[column], errors="coerce")
        elif target == "Category":
            out[column] = out[column].astype("category")
        elif target == "String":
            out[column] = out[column].astype(str)
        else:
            raise ValueError(f"Unknown conversion: {target}")
        return out

    if op == "rename":
        return out.rename(columns={step["column"]: step["new_name"]})

    if op == "knn_impute":
        from modules.danalytica_methods import knn_impute_columns

        cols = [c for c in step.get("columns", []) if c != step.get("exclude_target")]
        filled = knn_impute_columns(out, cols, n_neighbors=int(step.get("n_neighbors", 5)))
        exclude = step.get("exclude_target")
        if exclude and exclude in out.columns:
            filled[exclude] = out[exclude]
        return filled

    if op == "iterative_impute":
        from modules.danalytica_methods import iterative_impute_columns

        cols = [c for c in step.get("columns", []) if c != step.get("exclude_target")]
        filled = iterative_impute_columns(out, cols, sample_rows=int(step.get("sample_rows", 400)))
        exclude = step.get("exclude_target")
        if exclude and exclude in out.columns:
            filled[exclude] = out[exclude]
        return filled

    if op == "missing_indicators":
        from modules.danalytica_methods import add_missing_indicators

        filled, _added = add_missing_indicators(out, step.get("columns", []))
        return filled

    if op == "join":
        name = step.get("join_id") or step.get("right_name")
        if not name or name not in join_tables_by_name:
            label = step.get("right_name") or name
            raise ValueError(
                f"Join step needs the second table '{label}'. Upload that file again before rerunning the recipe."
            )
        return join_tables(
            out,
            join_tables_by_name[name],
            left_on=list(step.get("left_on") or []),
            right_on=list(step.get("right_on") or step.get("left_on") or []),
            how=step.get("how", "left"),
        )

    raise ValueError(f"Unknown recipe step: {op}")


def apply_recipe(
    df: pd.DataFrame,
    steps: list[dict[str, Any]],
    join_tables_by_name: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    out = df.copy()
    for step in steps:
        out = apply_recipe_step(out, step, join_tables_by_name=join_tables_by_name)
    return out
