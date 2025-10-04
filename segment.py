import pandas as pd
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler

# Default features to use for clustering
DEFAULT_FEATURES = [
    "activity_score",
    "churn_score", 
    "value_score",
    "price_sensitivity_score",
    "diversity_score",
]

def cluster_users(df_user: pd.DataFrame, n_clusters: int = 5, random_state: int = 42):
    """
    Cluster users based on their behavioral scores using K-means.
    
    Args:
        df_user: DataFrame with user-level features and scores
        n_clusters: Number of clusters to create
        random_state: Random seed for reproducibility
        
    Returns:
        tuple: (clustered_dataframe, kmeans_model, scaler)
    """
    print(f"Clustering with features: {DEFAULT_FEATURES}")
    
    # Check if all required features exist
    missing_features = [f for f in DEFAULT_FEATURES if f not in df_user.columns]
    if missing_features:
        raise ValueError(f"Missing required features: {missing_features}")
    
    # Extract feature matrix and handle missing values
    X = df_user[DEFAULT_FEATURES].fillna(0.0).values
    print(f"Feature matrix shape: {X.shape}")
    
    # Standardize features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Perform clustering
    km = MiniBatchKMeans(
        n_clusters=n_clusters, 
        random_state=random_state, 
        batch_size=min(4096, len(X_scaled)),
        n_init=10
    )
    
    labels = km.fit_predict(X_scaled)
    
    # Add cluster labels to dataframe
    df_result = df_user.copy()
    df_result["cluster"] = labels
    
    print(f"Clustering complete. Cluster distribution:")
    print(df_result["cluster"].value_counts().sort_index())
    
    return df_result, km, scaler

def interpret_clusters(df_clustered: pd.DataFrame) -> pd.DataFrame:
    """
    Generate interpretable cluster descriptions based on feature means.
    """
    cluster_profiles = df_clustered.groupby('cluster')[DEFAULT_FEATURES].mean()
    
    # Add interpretations
    interpretations = []
    for cluster_id in cluster_profiles.index:
        profile = cluster_profiles.loc[cluster_id]
        
        # Determine cluster characteristics
        if profile['churn_score'] > 0.7:
            risk_level = "High Risk"
        elif profile['churn_score'] > 0.4:
            risk_level = "Medium Risk"  
        else:
            risk_level = "Low Risk"
            
        if profile['value_score'] > 0.7:
            value_level = "High Value"
        elif profile['value_score'] > 0.4:
            value_level = "Medium Value"
        else:
            value_level = "Low Value"
            
        if profile['price_sensitivity_score'] > 0.6:
            price_behavior = "Price Sensitive"
        else:
            price_behavior = "Price Tolerant"
            
        if profile['activity_score'] > 0.6:
            activity_level = "Highly Active"
        elif profile['activity_score'] > 0.3:
            activity_level = "Moderately Active"
        else:
            activity_level = "Low Activity"
        
        interpretation = f"{value_level}, {risk_level}, {price_behavior}, {activity_level}"
        interpretations.append(interpretation)
    
    cluster_profiles['interpretation'] = interpretations
    return cluster_profiles