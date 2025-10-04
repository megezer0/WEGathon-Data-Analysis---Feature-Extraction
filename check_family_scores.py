import pandas as pd

df = pd.read_csv('structured_customer_data_full.csv')

print("Family score statistics:")
print(df['family_score'].describe())

print(f"\nSample of family scores:")
print(df[['user_id', 'family_score']].head(10).to_string(index=False))

print(f"\nUsers with family_score = 1.0 (alone travelers):")
alone_users = df[df['family_score'] == 1.0]
print(f"Count: {len(alone_users)}")

print(f"\nUsers with negative family_score (heavy family travelers):")
family_users = df[df['family_score'] < 0]
print(f"Count: {len(family_users)}")
if len(family_users) > 0:
    print(family_users[['user_id', 'family_score']].head().to_string(index=False))
