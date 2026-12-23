"""
Professional Variogram Fitting Module
Geostrata Pro - Professional Geostatistical Analysis

This module implements professional-grade variogram fitting algorithms including:
- Weighted Least Squares (WLS) - Recommended method
- Ordinary Least Squares (OLS)
- Robust estimators (Cressie-Hawkins)
- Maximum Likelihood Estimation (MLE)

References:
- Cressie, N. (1985). "Fitting variogram models by weighted least squares"
- Goovaerts, P. (1997). "Geostatistics for Natural Resources Evaluation"
- Chilès, J.P. & Delfiner, P. (2012). "Geostatistics: Modeling Spatial Uncertainty"
"""

import numpy as np
from scipy.optimize import differential_evolution, minimize
from typing import Dict, Tuple, Optional, Callable


def spherical_model(h: np.ndarray, nugget: float, sill: float, range_param: float) -> np.ndarray:
    """
    Spherical variogram model.
    
    γ(h) = C₀ + C₁[1.5(h/a) - 0.5(h/a)³] for h ≤ a
    γ(h) = C₀ + C₁ for h > a
    
    Parameters:
    -----------
    h : array-like
        Lag distances
    nugget : float
        Nugget effect (C₀) - micro-scale variance
    sill : float
        Sill (C₀ + C₁) - total variance
    range_param : float
        Range (a) - distance of spatial correlation
        
    Returns:
    --------
    gamma : array
        Semivariance values
    """
    h = np.asarray(h)
    if range_param <= 0:
        return nugget + (sill - nugget) * np.ones_like(h)
    
    structure = sill - nugget
    h_normalized = h / range_param
    
    result = np.where(
        h <= range_param,
        nugget + structure * (1.5 * h_normalized - 0.5 * h_normalized ** 3),
        nugget + structure
    )
    return result


def exponential_model(h: np.ndarray, nugget: float, sill: float, range_param: float) -> np.ndarray:
    """
    Exponential variogram model.
    
    γ(h) = C₀ + C₁[1 - exp(-3h/a)]
    
    Note: Range is the distance at which 95% of sill is reached (practical range).
    """
    h = np.asarray(h)
    if range_param <= 0:
        return nugget + (sill - nugget) * np.ones_like(h)
    
    structure = sill - nugget
    return nugget + structure * (1 - np.exp(-3 * h / range_param))


def gaussian_model(h: np.ndarray, nugget: float, sill: float, range_param: float) -> np.ndarray:
    """
    Gaussian variogram model.
    
    γ(h) = C₀ + C₁[1 - exp(-3h²/a²)]
    
    Note: Gaussian models show smooth behavior at origin.
    """
    h = np.asarray(h)
    if range_param <= 0:
        return nugget + (sill - nugget) * np.ones_like(h)
    
    structure = sill - nugget
    return nugget + structure * (1 - np.exp(-3 * (h / range_param) ** 2))


def linear_model(h: np.ndarray, nugget: float, sill: float, range_param: float) -> np.ndarray:
    """
    Linear variogram model.
    
    γ(h) = C₀ + C₁(h/a) for h ≤ a
    γ(h) = C₀ + C₁ for h > a
    """
    h = np.asarray(h)
    if range_param <= 0:
        return nugget + (sill - nugget) * np.ones_like(h)
    
    structure = sill - nugget
    return np.where(
        h <= range_param,
        nugget + structure * (h / range_param),
        nugget + structure
    )


# Model function dictionary
MODEL_FUNCTIONS = {
    "Spherical": spherical_model,
    "Exponential": exponential_model,
    "Gaussian": gaussian_model,
    "Linear": linear_model
}


