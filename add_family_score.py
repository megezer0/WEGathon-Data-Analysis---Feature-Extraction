import pandas as pd
import numpy as np

def calculate_family_score(original_csv: str, structured_csv: str, output_csv: str):
    """
    Calculate family score and add it to the existing structured customer data.
    Family score = average of (total_tickets_per_transaction - 1, minimum 0) across all transactions
    """
    print(f"Loading original data from {original_csv}...")
    
    # Load original data to calculate family scores
    try:
        df_original = pd.read_csv(original_csv, sep=';', on_bad_lines='skip', encoding='utf-8')
    except Exception as e:
        print(f"Error reading CSV with utf-8, trying with latin-1: {e}")
        df_original = pd.read_csv(original_csv, sep=';', on_bad_lines='skip', encoding='latin-1')
    
    print(f"Loaded {len(df_original)} original records")
    
    # Calculate total tickets per transaction (adult_count + child_count)
    df_original['total_tickets'] = df_original['adult_count'].fillna(1) + df_original['child_count'].fillna(0)
    
    # Calculate family points per transaction (total_tickets - 1, minimum 0)
    df_original['family_points_per_transaction'] = np.maximum(df_original['total_tickets'] - 1, 0)
    
    # Group by user and calculate average family score
    print("Calculating family scores per user...")
    family_scores = df_original.groupby('user_id').agg({
        'family_points_per_transaction': 'mean',
        'total_tickets': 'mean',  # For debugging
        'request_id': 'count'  # Number of transactions
    }).reset_index()
    
    family_scores.columns = ['user_id', 'family_score', 'avg_tickets_per_transaction', 'transaction_count']
    
    print(f"Calculated family scores for {len(family_scores)} users")
    print(f"Family score range: {family_scores['family_score'].min():.3f} - {family_scores['family_score'].max():.3f}")
    print(f"Average family score: {family_scores['family_score'].mean():.3f}")
    
    # Load existing structured data
    print(f"Loading structured data from {structured_csv}...")
    df_structured = pd.read_csv(structured_csv)
    print(f"Loaded {len(df_structured)} structured records")
    
    # Merge family scores with structured data
    print("Merging family scores with structured data...")
    df_updated = df_structured.merge(
        family_scores[['user_id', 'family_score']], 
        on='user_id', 
        how='left'
    )
    
    # Fill missing family scores with 0 (users not in V2 data)
    df_updated['family_score'] = df_updated['family_score'].fillna(0.0)
    
    # Ensure family_score is properly formatted
    df_updated['family_score'] = df_updated['family_score'].round(6)
    
    # Save updated structured data
    df_updated.to_csv(output_csv, index=False)
    print(f"Updated structured data saved to {output_csv}")
    
    # Show summary statistics
    print(f"\n=== FAMILY SCORE SUMMARY ===")
    print(f"Users with family_score > 0: {len(df_updated[df_updated['family_score'] > 0])}")
    print(f"Users with family_score = 0: {len(df_updated[df_updated['family_score'] == 0])}")
    print(f"Family score distribution:")
    print(df_updated['family_score'].describe())
    
    # Show some examples
    print(f"\nSample records with family scores:")
    sample_data = df_updated[['user_id', 'domain', 'segment', 'family_score']].head(10)
    print(sample_data.to_string(index=False))
    
    # Show high family score examples
    high_family = df_updated[df_updated['family_score'] > 1.0].head(5)
    if len(high_family) > 0:
        print(f"\nHigh family score examples (>1.0):")
        print(high_family[['user_id', 'domain', 'segment', 'family_score']].to_string(index=False))
    
    return df_updated

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Add family score to structured customer data")
    parser.add_argument("--original", required=True, help="Path to V2 original data CSV")
    parser.add_argument("--structured", required=True, help="Path to existing structured CSV")
    parser.add_argument("--output", required=True, help="Output path for updated structured CSV")
    
    args = parser.parse_args()
    
    calculate_family_score(args.original, args.structured, args.output)
