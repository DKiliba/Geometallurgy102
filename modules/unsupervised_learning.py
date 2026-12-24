"""Unsupervised learning: clustering, PCA, domain identification."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from sklearn.random_projection import SparseRandomProjection


def run_pca(df: pd.DataFrame, columns: list[str], n_components: int = 2) -> dict[str, Any]:
    X = df[columns].dropna()
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    n_components = min(n_components, Xs.shape[1], Xs.shape[0])
    pca = PCA(n_components=n_components)
    components = pca.fit_transform(Xs)
    return {
        "components": components.tolist(),
        "explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
        "loadings": pd.DataFrame(pca.components_.T, index=columns, columns=[f"PC{i+1}" for i in range(n_components)]),
        "index": X.index.tolist(),
    }


def run_kmeans(df: pd.DataFrame, columns: list[str], n_clusters: int = 3) -> dict[str, Any]:
    X = df[columns].dropna()
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(Xs)
    sil = float(silhouette_score(Xs, labels)) if n_clusters > 1 and len(set(labels)) > 1 else None
    profiles = X.copy()
    profiles["cluster"] = labels
    cluster_profiles = profiles.groupby("cluster")[columns].mean()
    return {
        "labels": labels.tolist(),
        "index": X.index.tolist(),
        "centers": km.cluster_centers_.tolist(),
        "silhouette": sil,
        "cluster_profiles": cluster_profiles,
        "n_clusters": n_clusters,
    }


def run_dbscan(df: pd.DataFrame, columns: list[str], eps: float = 0.5, min_samples: int = 5) -> dict[str, Any]:
    X = df[columns].dropna()
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    db = DBSCAN(eps=eps, min_samples=min_samples)
    labels = db.fit_predict(Xs)
    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    return {
        "labels": labels.tolist(),
        "index": X.index.tolist(),
        "n_clusters": n_clusters,
        "noise_points": int((labels == -1).sum()),
    }


def run_sparse_random_projection(df: pd.DataFrame, columns: list[str], n_components: int = 2) -> dict[str, Any]:
    """Reduce a wide numeric table while roughly preserving distances."""
    X = df[columns].dropna()
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    n_components = min(n_components, Xs.shape[1], Xs.shape[0])
    projector = SparseRandomProjection(n_components=n_components, random_state=42)
    components = projector.fit_transform(Xs)
    return {
        "components": components.tolist(),
        "index": X.index.tolist(),
        "n_components": int(n_components),
        "density": float(projector.density_),
    }


def assign_domains_to_dataframe(df: pd.DataFrame, labels: list, index: list) -> pd.DataFrame:
    out = df.copy()
    out["ore_domain"] = np.nan
    out.loc[index, "ore_domain"] = labels
    return out