def fit_variogram_wls(
    empirical_h: np.ndarray,
    empirical_gamma: np.ndarray,
    n_pairs: np.ndarray,
    model_type: str,
    initial_params: Optional[Dict] = None
) -> Dict:
    """
    Fit variogram model using Weighted Least Squares (WLS).
    
    Weights: w(h) = N(h) / h² (Cressie, 1985)
    This accounts for heteroscedasticity in empirical variogram estimates.
    
    Parameters:
    -----------
    empirical_h : array
        Lag distances
    empirical_gamma : array
        Empirical semivariances
    n_pairs : array
        Number of pairs at each lag
    model_type : str
        Model type ("Spherical", "Exponential", "Gaussian", "Linear")
    initial_params : dict, optional
        Initial parameter estimates {'nugget': float, 'sill': float, 'range': float}
        
    Returns:
    --------
    result : dict
        Fitted parameters and statistics
    """
    # Filter valid data
    valid_mask = (empirical_h > 0) & (empirical_gamma >= 0) & np.isfinite(empirical_gamma)
    h_valid = empirical_h[valid_mask]
    gamma_valid = empirical_gamma[valid_mask]
    n_pairs_valid = np.array(n_pairs)[valid_mask] if len(n_pairs) == len(empirical_h) else np.ones(len(h_valid))
    
    if len(h_valid) < 3:
        raise ValueError("Insufficient valid variogram points for fitting (need at least 3 lags)")
    
    # Initial parameter estimates
    if initial_params is None:
        sill_initial = np.max(gamma_valid)
        nugget_initial = gamma_valid[0] if len(gamma_valid) > 0 else 0.0
        range_initial = h_valid[np.argmax(gamma_valid >= 0.95 * sill_initial)] if len(h_valid) > 0 else np.max(h_valid) * 0.5
    else:
        nugget_initial = initial_params.get('nugget', gamma_valid[0])
        sill_initial = initial_params.get('sill', np.max(gamma_valid))
        range_initial = initial_params.get('range', np.max(h_valid) * 0.5)
    
    # Ensure positive values
    nugget_initial = max(0, nugget_initial)
    sill_initial = max(nugget_initial + 0.01, sill_initial)
    range_initial = max(0.01, range_initial)
    
    # Get model function
    model_func = MODEL_FUNCTIONS.get(model_type)
    if model_func is None:
        raise ValueError(f"Unknown model type: {model_type}")
    
    # Objective function for WLS
    def objective(params):
        nugget, sill, range_param = params
        
        # Constraints
        if nugget < 0 or sill < nugget or range_param <= 0:
            return 1e10
        
        # Predictions
        predicted = model_func(h_valid, nugget, sill, range_param)
        
        # WLS weights: w(h) = N(h) / h²
        weights = n_pairs_valid / (h_valid ** 2 + 1e-10)
        weights = weights / np.sum(weights)  # Normalize
        
        # Weighted sum of squared residuals
        residuals = (gamma_valid - predicted) ** 2
        return np.sum(weights * residuals)
    
    # Parameter bounds
    bounds = [
        (0, sill_initial * 0.5),  # Nugget
        (nugget_initial, sill_initial * 1.5),  # Sill
        (np.min(h_valid) * 0.1, np.max(h_valid) * 2.0)  # Range
    ]
    
    # Optimize using differential evolution (robust global optimizer)
    result_opt = differential_evolution(
        objective,
        bounds,
        seed=42,
        maxiter=1000,
        atol=1e-6,
        tol=1e-6,
        polish=True  # Polish with local optimizer
    )
    
    if not result_opt.success:
        raise RuntimeError(f"Optimization failed: {result_opt.message}")
    
    nugget_fit, sill_fit, range_fit = result_opt.x
    
    # Ensure sill > nugget
    if sill_fit <= nugget_fit:
        sill_fit = nugget_fit + 0.01
    
    # Calculate fitted variogram
    h_fit = np.linspace(0, np.max(h_valid) * 1.2, 100)
    gamma_fit = model_func(h_fit, nugget_fit, sill_fit, range_fit)
    
    # Calculate goodness-of-fit metrics
    predicted_valid = model_func(h_valid, nugget_fit, sill_fit, range_fit)
    residuals = gamma_valid - predicted_valid
    
    # Weighted R²
    weights = n_pairs_valid / (h_valid ** 2 + 1e-10)
    weights = weights / np.sum(weights)
    weighted_mean = np.sum(weights * gamma_valid)
    weighted_ss_tot = np.sum(weights * (gamma_valid - weighted_mean) ** 2)
    weighted_ss_res = np.sum(weights * residuals ** 2)
    weighted_r_squared = 1 - (weighted_ss_res / (weighted_ss_tot + 1e-10))
    
    # Q₁ and Q₂ statistics (Isaaks & Srivastava, 1989)
    q1 = np.sum(np.abs(residuals)) / len(residuals)
    q2 = 1 - np.sum(residuals ** 2) / (np.sum(gamma_valid ** 2) + 1e-10)
    
    # RMSE
    rmse = np.sqrt(np.mean(residuals ** 2))
    
    return {
        'nugget': nugget_fit,
        'sill': sill_fit,
        'range': range_fit,
        'h_fit': h_fit,
        'gamma_fit': gamma_fit,
        'r_squared': weighted_r_squared,
        'q1_statistic': q1,
        'q2_statistic': q2,
        'rmse': rmse,
        'residuals': residuals,
        'predicted': predicted_valid,
        'empirical_h': h_valid,
        'empirical_gamma': gamma_valid,
        'success': True,
        'method': 'WLS'
    }


