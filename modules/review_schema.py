"""Infer domain, column roles, and display language from an uploaded table.

Mining words are used only when the columns support them. Other files get
telecom, agriculture, or general operating language instead.
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from ui.general_dashboard_data import default_aggregation, inspect_columns, numeric, parse_dates, tokens


def default_aggregation_safe(name: str) -> str:
    try:
        return default_aggregation(name)
    except Exception:
        return "Mean"


DOMAIN_WORDS = {
    "mining": {
        "ore", "ore1", "ore2", "ore3", "ore4", "mining", "mine", "mined", "gold",
        "copper", "crushed", "milled", "tonnes", "tons", "tones", "tph", "sag",
        "cil", "recovery", "tailings", "concentrate", "grind", "cyclone", "blend",
        "geomet", "mill", "crusher",
    },
    "telecom": {
        "cell", "site", "sector", "rrc", "ran", "lte", "nr", "5g", "4g", "3g",
        "2g", "telecom", "traffic", "throughput", "drop", "handover", "cqi",
        "rb", "subscriber", "subscribers", "call", "calls", "latency", "mbps",
        "radio", "baseband", "carrier", "availability", "congestion", "enodeb",
        "gnodeb", "prb", "rsrp", "rsrq",
    },
    "agriculture": {
        "crop", "crops", "yield", "farm", "farms", "harvest", "rainfall",
        "fertilizer", "fertiliser", "pesticide", "irrigation", "soil", "ndvi",
        "hectare", "hectares", "acre", "acres", "planting", "season", "agri",
        "agriculture", "precipitation", "moisture",
    },
}

ROLE_HINTS = {
    "outcome": {
        "recovery", "yield", "availability", "quality", "success", "efficiency",
        "output", "production", "attainment", "service",
    },
    "adverse": {
        "drop", "dropped", "failure", "latency", "loss", "defect", "defects",
        "downtime", "unavail", "unavailable", "congestion", "error", "errors",
        "jitter", "delay",
    },
    "volume": {
        "tonnes", "tons", "tones", "tonnage", "volume", "traffic", "production",
        "throughput", "feed", "crushed", "milled", "output", "attempts", "users",
        "area", "quantity", "usage",
    },
    "rate": {
        "tph", "rate", "throughput", "speed", "mbps", "utilization", "utilisation",
    },
    "quality": {
        "fines", "grind", "microns", "moisture", "cqi", "rsrp", "rsrq", "ndvi",
        "ph", "grade", "size",
    },
    "energy": {"power", "energy", "kwh", "mwh", "fuel", "consumption"},
    "mix": {"share", "blend", "ore1", "ore2", "ore3", "ore4", "mix", "percent", "percentage"},
    "inbound": {"feed", "input", "inbound", "received", "planted", "attempts", "inflow"},
    "outbound": {
        "product", "concentrate", "tail", "output", "outbound", "delivered",
        "harvest", "harvested", "completed", "cv14", "outflow",
    },
}

STREAM_CHAINS = {
    "mining": [
        ("feed", {"feed", "blend"}),
        ("crushed", {"crush", "crushed", "crusher"}),
        ("milled", {"mill", "milled"}),
        ("product", {"cv14", "product", "concentrate", "output"}),
        ("tail", {"tail", "tailings", "tails"}),
    ],
    "telecom": [
        ("attempts", {"attempts", "offered", "demand"}),
        ("connected", {"connected", "completed", "success", "carried"}),
        ("dropped", {"drop", "dropped", "failed", "failure"}),
        ("traffic", {"traffic", "volume", "usage"}),
    ],
    "agriculture": [
        ("planted", {"planted", "sown", "area"}),
        ("harvested", {"harvest", "harvested"}),
        ("production", {"production", "yield", "output"}),
    ],
    "general": [
        ("in", {"input", "inbound", "received", "inflow", "feed"}),
        ("processed", {"processed", "treated", "handled"}),
        ("out", {"output", "outbound", "delivered", "outflow", "product"}),
    ],
}

VOCAB = {
    "mining": {
        "domain_label": "Mining and processing",
        "outcome": "recovery",
        "volume": "tonnes",
        "rate": "throughput",
        "mix": "blend",
        "quality": "grind",
        "energy": "power",
        "period": "operating period",
        "site": "plant",
    },
    "telecom": {
        "domain_label": "Telecom network",
        "outcome": "service quality",
        "volume": "traffic",
        "rate": "throughput",
        "mix": "traffic mix",
        "quality": "radio quality",
        "energy": "energy",
        "period": "reporting period",
        "site": "network",
    },
    "agriculture": {
        "domain_label": "Agriculture",
        "outcome": "yield",
        "volume": "production",
        "rate": "application rate",
        "mix": "crop mix",
        "quality": "growing conditions",
        "energy": "input use",
        "period": "season or period",
        "site": "farm",
    },
    "general": {
        "domain_label": "Uploaded operations",
        "outcome": "primary measure",
        "volume": "volume",
        "rate": "rate",
        "mix": "mix",
        "quality": "quality",
        "energy": "resource use",
        "period": "reporting period",
        "site": "operation",
    },
}


def _column_tokens(name: str) -> set[str]:
    return set(tokens(name))


def _score_domain(names: list[str], filename: str | None = None) -> tuple[str, dict[str, int]]:
    scores = {domain: 0 for domain in DOMAIN_WORDS}
    blob = list(names)
    if filename:
        blob.append(re.sub(r"[_\-.]+", " ", str(filename)))
    for name in blob:
        found = _column_tokens(name)
        for domain, words in DOMAIN_WORDS.items():
            scores[domain] += len(found & words)
    domain = max(scores, key=lambda d: (scores[d], d == "general"))
    if scores[domain] <= 0:
        return "general", scores
    return domain, scores


def _first_match(columns: list[str], hints: set[str], used: set[str] | None = None) -> str | None:
    used = used or set()
    ranked = []
    for col in columns:
        if col in used:
            continue
        found = _column_tokens(col)
        hit = len(found & hints)
        if hit:
            ranked.append((hit, -len(col), col))
    if not ranked:
        return None
    ranked.sort(reverse=True)
    return ranked[0][2]


def _all_matches(columns: list[str], hints: set[str]) -> list[str]:
    matched = []
    for col in columns:
        if _column_tokens(col) & hints:
            matched.append(col)
    return matched


def _looks_like_share(name: str, series: pd.Series) -> bool:
    found = _column_tokens(name)
    if found & {"ore1", "ore2", "ore3", "ore4", "share"}:
        return True
    if not (found & {"percent", "percentage", "%"} or str(name).strip().endswith("%")):
        return False
    values = numeric(series).dropna()
    if values.empty:
        return False
    return bool(values.between(-1, 101).mean() > 0.8)


def infer_schema(df: pd.DataFrame, filename: str | None = None) -> dict[str, Any]:
    """Return domain, roles, and wording inferred from the uploaded columns."""
    if df is None or df.empty:
        return {
            "domain": "general",
            "domain_label": VOCAB["general"]["domain_label"],
            "vocab": dict(VOCAB["general"]),
            "roles": {},
            "date": None,
            "numeric": [],
            "categories": [],
            "mining_supported": False,
        }

    info = inspect_columns(df)
    date = info.get("default_date")
    if date is None:
        year_cols = [c for c in df.columns if _column_tokens(str(c)) & {"year"}]
        if year_cols:
            date = year_cols[0]

    id_tokens = {"id", "uuid", "index", "sector", "site", "cell", "farm", "row"}
    numbers = []
    categories = [c for c in info.get("categories", []) if c != date]
    for col in info.get("numbers", []):
        if col == date:
            continue
        found = _column_tokens(str(col))
        if found & id_tokens and not (found & {"users", "volume", "recovery", "yield", "traffic"}):
            categories.append(col)
            continue
        numbers.append(col)
    names = [str(c) for c in df.columns]
    domain, scores = _score_domain(names, filename)
    vocab = dict(VOCAB[domain])
    used: set[str] = set()

    adverse = _first_match(numbers, ROLE_HINTS["adverse"], used)
    outcome = _first_match(numbers, ROLE_HINTS["outcome"], used)
    if domain == "mining":
        outcome = _first_match(numbers, {"recovery"}, used) or outcome
    elif domain == "agriculture":
        outcome = _first_match(numbers, {"yield"}, used) or outcome
    elif domain == "telecom":
        outcome = (
            adverse
            or _first_match(numbers, {"availability", "utilization", "utilisation", "throughput", "success"}, used)
            or outcome
        )
    if outcome is None:
        outcome = adverse or (numbers[0] if numbers else None)
    if outcome:
        used.add(outcome)

    volume = _first_match(numbers, ROLE_HINTS["volume"], used)
    rate = _first_match(numbers, ROLE_HINTS["rate"], used)
    quality = _first_match(numbers, ROLE_HINTS["quality"], used)
    energy = _first_match(numbers, ROLE_HINTS["energy"], used)

    mix = []
    for col in numbers:
        if col in {outcome, volume, rate, quality, energy}:
            continue
        found = _column_tokens(col)
        if found & {"ore1", "ore2", "ore3", "ore4", "share"} or _looks_like_share(col, df[col]):
            mix.append(col)

    streams = []
    chain = STREAM_CHAINS.get(domain, STREAM_CHAINS["general"])
    volume_tokens = ROLE_HINTS["volume"] | {"dl", "ul", "tonnes", "tons", "tones"}
    stream_pool = [
        c for c in numbers
        if c not in {rate} and "tph" not in _column_tokens(c)
        and (_column_tokens(c) & volume_tokens or default_aggregation_safe(c) == "Sum")
        and not (_column_tokens(c) & {"density", "power", "grade", "recovery", "yield"})
    ]
    for label, hints in chain:
        for col in stream_pool:
            if col not in streams and (_column_tokens(col) & hints):
                streams.append(col)

    if len(streams) < 2:
        generic = []
        for label, hints in STREAM_CHAINS["general"]:
            match = _first_match(numbers, hints)
            if match and match not in generic:
                generic.append(match)
        if len(generic) >= 2:
            streams = generic

    grades = {}
    if domain == "mining" or scores.get("mining", 0) > 0:
        grades = {
            "feed": _first_match(numbers, {"feed", "head"}) if any("grade" in _column_tokens(c) or "grade" in str(c).lower() for c in numbers) else None,
            "concentrate": _first_match(numbers, {"concentrate", "conc", "product"}),
            "tail": _first_match(numbers, {"tail", "tails", "tailings"}),
        }
        grade_cols = [c for c in numbers if "grade" in str(c).lower() or "assay" in str(c).lower()]
        if grade_cols:
            grades = {
                "feed": _first_match(grade_cols, {"feed", "head", "ore"}) or (grade_cols[0] if grade_cols else None),
                "concentrate": _first_match(grade_cols, {"concentrate", "conc", "product"}),
                "tail": _first_match(grade_cols, {"tail", "tails", "tailings"}),
            }
        grades = {k: v for k, v in grades.items() if v}

    drivers = []
    for col in [volume, rate, quality, energy, *mix]:
        if col and col != outcome and col not in drivers:
            drivers.append(col)
    for col in numbers:
        if col not in drivers and col != outcome and col not in streams:
            if len(drivers) >= 8:
                break
            drivers.append(col)

    lower_better = bool(outcome and (_column_tokens(outcome) & ROLE_HINTS["adverse"]))
    mining_supported = domain == "mining" and scores.get("mining", 0) > 0

    return {
        "domain": domain,
        "domain_label": vocab["domain_label"],
        "domain_scores": scores,
        "vocab": vocab,
        "date": date,
        "numeric": numbers,
        "categories": categories,
        "mining_supported": mining_supported,
        "roles": {
            "outcome": outcome,
            "volume": volume,
            "rate": rate,
            "quality": quality,
            "energy": energy,
            "mix": mix,
            "streams": streams,
            "drivers": drivers[:8],
            "grades": grades,
            "adverse": bool(lower_better),
            "inbound": _first_match(
                [c for c in numbers if not (_column_tokens(c) & {"density", "power", "grade", "pressure"})],
                ROLE_HINTS["inbound"],
            ),
            "outbound": _first_match(
                [c for c in numbers if not (_column_tokens(c) & {"density", "power", "grade", "pressure"})],
                ROLE_HINTS["outbound"],
            ),
        },
    }


def display_name(schema: dict, role: str, fallback: str | None = None) -> str:
    roles = schema.get("roles") or {}
    column = roles.get(role)
    if isinstance(column, str) and column:
        return column
    vocab = schema.get("vocab") or VOCAB["general"]
    return fallback or vocab.get(role, role)


def year_as_dates(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    if values.dropna().between(1900, 2100).mean() < 0.8:
        return parse_dates(series)
    years = values.round().astype("Int64")
    return pd.to_datetime(years.astype(str) + "-01-01", errors="coerce")


def schema_dates(df: pd.DataFrame, schema: dict) -> pd.Series | None:
    date = schema.get("date")
    if not date or date not in df.columns:
        return None
    if _column_tokens(str(date)) & {"year"} and not pd.api.types.is_datetime64_any_dtype(df[date]):
        parsed = year_as_dates(df[date])
        if parsed.notna().any():
            return parsed
    return parse_dates(df[date])
