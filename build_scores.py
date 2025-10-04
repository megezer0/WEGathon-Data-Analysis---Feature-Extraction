import argparse
import os
import pandas as pd

from features_extended import (
    _safe_to_datetime,
    build_user_aggregates,
    add_last_30d_activity,
    compute_price_sensitivity,
    compute_activity_score,
    compute_value_score,
)
from scoring_extended import compute_churn_score
from segment import cluster_users

def main(csv_path: str, out_path: str, sample: int | None):
    print(f"Loading: {csv_path}")
    try:
        df = pd.read_csv(csv_path, sep=';', on_bad_lines='skip', encoding='utf-8')
    except Exception as e:
        print(f"Error reading CSV with utf-8, trying with latin-1: {e}")
        try:
            df = pd.read_csv(csv_path, sep=';', on_bad_lines='skip', encoding='latin-1')
        except Exception as e2:
            print(f"Error reading CSV with latin-1: {e2}")
            raise e2
    print(f"Loaded {len(df)} records")

    if sample and len(df) > sample:
        df = df.sample(sample, random_state=42)
        print(f"Sampled down to {len(df)} records")
    else:
        print(f"Processing all {len(df)} records")

    # Convert date columns
    _safe_to_datetime(df, ["created_at", "travel_start_date", "travel_end_date",
                           "first_db_insert_date", "first_sale_basket_date"])

    print("Building user aggregates...")
    base = build_user_aggregates(df)
    print(f"Created aggregates for {len(base)} users")
    
    print("Adding last 30d activity...")
    base = add_last_30d_activity(df, base)
    
    print("Computing price sensitivity...")
    base = compute_price_sensitivity(df, base)
    
    print("Computing activity score...")
    base = compute_activity_score(base)
    
    print("Computing value score...")
    base = compute_value_score(base)
    
    print("Computing churn score...")
    base = compute_churn_score(base)

    print("Clustering users...")
    clustered, km, scaler = cluster_users(base, n_clusters=5)

    # Create output directory if needed
    output_dir = os.path.dirname(out_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    # Save results
    clustered.to_csv(out_path, index=False)
    print(f"Saved: {out_path}")
    print("\nSample results:")
    print(clustered.head(10).to_string())
    
    # Print cluster summary
    print("\nCluster summary:")
    cluster_summary = clustered.groupby('cluster').agg({
        'activity_score': 'mean',
        'churn_score': 'mean', 
        'value_score': 'mean',
        'price_sensitivity_score': 'mean'
    }).round(3)
    print(cluster_summary)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="Path to WEGATHON_2025_VOYAGER_DATA.csv")
    ap.add_argument("--out", required=True, help="Output user-level CSV (scores + cluster)")
    ap.add_argument("--sample", type=int, default=None, help="Optional sample size for speed")
    args = ap.parse_args()
    main(args.csv, args.out, args.sample)