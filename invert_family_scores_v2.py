import pandas as pd

# Load the family version file
df = pd.read_csv('structured_customer_data_full_with_family.csv')

print(f"Before inversion (family version file):")
print(f"Family score range: {df['family_score'].min():.3f} - {df['family_score'].max():.3f}")
print(f"Average family score: {df['family_score'].mean():.3f}")

# Invert family scores: 1 - current_score
df['family_score'] = 1 - df['family_score']

# Round to 6 decimal places
df['family_score'] = df['family_score'].round(6)

# Save back to the family version file
df.to_csv('structured_customer_data_full_with_family.csv', index=False)

print(f"\nAfter inversion (family version file):")
print(f"Family score range: {df['family_score'].min():.3f} - {df['family_score'].max():.3f}")
print(f"Average family score: {df['family_score'].mean():.3f}")

print(f"\nSample records:")
print(df[['user_id', 'domain', 'segment', 'family_score']].head().to_string(index=False))

print("\nFamily scores inverted successfully in structured_customer_data_full_with_family.csv!")
print("Now: High score = Alone travelers, Low score = Family travelers")
