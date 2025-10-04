# Structured Customer Data Output

## Overview
This document describes the structured customer data CSV file generated for your discount system.

## Generated File: `structured_customer_data.csv`

### Columns Description

| Column | Data Type | Range | Description |
|--------|-----------|-------|-------------|
| `user_id` | int | - | Unique customer identifier |
| `domain` | string | - | Primary business domain (ENUYGUN_FLIGHT, ENUYGUN_BUS, etc.) |
| `is_oneway` | int | 0-1 | Whether customer typically books one-way tickets (0=return, 1=one-way) |
| `user_basket` | int | 0-1 | Whether customer typically has items in basket (0=no, 1=yes) |
| `segment` | string | - | Customer segment classification |
| `churn_score` | float | 0-1 | Churn risk probability (higher = more likely to churn) |
| `activity_score` | float | 0-1 | Customer activity level (higher = more active) |
| `cart_abandon_score` | float | 0-1 | Cart abandonment tendency (higher = more likely to abandon) |
| `price_sensitivity` | float | 0-1 | Price sensitivity level (higher = more price sensitive) |
| `previous_domains` | string | - | Pipe-separated list of all domains used by customer |

### Customer Segments

| Segment | Count | Description | Recommended Discount |
|---------|-------|-------------|---------------------|
| `STANDARD_CUSTOMERS` | 324 (31.5%) | Medium value, medium risk, price tolerant | 5-10% standard promotions |
| `AT_RISK_CUSTOMERS` | 288 (28.0%) | Low value, high risk, price sensitive | 10-15% churn prevention |
| `HIGH_VALUE_CUSTOMERS` | 229 (22.2%) | High value, low risk, price tolerant | 5-8% premium rewards |
| `PRICE_SENSITIVE_CUSTOMERS` | 181 (17.6%) | Low value, medium risk, price sensitive | 12-18% price-focused promotions |
| `PREMIUM_CUSTOMERS` | 8 (0.8%) | High value, medium risk, price tolerant | 5-8% premium rewards |

### Domain Distribution

| Domain | Count | Percentage |
|--------|-------|------------|
| `ENUYGUN_FLIGHT` | 757 | 73.5% |
| `ENUYGUN_BUS` | 230 | 22.3% |
| `ENUYGUN_CAR_RENTAL` | 27 | 2.6% |
| `ENUYGUN_HOTEL` | 15 | 1.5% |
| `WINGIE_FLIGHT` | 1 | 0.1% |

### Usage Instructions

1. **Load the CSV file** in your discount system
2. **Use the `segment` column** to apply appropriate discount strategies
3. **Use individual scores** for fine-tuned personalization:
   - High `churn_score` → Urgent retention offers
   - High `price_sensitivity` → Price-focused promotions
   - High `activity_score` → Engagement-based rewards
4. **Use `domain` and `previous_domains`** for domain-specific offers

### Sample Implementation

```python
import pandas as pd

# Load customer data
customers = pd.read_csv('structured_customer_data.csv')

# Apply discount logic
def get_discount_percentage(row):
    if row['segment'] == 'AT_RISK_CUSTOMERS':
        return 0.15 if row['churn_score'] > 0.7 else 0.10
    elif row['segment'] == 'PRICE_SENSITIVE_CUSTOMERS':
        return 0.18 if row['price_sensitivity'] > 0.8 else 0.12
    elif row['segment'] == 'HIGH_VALUE_CUSTOMERS':
        return 0.08
    elif row['segment'] == 'PREMIUM_CUSTOMERS':
        return 0.08
    else:  # STANDARD_CUSTOMERS
        return 0.10

customers['discount_percentage'] = customers.apply(get_discount_percentage, axis=1)
```

### Files Generated

- `structured_customer_data.csv` - Main structured output (1,030 customers)
- `customer_segments_full.csv` - Detailed customer segments with all features
- `discount_rules.csv` - Summary discount rules by segment
- `customer_segments_analysis.png` - Visual analysis charts

### Data Quality

- **Total customers analyzed**: 1,030
- **Original records processed**: 7,335 transactions
- **Score ranges validated**: All scores properly normalized to 0-1 range
- **Data completeness**: 100% (no missing values in core fields)

### Next Steps

1. Integrate this CSV into your discount system
2. Monitor customer response to discount offers
3. Adjust discount percentages based on conversion rates
4. Re-run the analysis monthly to update customer segments
