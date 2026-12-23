"""
Professional Kriging Implementation with Cholesky/SVD Fallback
============================================================

This module provides professional-grade kriging algorithms with:
- Proper matrix conditioning checks
- Cholesky decomposition (primary solver)
- SVD fallback for near-singular matrices
- Regularization for ill-conditioned systems
- Professional variance calculation

Author: Geostrata Pro Team
"""

import numpy as np
from numpy.linalg import cond
from scipy.linalg import cholesky, solve, LinAlgError, svd
from scipy.linalg import pinv
import warnings


def compute_covariance(h, variogram_model):
    """
    Compute covariance from variogram model.
    
    Covariance: C(h) = Sill - γ(h)
    
    Parameters:
    -----------
    h : float or array
        Lag distance(s)
    variogram_model : dict
        Variogram parameters: {'nugget', 'sill', 'range', 'type'}
    
    Returns:
    --------
    covariance : float or array
        Covariance value(s)
    """
    nugget = variogram_model.get('nugget', 0.0)
    sill = variogram_model.get('sill', 1.0)
    v_range = variogram_model.get('range', 1.0)
    model_type = variogram_model.get('type', 'Spherical')
    
    # Compute variogram
    if model_type == "Spherical":
        if v_range <= 0:
            gamma = np.full_like(h, sill)
        else:
            gamma = nugget + (sill - nugget) * np.where(
                h < v_range,
                1.5 * (h / v_range) - 0.5 * (h / v_range)**3,
                1.0
            )
    elif model_type == "Exponential":
        if v_range <= 0:
            gamma = np.full_like(h, sill)
        else:
            gamma = nugget + (sill - nugget) * (1 - np.exp(-3 * h / v_range))
    elif model_type == "Gaussian":
        if v_range <= 0:
            gamma = np.full_like(h, sill)
        else:
            gamma = nugget + (sill - nugget) * (1 - np.exp(-3 * (h**2) / (v_range**2)))
    elif model_type == "Linear":
        if v_range <= 0:
            gamma = np.full_like(h, sill)
        else:
            gamma = nugget + (sill - nugget) * np.where(h < v_range, h / v_range, 1.0)
    else:
        # Default: use sill as constant
        gamma = np.full_like(h, sill)
    
    # Covariance = Sill - Variogram.
    # A point coincides with itself: γ(0) = 0, so C(0) is the full sill.
    # The nugget is the jump just off the sample, not the variance of the sample.
    covariance = sill - gamma
    distance = np.asarray(h, dtype=float)
    covariance = np.where(distance == 0, sill, covariance)
    if distance.ndim == 0:
        return float(covariance)
    return covariance


def build_kriging_matrix(coords, variogram_model, regularize=False, regularization_factor=1e-6):
    """
    Build the kriging covariance matrix K.
    
    K[i, j] = C(h_ij) where h_ij is the distance between data points i and j.
    
    Parameters:
    -----------
    coords : dict
        Dictionary with 'x' and 'y' arrays of data point coordinates
    variogram_model : dict
        Variogram parameters
    regularize : bool
        Whether to add regularization (for ill-conditioned matrices)
    regularization_factor : float
        Factor for regularization (nugget * regularization_factor)
    
    Returns:
    --------
    K : ndarray
        Covariance matrix (n×n) where n is number of data points
    condition_number : float
        Condition number of the matrix
    """
    n = len(coords['x'])
    K = np.zeros((n, n))
    
    # Compute distances and covariances
    for i in range(n):
        for j in range(i, n):
            h = np.sqrt((coords['x'][i] - coords['x'][j])**2 + (coords['y'][i] - coords['y'][j])**2)
            cov = compute_covariance(h, variogram_model)
            K[i, j] = cov
            if i != j:
                K[j, i] = cov  # Symmetric matrix
    
    # Add regularization if needed
    if regularize:
        nugget = variogram_model.get('nugget', 0.0)
        regularization = nugget * regularization_factor if nugget > 0 else regularization_factor
        K += np.eye(n) * regularization
    
    # Compute condition number
    condition_number = cond(K)
    
    return K, condition_number


def build_kriging_vector(coords, target_point, variogram_model):
    """
    Build the kriging vector k.
    
    k[i] = C(h_i0) where h_i0 is the distance from data point i to target point.
    
    Parameters:
    -----------
    coords : dict
        Dictionary with 'x' and 'y' arrays of data point coordinates
    target_point : tuple or array
        (x, y) coordinates of target point
    variogram_model : dict
        Variogram parameters
    
    Returns:
    --------
    k : ndarray
        Covariance vector (n×1) where n is number of data points
    """
    n = len(coords['x'])
    k = np.zeros(n)
    
    target_x, target_y = target_point[0], target_point[1]
    
    # Compute distances and covariances
    for i in range(n):
        h = np.sqrt((coords['x'][i] - target_x)**2 + (coords['y'][i] - target_y)**2)
        k[i] = compute_covariance(h, variogram_model)
    
    return k


