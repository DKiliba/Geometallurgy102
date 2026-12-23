"""Pre-built workflow templates."""

from __future__ import annotations

from typing import Any


WORKFLOW_TEMPLATES: dict[str, dict[str, Any]] = {
    "plant_performance": {
        "title": "Plant Performance Analysis",
        "description": "Monitor throughput, recovery, and process KPIs over time.",
        "steps": [
            "Upload plant data with datetime column",
            "Run Data Profile for quality check",
            "Apply time aggregation (Daily/Shift)",
            "Visualize recovery & throughput trends",
            "Run Process Control for drift detection",
            "Forecast next period KPIs",
        ],
        "suggested_pages": ["📤 Data Upload & Cleaning", "📊 Visualizations", "🎯 Process Control", "📈 Forecasting"],
        "target_keywords": ["recovery", "throughput", "feed", "concentrate"],
    },
    "recovery_prediction": {
        "title": "Recovery Prediction",
        "description": "Predict metallurgical recovery from feed characteristics.",
        "steps": [
            "Upload geomet/plant dataset",
            "Engineer features (grade × grind, lags)",
            "Run AutoML-lite with cross-validation",
            "Review SHAP feature importance",
            "Save experiment and deploy predictions",
        ],
        "suggested_pages": ["🔧 Feature Engineering", "🤖 ML Workbench", "🔮 Predictions"],
        "target_keywords": ["recovery"],
    },
    "ore_domaining": {
        "title": "Ore Domaining",
        "description": "Cluster multivariate ore characteristics into domains.",
        "steps": [
            "Upload drillhole/block data",
            "Select grade & alteration variables",
            "Run PCA + K-means clustering",
            "Profile domains by mean grade/recovery",
            "Export domain labels for supervised ML",
        ],
        "suggested_pages": ["🧬 Domaining & Clustering", "🤖 ML Workbench"],
        "target_keywords": ["grade", "domain", "au", "cu"],
    },
    "spatial_grade": {
        "title": "Spatial Grade Estimation",
        "description": "Combine geostatistics with ML for grade prediction.",
        "steps": [
            "Load spatial coordinates (X, Y, Z)",
            "Run variogram & kriging in GeoStrata Pro",
            "Add spatial features for ML",
            "Train model with block cross-validation",
            "Map predicted grades",
        ],
        "suggested_pages": ["🌍 Geostrata Pro", "🗺️ Spatial ML", "🤖 ML Workbench"],
        "target_keywords": ["grade", "x", "y", "z"],
    },
    "grade_tonnage": {
        "title": "Cutoff analysis",
        "description": "Cutoff and retention curves for grade, recovery, or any numeric column.",
        "steps": [
            "Upload a resource model or sample table",
            "Choose grade, recovery, or another numeric column",
            "Generate the cutoff curve",
            "Find the cutoff for the retention target",
            "Export the curve for reporting",
        ],
        "suggested_pages": ["📉 Grade-Tonnage Curves", "📋 Generate Report"],
        "target_keywords": ["grade", "tonnage", "metal"],
    },
    "mass_balance": {
        "title": "Metallurgical Accounting",
        "description": "Validate mass balance and recovery calculations.",
        "steps": [
            "Upload plant accounting data",
            "Map feed/concentrate/tail columns",
            "Run mass balance check",
            "Flag reconciliation violations",
            "Summarize by shift/day",
        ],
        "suggested_pages": ["⚖️ Mass Balance", "📈 Statistics"],
        "target_keywords": ["feed", "concentrate", "tail", "recovery"],
    },
}


def get_template(template_id: str) -> dict[str, Any] | None:
    return WORKFLOW_TEMPLATES.get(template_id)


def list_templates() -> list[dict[str, str]]:
    return [{"id": k, "title": v["title"], "description": v["description"]} for k, v in WORKFLOW_TEMPLATES.items()]
