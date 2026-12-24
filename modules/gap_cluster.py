"""Clustering, projection, and reconstruction tools for Domaining."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import KernelPCA, PCA
from sklearn.manifold import TSNE
from sklearn.mixture import GaussianMixture
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN


def _scaled(df: pd.DataFrame, columns: list[str]):
    X = df[columns].dropna()
    scaler = StandardScaler()
    return X, scaler.fit_transform(X)


def run_gmm(df: pd.DataFrame, columns: list[str], n_components: int = 3) -> dict[str, Any]:
    X, Xs = _scaled(df, columns)
    model = GaussianMixture(n_components=n_components, random_state=42)
    labels = model.fit_predict(Xs)
    proba = model.predict_proba(Xs)
    return {"labels": labels.tolist(), "index": X.index.tolist(), "max_probability": proba.max(axis=1).tolist()}


def run_agglomerative(df: pd.DataFrame, columns: list[str], n_clusters: int = 3, linkage: str = "ward") -> dict[str, Any]:
    X, Xs = _scaled(df, columns)
    model = AgglomerativeClustering(n_clusters=n_clusters, linkage=linkage)
    labels = model.fit_predict(Xs)
    return {"labels": labels.tolist(), "index": X.index.tolist(), "n_clusters": n_clusters, "linkage": linkage}


def run_breathing_kmeans(df: pd.DataFrame, columns: list[str], n_clusters: int = 3, breaths: int = 4) -> dict[str, Any]:
    """Alternate a split and a merge so clusters can leave a poor random start."""
    X, Xs = _scaled(df, columns)
    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=5)
    labels = model.fit_predict(Xs)
    centers = model.cluster_centers_
    for _ in range(breaths):
        # Split the widest cluster, then merge the closest pair back to k.
        spreads = []
        for k in range(n_clusters):
            members = Xs[labels == k]
            spreads.append(float(np.mean(np.linalg.norm(members - centers[k], axis=1))) if len(members) else 0.0)
        widest = int(np.argmax(spreads))
        members_idx = np.where(labels == widest)[0]
        if len(members_idx) >= 4:
            sub = KMeans(n_clusters=2, random_state=42, n_init=3).fit(Xs[members_idx])
            labels = labels.copy()
            labels[members_idx] = np.where(sub.labels_ == 0, widest, n_clusters)
            centers = np.vstack([centers, sub.cluster_centers_[1]])
            # merge closest centers
            best = None
            for i in range(len(centers)):
                for j in range(i + 1, len(centers)):
                    dist = float(np.linalg.norm(centers[i] - centers[j]))
                    if best is None or dist < best[0]:
                        best = (dist, i, j)
            _, i, j = best
            labels[labels == j] = i
            labels[labels == n_clusters] = j if j != n_clusters else i
            # compact labels to 0..k-1
            mapping = {old: new for new, old in enumerate(sorted(set(labels.tolist())))}
            labels = np.array([mapping[v] for v in labels])
            centers = np.vstack([Xs[labels == k].mean(axis=0) for k in range(len(mapping))])
            n_now = len(mapping)
            if n_now != n_clusters:
                model = KMeans(n_clusters=n_clusters, random_state=42, n_init=3)
                labels = model.fit_predict(Xs)
                centers = model.cluster_centers_
    return {"labels": labels.tolist(), "index": X.index.tolist(), "n_clusters": n_clusters}


def run_kernel_pca(df: pd.DataFrame, columns: list[str], n_components: int = 2, kernel: str = "rbf") -> dict[str, Any]:
    X, Xs = _scaled(df, columns)
    model = KernelPCA(n_components=n_components, kernel=kernel, random_state=42)
    components = model.fit_transform(Xs)
    return {"components": components.tolist(), "index": X.index.tolist()}


def run_tsne(df: pd.DataFrame, columns: list[str], perplexity: float = 30.0, early_exaggeration: float = 12.0) -> dict[str, Any]:
    X, Xs = _scaled(df, columns)
    perplexity = min(perplexity, max(5.0, len(X) - 1))
    model = TSNE(n_components=2, perplexity=perplexity, early_exaggeration=early_exaggeration, random_state=42, init="pca")
    components = model.fit_transform(Xs)
    return {"components": components.tolist(), "index": X.index.tolist()}


def run_umap_view(df: pd.DataFrame, columns: list[str]) -> dict[str, Any]:
    """UMAP when installed; otherwise a neighbor embedding with the same warning."""
    X, Xs = _scaled(df, columns)
    try:
        import umap
        reducer = umap.UMAP(n_components=2, random_state=42)
        components = reducer.fit_transform(Xs)
        method = "UMAP"
    except Exception:
        from sklearn.manifold import SpectralEmbedding
        components = SpectralEmbedding(n_components=2, random_state=42).fit_transform(Xs)
        method = "neighbor embedding (UMAP package not installed)"
    return {"components": components.tolist(), "index": X.index.tolist(), "method": method}


def autoencoder_reconstruction(df: pd.DataFrame, columns: list[str], hidden: int = 4) -> dict[str, Any]:
    X, Xs = _scaled(df, columns)
    hidden = min(hidden, max(1, Xs.shape[1] - 1))
    model = MLPRegressor(hidden_layer_sizes=(hidden,), max_iter=500, random_state=42)
    model.fit(Xs, Xs)
    recon = model.predict(Xs)
    error = np.mean((Xs - recon) ** 2, axis=1)
    cutoff = float(np.quantile(error, 0.95))
    return {
        "index": X.index.tolist(),
        "reconstruction_error": error.tolist(),
        "anomaly": (error > cutoff).tolist(),
        "cutoff": cutoff,
        "mean_error": float(error.mean()),
    }


def run_dbscan_pp(df: pd.DataFrame, columns: list[str], eps: float = 0.8, min_samples: int = 5, sample_fraction: float = 0.4) -> dict[str, Any]:
    """Cluster a sample with DBSCAN, then assign remaining rows to nearby cores."""
    X, Xs = _scaled(df, columns)
    rng = np.random.default_rng(42)
    n_sample = max(min_samples + 1, int(len(Xs) * sample_fraction))
    sample_idx = rng.choice(len(Xs), size=min(n_sample, len(Xs)), replace=False)
    db = DBSCAN(eps=eps, min_samples=min_samples)
    sample_labels = db.fit_predict(Xs[sample_idx])
    labels = np.full(len(Xs), -1)
    labels[sample_idx] = sample_labels
    core_mask = sample_labels >= 0
    if core_mask.any():
        cores = Xs[sample_idx][core_mask]
        core_labels = sample_labels[core_mask]
        for i in range(len(Xs)):
            if labels[i] >= 0:
                continue
            dist = np.linalg.norm(cores - Xs[i], axis=1)
            nearest = int(np.argmin(dist))
            if dist[nearest] <= eps:
                labels[i] = core_labels[nearest]
    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    return {
        "labels": labels.tolist(),
        "index": X.index.tolist(),
        "n_clusters": int(n_clusters),
        "noise_points": int((labels == -1).sum()),
        "sampled_rows": int(len(sample_idx)),
    }
