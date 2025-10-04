import numpy as np
import pandas as pd

def _z(x):
    """Z-score normalization with safe handling of NaN and zero std"""
    mu = np.nanmean(x)
    sd = np.nanstd(x)
    if not np.isfinite(sd) or sd == 0:
        sd = 1.0
    return (x - mu) / sd

def compute_churn_score(df_user: pd.DataFrame) -> pd.DataFrame:
    """
    Compute churn probability using sigmoid transformation of weighted features:
    σ(1.2*recency_z − 0.8*freq_z − 0.5*monetary_z + 0.7*abandon_z)
    
    Higher recency (longer time since last activity) → higher churn risk
    Higher frequency → lower churn risk  
    Higher monetary value → lower churn risk
    Higher abandon rate → higher churn risk
    """
    # Use 30-day frequency if available, otherwise total frequency
    freq = df_user["freq_30d"] if "freq_30d" in df_user.columns else df_user["freq_all"]
    
    # Compute z-scores for normalization
    recency_z = _z(df_user["recency_last_activity_days"])
    freq_z = _z(freq)
    monetary_z = _z(df_user["avg_amount"])
    abandon_z = _z(df_user["abandon_rate"])
    
    # Weighted combination (higher = more likely to churn)
    z = 1.2 * recency_z - 0.8 * freq_z - 0.5 * monetary_z + 0.7 * abandon_z
    
    # Convert to probability using sigmoid
    df_user["churn_score"] = 1 / (1 + np.exp(-z))
    
    return df_user