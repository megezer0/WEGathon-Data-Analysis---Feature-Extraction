import pandas as pd
import numpy as np
from typing import Optional, List

def get_most_common_domain(df_original: pd.DataFrame, user_id: int) -> str:
    """Get the most common domain for a user from original data"""
    user_data = df_original[df_original['user_id'] == user_id]
    if len(user_data) == 0:
        return "UNKNOWN"
    return user_data['domain'].mode().iloc[0] if not user_data['domain'].mode().empty else "UNKNOWN"

def get_user_domains_history(df_original: pd.DataFrame, user_id: int) -> List[str]:
    """Get list of previous domains used by user"""
    user_data = df_original[df_original['user_id'] == user_id]
    if len(user_data) == 0:
        return []
    return user_data['domain'].unique().tolist()

def get_user_is_oneway(df_original: pd.DataFrame, user_id: int) -> int:
    """Get if user typically books one-way tickets (1) or return (0)"""
    user_data = df_original[df_original['user_id'] == user_id]
    if len(user_data) == 0:
        return 0
    # Get most common booking type
    oneway_ratio = user_data['is_oneway'].mean()
    return 1 if oneway_ratio >= 0.5 else 0

def get_user_basket_tendency(df_original: pd.DataFrame, user_id: int) -> int:
    """Get if user typically has items in basket (1) or not (0)"""
    user_data = df_original[df_original['user_id'] == user_id]
    if len(user_data) == 0:
        return 0
    # Check if user typically has basket items
    avg_basket = user_data['user_basket'].mean()
    return 1 if avg_basket >= 0.5 else 0

def map_cluster_to_segment(cluster_id: int) -> str:
    """Map cluster ID to meaningful segment names"""
    segment_mapping = {
        0: "STANDARD_CUSTOMERS",
        1: "AT_RISK_CUSTOMERS", 
        2: "PREMIUM_CUSTOMERS",
        3: "PRICE_SENSITIVE_CUSTOMERS",
        4: "HIGH_VALUE_CUSTOMERS"
    }
    return segment_mapping.get(cluster_id, f"SEGMENT_{cluster_id}")

def generate_structured_output(scores_csv: str, original_csv: str, output_csv: str, sample_size: int = 5000):
    """
    Generate structured CSV output with the required columns.
    """
    print(f"Loading scores data from {scores_csv}...")
    df_scores = pd.read_csv(scores_csv)
    print(f"Loaded {len(df_scores)} scored users")
    
    print(f"Loading original data from {original_csv}...")
    # Load original data in chunks to handle large file
    chunk_list = []
    chunk_size = 10000
    
    try:
        for chunk in pd.read_csv(original_csv, sep=';', chunksize=chunk_size, on_bad_lines='skip', encoding='utf-8'):
            # Filter only users that are in our scores dataset
            user_ids_in_scores = set(df_scores['user_id'].dropna())
            chunk_filtered = chunk[chunk['user_id'].isin(user_ids_in_scores)]
            if len(chunk_filtered) > 0:
                chunk_list.append(chunk_filtered)
        
        if chunk_list:
            df_original = pd.concat(chunk_list, ignore_index=True)
            print(f"Loaded {len(df_original)} original records for scored users")
        else:
            df_original = pd.DataFrame()
            print("No matching records found in original data")
        
    except Exception as e:
        print(f"Error loading original data: {e}")
        print("Creating minimal structure without original data...")
        df_original = pd.DataFrame()
    
    print("Generating structured output...")
    
    # Create the structured output
    structured_data = []
    
    for idx, row in df_scores.iterrows():
        user_id = int(row['user_id']) if pd.notna(row['user_id']) else 0
        
        # Get additional data from original dataset if available
        if len(df_original) > 0:
            domain = get_most_common_domain(df_original, user_id)
            is_oneway = get_user_is_oneway(df_original, user_id)
            user_basket = get_user_basket_tendency(df_original, user_id)
            previous_domains = get_user_domains_history(df_original, user_id)
        else:
            domain = "UNKNOWN"
            is_oneway = 0
            user_basket = 0
            previous_domains = []
        
        # Map cluster to segment
        segment = map_cluster_to_segment(int(row['cluster']))
        
        # Ensure scores are within 0-1 range
        churn_score = np.clip(row['churn_score'], 0, 1)
        activity_score = np.clip(row['activity_score'], 0, 1)
        cart_abandon_score = np.clip(row['abandon_rate'], 0, 1)  # Using abandon_rate as cart_abandon_score
        price_sensitivity = np.clip(row['price_sensitivity_score'], 0, 1)
        
        structured_record = {
            'user_id': user_id,
            'domain': domain,
            'is_oneway': is_oneway,
            'user_basket': user_basket,
            'segment': segment,
            'churn_score': round(churn_score, 6),
            'activity_score': round(activity_score, 6),
            'cart_abandon_score': round(cart_abandon_score, 6),
            'price_sensitivity': round(price_sensitivity, 6),
            'previous_domains': '|'.join(previous_domains) if previous_domains else ''
        }
        
        structured_data.append(structured_record)
        
        if idx % 100 == 0:
            print(f"Processed {idx}/{len(df_scores)} users...")
    
    # Create DataFrame and save
    df_structured = pd.DataFrame(structured_data)
    
    # Ensure data types are correct
    df_structured['user_id'] = df_structured['user_id'].astype(int)
    df_structured['is_oneway'] = df_structured['is_oneway'].astype(int)
    df_structured['user_basket'] = df_structured['user_basket'].astype(int)
    
    # Save to CSV
    df_structured.to_csv(output_csv, index=False)
    print(f"Structured output saved to {output_csv}")
    
    # Display summary
    print(f"\n=== STRUCTURED OUTPUT SUMMARY ===")
    print(f"Total users: {len(df_structured)}")
    print(f"Domains distribution:")
    print(df_structured['domain'].value_counts().head())
    print(f"\nSegments distribution:")
    print(df_structured['segment'].value_counts())
    print(f"\nScore ranges:")
    print(f"Churn score: {df_structured['churn_score'].min():.3f} - {df_structured['churn_score'].max():.3f}")
    print(f"Activity score: {df_structured['activity_score'].min():.3f} - {df_structured['activity_score'].max():.3f}")
    print(f"Cart abandon score: {df_structured['cart_abandon_score'].min():.3f} - {df_structured['cart_abandon_score'].max():.3f}")
    print(f"Price sensitivity: {df_structured['price_sensitivity'].min():.3f} - {df_structured['price_sensitivity'].max():.3f}")
    
    # Show sample records
    print(f"\nSample records:")
    print(df_structured.head().to_string())
    
    return df_structured

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate structured customer output")
    parser.add_argument("--scores", required=True, help="Path to scores CSV file")
    parser.add_argument("--original", required=True, help="Path to original data CSV")
    parser.add_argument("--output", required=True, help="Output CSV path")
    parser.add_argument("--sample", type=int, default=5000, help="Sample size for processing")
    
    args = parser.parse_args()
    
    generate_structured_output(args.scores, args.original, args.output, args.sample)