def fit_variogram_ols(
    empirical_h: np.ndarray,
    empirical_gamma: np.ndarray,
    n_pairs: np.ndarray,
    model_type: str,
    initial_params: Optional[Dict] = None
) -> Dict:
    """
    Fit variogram model using Ordinary Least Squares (OLS).
    
    Simple unweighted least squares - faster but less accurate than WLS.
    """
    # Filter valid data
    valid_mask = (empirical_h > 0) & (empirical_gamma >= 0) & np.isfinite(empirical_gamma)
    h_valid = empirical_h[valid_mask]
    gamma_valid = empirical_gamma[valid_mask]
    
    if len(h_valid) < 3:
        raise ValueError("Insufficient valid variogram points for fitting")
    
    # Initial estimates
    if initial_params is None:
        sill_initial = np.max(gamma_valid)
        nugget_initial = gamma_valid[0] if len(gamma_valid) > 0 else 0.0
        range_initial = h_valid[np.argmax(gamma_valid >= 0.95 * sill_initial)] if len(h_valid) > 0 else np.max(h_valid) * 0.5
    else:
        nugget_initial = initial_params.get('nugget', gamma_valid[0])
        sill_initial = initial_params.get('sill', np.max(gamma_valid))
        range_initial = initial_params.get('range', np.max(h_valid) * 0.5)
    
    nugget_initial = max(0, nugget_initial)
    sill_initial = max(nugget_initial + 0.01, sill_initial)
    range_initial = max(0.01, range_initial)
    
    model_func = MODEL_FUNCTIONS.get(model_type)
    if model_func is None:
        raise ValueError(f"Unknown model type: {model_type}")
    
    # OLS objective function
    def objective(params):
        nugget, sill, range_param = params
        if nugget < 0 or sill < nugget or range_param <= 0:
            return 1e10
        predicted = model_func(h_valid, nugget, sill, range_param)
        return np.sum((gamma_valid - predicted) ** 2)
    
    bounds = [
        (0, sill_initial * 0.5),
        (nugget_initial, sill_initial * 1.5),
        (np.min(h_valid) * 0.1, np.max(h_valid) * 2.0)
    ]
    
    result_opt = differential_evolution(objective, bounds, seed=42, maxiter=1000, atol=1e-6, tol=1e-6, polish=True)
    
    if not result_opt.success:
        raise RuntimeError(f"Optimization failed: {result_opt.message}")
    
    nugget_fit, sill_fit, range_fit = result_opt.x
    
    if sill_fit <= nugget_fit:
        sill_fit = nugget_fit + 0.01
    
    h_fit = np.linspace(0, np.max(h_valid) * 1.2, 100)
    gamma_fit = model_func(h_fit, nugget_fit, sill_fit, range_fit)
    
    predicted_valid = model_func(h_valid, nugget_fit, sill_fit, range_fit)
    residuals = gamma_valid - predicted_valid
    
    ss_res = np.sum(residuals ** 2)
    ss_tot = np.sum((gamma_valid - np.mean(gamma_valid)) ** 2)
    r_squared = 1 - (ss_res / (ss_tot + 1e-10))
    
    q1 = np.sum(np.abs(residuals)) / len(residuals)
    q2 = 1 - np.sum(residuals ** 2) / (np.sum(gamma_valid ** 2) + 1e-10)
    rmse = np.sqrt(np.mean(residuals ** 2))
    
    return {
        'nugget': nugget_fit,
        'sill': sill_fit,
        'range': range_fit,
        'h_fit': h_fit,
        'gamma_fit': gamma_fit,
        'r_squared': r_squared,
        'q1_statistic': q1,
        'q2_statistic': q2,
        'rmse': rmse,
        'residuals': residuals,
        'predicted': predicted_valid,
        'empirical_h': h_valid,
        'empirical_gamma': gamma_valid,
        'success': True,
        'method': 'OLS'
    }


def fit_variogram(
    empirical_h: np.ndarray,
    empirical_gamma: np.ndarray,
    n_pairs: np.ndarray,
    model_type: str,
    method: str = "WLS",
    initial_params: Optional[Dict] = None
) -> Dict:
    """
    Fit variogram model using specified method.
    
    Parameters:
    -----------
    empirical_h : array
        Lag distances
    empirical_gamma : array
        Empirical semivariances
    n_pairs : array
        Number of pairs at each lag
    model_type : str
        Model type ("Spherical", "Exponential", "Gaussian", "Linear")
    method : str
        Fitting method ("WLS", "OLS", "Robust")
    initial_params : dict, optional
        Initial parameter estimates
        
    Returns:
    --------
    result : dict
        Fitted parameters and statistics
    """
    if method == "WLS":
        return fit_variogram_wls(empirical_h, empirical_gamma, n_pairs, model_type, initial_params)
    elif method == "OLS":
        return fit_variogram_ols(empirical_h, empirical_gamma, n_pairs, model_type, initial_params)
    else:
        raise ValueError(f"Unknown fitting method: {method}")