def solve_kriging_system(K, k, method='auto', condition_threshold=1e12):
    """
    Solve the kriging system K·w = k using professional methods.
    
    Methods:
    - 'cholesky': Use Cholesky decomposition (fastest, requires positive definite)
    - 'svd': Use Singular Value Decomposition (robust, handles singular matrices)
    - 'auto': Try Cholesky first, fallback to SVD if needed
    
    Parameters:
    -----------
    K : ndarray
        Covariance matrix (n×n)
    k : ndarray
        Covariance vector (n×1)
    method : str
        Solution method: 'auto', 'cholesky', 'svd'
    condition_threshold : float
        Maximum condition number before regularization warning
    
    Returns:
    --------
    w : ndarray
        Kriging weights (n×1)
    method_used : str
        Method actually used ('cholesky' or 'svd')
    condition_number : float
        Condition number of K
    """
    condition_number = cond(K)
    
    # Check condition number
    if condition_number > condition_threshold:
        warnings.warn(
            f"Matrix condition number ({condition_number:.2e}) exceeds threshold ({condition_threshold:.2e}). "
            "Results may be unreliable. Consider regularization.",
            UserWarning
        )
    
    # Auto method: try Cholesky first
    if method == 'auto':
        try:
            # Cholesky decomposition (faster, more stable)
            L = cholesky(K, lower=True)
            # Solve L·y = k
            y = solve(L, k, lower=True)
            # Solve L^T·w = y
            w = solve(L.T, y, lower=False)
            method_used = 'cholesky'
            return w, method_used, condition_number
        except LinAlgError:
            # Fallback to SVD if Cholesky fails (non-positive definite)
            method = 'svd'
    
    # SVD method (robust for near-singular matrices)
    if method == 'svd':
        U, s, Vt = svd(K, full_matrices=False)
        # Handle near-zero singular values
        s_inv = np.where(s > 1e-10, 1.0 / s, 0.0)
        # Solve w = V · Σ^{-1} · U^T · k. Keep k one-dimensional so the
        # singular-value scaling does not broadcast into a matrix.
        k_vec = np.asarray(k, dtype=float).reshape(-1)
        w = (Vt.T @ (s_inv * (U.T @ k_vec))).reshape(-1)
        method_used = 'svd'
        return w, method_used, condition_number
    
    # Cholesky method (explicit)
    if method == 'cholesky':
        try:
            L = cholesky(K, lower=True)
            y = solve(L, k, lower=True)
            w = solve(L.T, y, lower=False)
            method_used = 'cholesky'
            return w, method_used, condition_number
        except LinAlgError as e:
            raise LinAlgError(
                f"Cholesky decomposition failed. Matrix may not be positive definite. "
                f"Try method='svd' or add regularization. Original error: {str(e)}"
            )
    
    raise ValueError(f"Unknown method: {method}. Use 'auto', 'cholesky', or 'svd'.")


