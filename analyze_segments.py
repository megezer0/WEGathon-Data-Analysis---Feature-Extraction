import pandas as pd
import numpy as np
try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
from segment import interpret_clusters

def analyze_customer_segments(csv_path: str):
    """
    Analyze customer segments and provide discount recommendations.
    """
    print("Loading customer segments...")
    df = pd.read_csv(csv_path)
    
    print(f"Loaded {len(df)} customers across {df['cluster'].nunique()} segments")
    
    # Basic cluster statistics
    print("\n=== CLUSTER DISTRIBUTION ===")
    cluster_counts = df['cluster'].value_counts().sort_index()
    for cluster_id, count in cluster_counts.items():
        percentage = (count / len(df)) * 100
        print(f"Cluster {cluster_id}: {count} customers ({percentage:.1f}%)")
    
    # Detailed cluster profiles
    print("\n=== CLUSTER PROFILES ===")
    cluster_profiles = interpret_clusters(df)
    print(cluster_profiles.round(3))
    
    # Discount recommendations based on cluster characteristics
    print("\n=== DISCOUNT RECOMMENDATIONS ===")
    
    for cluster_id in sorted(df['cluster'].unique()):
        cluster_data = df[df['cluster'] == cluster_id]
        profile = cluster_profiles.loc[cluster_id]
        
        print(f"\n--- Cluster {cluster_id} ({len(cluster_data)} customers) ---")
        print(f"Profile: {profile['interpretation']}")
        
        # Determine discount strategy
        if profile['churn_score'] > 0.7:
            if profile['value_score'] > 0.5:
                discount_strategy = "HIGH PRIORITY: 15-20% discount + loyalty rewards"
                urgency = "URGENT"
            else:
                discount_strategy = "10-15% discount to prevent churn"
                urgency = "ATTENTION NEEDED"
        elif profile['value_score'] > 0.7:
            if profile['price_sensitivity_score'] < 0.3:
                discount_strategy = "Premium rewards program, 5-8% discount"
                urgency = "MAINTAIN"
            else:
                discount_strategy = "Value-based discounts, 8-12% discount"
                urgency = "NURTURE"
        elif profile['price_sensitivity_score'] > 0.6:
            discount_strategy = "Price-focused promotions, 12-18% discount"
            urgency = "CONVERT"
        else:
            discount_strategy = "Standard promotions, 5-10% discount"
            urgency = "STANDARD"
        
        print(f"Priority: {urgency}")
        print(f"Discount Strategy: {discount_strategy}")
        
        # Key metrics for this cluster
        avg_amount = cluster_data['avg_amount'].mean()
        avg_frequency = cluster_data['freq_all'].mean()
        avg_recency = cluster_data['recency_last_activity_days'].mean()
        
        print(f"Avg Transaction: ${avg_amount:.2f}")
        print(f"Avg Frequency: {avg_frequency:.1f} transactions")
        print(f"Avg Days Since Last Activity: {avg_recency:.0f} days")
    
    # Create visualizations if matplotlib is available
    if HAS_MATPLOTLIB:
        create_cluster_visualizations(df)
    else:
        print("\nNote: Install matplotlib for visualizations")
    
    return df, cluster_profiles

def create_cluster_visualizations(df):
    """
    Create visualizations for cluster analysis.
    """
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    
    # Cluster distribution
    axes[0, 0].pie(df['cluster'].value_counts().sort_index(), 
                   labels=[f'Cluster {i}' for i in sorted(df['cluster'].unique())],
                   autopct='%1.1f%%', startangle=90)
    axes[0, 0].set_title('Customer Segment Distribution')
    
    # Score comparison by cluster
    score_cols = ['activity_score', 'churn_score', 'value_score', 'price_sensitivity_score']
    cluster_means = df.groupby('cluster')[score_cols].mean()
    
    cluster_means.plot(kind='bar', ax=axes[0, 1])
    axes[0, 1].set_title('Average Scores by Cluster')
    axes[0, 1].set_xlabel('Cluster')
    axes[0, 1].set_ylabel('Score')
    axes[0, 1].legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    axes[0, 1].tick_params(axis='x', rotation=0)
    
    # Value vs Churn Risk scatter
    scatter = axes[1, 0].scatter(df['value_score'], df['churn_score'], 
                                c=df['cluster'], cmap='tab10', alpha=0.6)
    axes[1, 0].set_xlabel('Value Score')
    axes[1, 0].set_ylabel('Churn Risk Score')
    axes[1, 0].set_title('Customer Value vs Churn Risk')
    plt.colorbar(scatter, ax=axes[1, 0], label='Cluster')
    
    # Price sensitivity distribution
    df.boxplot(column='price_sensitivity_score', by='cluster', ax=axes[1, 1])
    axes[1, 1].set_title('Price Sensitivity by Cluster')
    axes[1, 1].set_xlabel('Cluster')
    axes[1, 1].set_ylabel('Price Sensitivity Score')
    
    plt.tight_layout()
    plt.savefig('customer_segments_analysis.png', dpi=300, bbox_inches='tight')
    print("\nVisualization saved as 'customer_segments_analysis.png'")
    # plt.show()  # Comment out to avoid blocking in automated runs

def generate_discount_rules(df, cluster_profiles):
    """
    Generate specific discount rules for implementation.
    """
    rules = []
    
    for cluster_id in sorted(df['cluster'].unique()):
        profile = cluster_profiles.loc[cluster_id]
        cluster_size = len(df[df['cluster'] == cluster_id])
        
        # Determine discount percentage and conditions
        if profile['churn_score'] > 0.7:
            if profile['value_score'] > 0.5:
                discount_pct = "15-20%"
                conditions = "High-value at-risk customers"
            else:
                discount_pct = "10-15%"
                conditions = "At-risk customers"
        elif profile['value_score'] > 0.7:
            if profile['price_sensitivity_score'] < 0.3:
                discount_pct = "5-8%"
                conditions = "Premium customers"
            else:
                discount_pct = "8-12%"
                conditions = "High-value price-sensitive customers"
        elif profile['price_sensitivity_score'] > 0.6:
            discount_pct = "12-18%"
            conditions = "Price-sensitive customers"
        else:
            discount_pct = "5-10%"
            conditions = "Standard customers"
        
        rule = {
            'cluster_id': cluster_id,
            'customer_count': cluster_size,
            'discount_percentage': discount_pct,
            'conditions': conditions,
            'avg_value_score': profile['value_score'],
            'avg_churn_score': profile['churn_score'],
            'avg_price_sensitivity': profile['price_sensitivity_score']
        }
        rules.append(rule)
    
    rules_df = pd.DataFrame(rules)
    rules_df.to_csv('discount_rules.csv', index=False)
    print("\nDiscount rules saved to 'discount_rules.csv'")
    return rules_df

if __name__ == "__main__":
    import argparse
    
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True, help="Path to output_scores.csv")
    args = ap.parse_args()
    
    df, profiles = analyze_customer_segments(args.scores)
    rules = generate_discount_rules(df, profiles)
    
    print("\n=== SUMMARY ===")
    print(f"Analyzed {len(df)} customers across {len(profiles)} segments")
    print("Files generated:")
    print("- customer_segments_analysis.png (visualizations)")
    print("- discount_rules.csv (implementation rules)")
