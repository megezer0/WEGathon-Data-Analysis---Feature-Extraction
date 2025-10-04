import pandas as pd

# Load results
df = pd.read_csv('final_user_offers.csv')

print("FINAL USER OFFERS RESULTS")
print("=" * 50)
print(f"Total offers generated: {len(df):,}")

print(f"\nSEGMENT DISTRIBUTION:")
segment_counts = df['segment'].value_counts()
for segment, count in segment_counts.items():
    percentage = (count / len(df)) * 100
    print(f"{segment}: {count:,} customers ({percentage:.1f}%)")

print(f"\nDISCOUNT DISTRIBUTION:")
discount_stats = df['discount_percent'].describe()
print(f"Average discount: {discount_stats['mean']:.1f}%")
print(f"Discount range: {discount_stats['min']:.0f}% - {discount_stats['max']:.0f}%")
print(f"Most common discounts:")
print(df['discount_percent'].value_counts().head())

print(f"\nTARGETING REASONS:")
reason_counts = df['reason'].value_counts()
for reason, count in reason_counts.items():
    percentage = (count / len(df)) * 100
    print(f"{reason}: {count:,} customers ({percentage:.1f}%)")

print(f"\nFAMILY SCORE INSIGHTS:")
family_stats = df['family_score'].describe()
print(f"Family score range: {family_stats['min']:.3f} - {family_stats['max']:.3f}")
print(f"Alone travelers (score=1.0): {len(df[df['family_score'] == 1.0]):,}")
print(f"Family travelers (score<0.5): {len(df[df['family_score'] < 0.5]):,}")

print(f"\nHIGH-VALUE OPPORTUNITIES:")
high_churn_valuable = df[(df['churn_score'] > 0.7) & (df['segment'].isin(['HIGH_VALUE_CUSTOMERS', 'PREMIUM_CUSTOMERS']))]
print(f"High-value customers at churn risk: {len(high_churn_valuable):,}")
if len(high_churn_valuable) > 0:
    print(f"Average discount for these customers: {high_churn_valuable['discount_percent'].mean():.1f}%")

print(f"\nSAMPLE MARKETING MESSAGES:")
print("-" * 50)
sample = df.sample(5, random_state=42)
for _, row in sample.iterrows():
    print(f"User {row['user_id']} ({row['segment']})")
    print(f"  Discount: {row['discount_percent']}%")
    print(f"  Reason: {row['reason']}")
    print(f"  Title: {row['message_title']}")
    print(f"  Message: {row['message_body'][:80]}...")
    print()

print(f"\nBUSINESS SCENARIOS:")
print("-" * 50)

# Family travelers with high churn
family_churn = df[(df['family_score'] < 0.5) & (df['churn_score'] > 0.6)]
print(f"Family travelers at churn risk: {len(family_churn):,}")
print(f"Average discount offered: {family_churn['discount_percent'].mean():.1f}%")

# Price sensitive customers
price_sensitive = df[df['segment'] == 'PRICE_SENSITIVE_CUSTOMERS']
print(f"Price sensitive customers: {len(price_sensitive):,}")
print(f"Average discount offered: {price_sensitive['discount_percent'].mean():.1f}%")

# High value loyal customers  
high_value_loyal = df[(df['segment'] == 'HIGH_VALUE_CUSTOMERS') & (df['churn_score'] < 0.3)]
print(f"High-value loyal customers: {len(high_value_loyal):,}")
print(f"Average discount offered: {high_value_loyal['discount_percent'].mean():.1f}%")