def ordinary_kriging(coords, values, target_point, variogram_model, 
                     method='auto', regularize_if_needed=True, 
                     regularization_threshold=1e12):
    """
    Perform Ordinary Kriging with professional matrix solution.
    
    Ordinary Kriging: Assumes unknown stationary mean.
    System: K·w = k, with constraint Σw = 1
    
    Parameters:
    -----------
    coords : dict
        Dictionary with 'x' and 'y' arrays of data point coordinates
    values : array
        Data values at sample locations
    target_point : tuple or array
        (x, y) coordinates of target point
    variogram_model : dict
        Variogram parameters: {'nugget', 'sill', 'range', 'type'}
    method : str
        Matrix solution method: 'auto', 'cholesky', 'svd'
    regularize_if_needed : bool
        Automatically regularize if condition number is too high
    regularization_threshold : float
        Condition number threshold for automatic regularization
    
    Returns:
    --------
    prediction : float
        Kriged value at target point
    variance : float
        Kriging variance (prediction uncertainty)
    weights : ndarray
        Kriging weights
    diagnostics : dict
        Diagnostic information (condition number, method used, etc.)
    """
    n = len(values)
    
    # Build covariance matrix K
    condition_number_initial = None
    if regularize_if_needed:
        K, condition_number_initial = build_kriging_matrix(coords, variogram_model, regularize=False)
        if condition_number_initial > regularization_threshold:
            # Add regularization
            K, _ = build_kriging_matrix(coords, variogram_model, regularize=True, 
                                       regularization_factor=1e-6)
    else:
        K, condition_number_initial = build_kriging_matrix(coords, variogram_model, regularize=False)
    
    # Build kriging vector k
    k = build_kriging_vector(coords, target_point, variogram_model)
    
    # For Ordinary Kriging, add constraint Σw = 1
    # Extended system: [K  1] [w]   [k]
    #                  [1  0] [μ] = [1]
    # where μ is the Lagrange multiplier
    
    K_extended = np.zeros((n + 1, n + 1))
    K_extended[:n, :n] = K
    K_extended[:n, n] = 1.0  # Constraint column
    K_extended[n, :n] = 1.0  # Constraint row
    K_extended[n, n] = 0.0   # Lagrange multiplier coefficient
    
    k_extended = np.zeros(n + 1)
    k_extended[:n] = k
    k_extended[n] = 1.0  # Constraint value
    
    # Solve extended system
    try:
        w_extended, method_used, condition_number = solve_kriging_system(
            K_extended, k_extended, method=method
        )
        weights = np.asarray(w_extended[:n], dtype=float).reshape(-1)
        lagrange_multiplier = float(np.asarray(w_extended[n]).reshape(-1)[0])
    except LinAlgError:
        # Fallback: use SVD if Cholesky fails
        w_extended, method_used, condition_number = solve_kriging_system(
            K_extended, k_extended, method='svd'
        )
        weights = np.asarray(w_extended[:n], dtype=float).reshape(-1)
        lagrange_multiplier = float(np.asarray(w_extended[n]).reshape(-1)[0])
    
    # Prediction
    prediction = np.sum(weights * values)
    
    # Kriging variance: σ² = C(0) - Σ w_i C(h_i) - μ, with C(0) = sill.
    sill = float(variogram_model.get('sill', 1.0))
    variance = sill - np.sum(weights * k) - lagrange_multiplier
    
    # Ensure variance is non-negative
    variance = max(0.0, variance)
    
    # Diagnostics
    diagnostics = {
        'method_used': method_used,
        'condition_number': condition_number,
        'condition_number_initial': condition_number_initial,
        'lagrange_multiplier': lagrange_multiplier,
        'sum_of_weights': np.sum(weights),
        'regularized': regularize_if_needed and (condition_number_initial > regularization_threshold) if condition_number_initial else False
    }
    
    return prediction, variance, weights, diagnostics


def simple_kriging(coords, values, target_point, variogram_model, mean_value,
                   method='auto', regularize_if_needed=True, 
                   regularization_threshold=1e12):
    """
    Perform Simple Kriging with professional matrix solution.
    
    Simple Kriging: Assumes known stationary mean.
    System: K·w = k (no constraint needed)
    
    Parameters:
    -----------
    coords : dict
        Dictionary with 'x' and 'y' arrays of data point coordinates
    values : array
        Data values at sample locations
    target_point : tuple or array
        (x, y) coordinates of target point
    variogram_model : dict
        Variogram parameters: {'nugget', 'sill', 'range', 'type'}
    mean_value : float
        Known mean value (stationary mean)
    method : str
        Matrix solution method: 'auto', 'cholesky', 'svd'
    regularize_if_needed : bool
        Automatically regularize if condition number is too high
    regularization_threshold : float
        Condition number threshold for automatic regularization
    
    Returns:
    --------
    prediction : float
        Kriged value at target point
    variance : float
        Kriging variance (prediction uncertainty)
    weights : ndarray
        Kriging weights
    diagnostics : dict
        Diagnostic information
    """
    n = len(values)
    
    # Build covariance matrix K
    if regularize_if_needed:
        K, condition_number_initial = build_kriging_matrix(coords, variogram_model, regularize=False)
        if condition_number_initial > regularization_threshold:
            K, _ = build_kriging_matrix(coords, variogram_model, regularize=True, 
                                       regularization_factor=1e-6)
    else:
        K, condition_number_initial = build_kriging_matrix(coords, variogram_model, regularize=False)
    
    # Build kriging vector k
    k = build_kriging_vector(coords, target_point, variogram_model)
    
    # Solve K·w = k
    try:
        weights, method_used, condition_number = solve_kriging_system(K, k, method=method)
    except LinAlgError:
        # Fallback to SVD
        weights, method_used, condition_number = solve_kriging_system(K, k, method='svd')
    
    # Prediction: Z* = m + Σw_i·(Z_i - m)
    # where m is the known mean
    prediction = mean_value + np.sum(weights * (values - mean_value))
    
    # Kriging variance: σ² = C(0) - Σ w_i C(h_i), with C(0) = sill.
    sill = float(variogram_model.get('sill', 1.0))
    variance = sill - np.sum(weights * k)
    
    # Ensure variance is non-negative
    variance = max(0.0, variance)
    
    # Diagnostics
    diagnostics = {
        'method_used': method_used,
        'condition_number': condition_number,
        'condition_number_initial': condition_number_initial,
        'regularized': regularize_if_needed and (condition_number_initial > regularization_threshold) if condition_number_initial else False
    }
    
    return prediction, variance, weights, diagnostics

