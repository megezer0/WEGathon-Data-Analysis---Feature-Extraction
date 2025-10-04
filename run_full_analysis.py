#!/usr/bin/env python3
"""
Complete customer segmentation and discount analysis pipeline.
Run this script to process your full dataset and generate discount recommendations.
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a command and handle errors gracefully."""
    print(f"\n{'='*60}")
    print(f"STEP: {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✓ SUCCESS")
            if result.stdout.strip():
                print(result.stdout)
        else:
            print("✗ ERROR")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"✗ EXCEPTION: {e}")
        return False
        
    return True

def main():
    print("WEGATHON 2025 - Customer Discount System")
    print("Processing customer data and generating discount recommendations...")
    
    # Check if data file exists
    data_file = "WEGATHON_2025_VOYAGER_DATA.csv"
    if not os.path.exists(data_file):
        print(f"ERROR: Data file {data_file} not found!")
        sys.exit(1)
    
    # Step 1: Generate customer scores and segments (with sample for speed)
    cmd1 = 'python build_scores.py --csv "WEGATHON_2025_VOYAGER_DATA.csv" --out "customer_segments.csv" --sample 5000'
    if not run_command(cmd1, "Building customer scores and segments (5000 sample)"):
        print("Failed to build customer segments")
        sys.exit(1)
    
    # Step 2: Analyze segments and generate discount recommendations
    cmd2 = 'python analyze_segments.py --scores "customer_segments.csv"'
    if not run_command(cmd2, "Analyzing customer segments and generating discount rules"):
        print("Failed to analyze customer segments")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print("ANALYSIS COMPLETE!")
    print(f"{'='*60}")
    
    print("\nGenerated files:")
    print("📊 customer_segments.csv - Customer data with scores and cluster assignments")
    print("📋 discount_rules.csv - Discount rules for each customer segment")
    print("📈 customer_segments_analysis.png - Visual analysis of segments")
    
    print("\nNext steps:")
    print("1. Review the discount rules in 'discount_rules.csv'")
    print("2. Implement the discount logic in your system using cluster assignments")
    print("3. Monitor customer response and adjust discount percentages as needed")
    
    # Show quick summary
    try:
        import pandas as pd
        df = pd.read_csv("customer_segments.csv")
        rules_df = pd.read_csv("discount_rules.csv")
        
        print(f"\n📈 QUICK SUMMARY:")
        print(f"Total customers analyzed: {len(df):,}")
        print(f"Customer segments identified: {len(rules_df)}")
        print(f"Average customer value: ${df['avg_amount'].mean():.2f}")
        print(f"Customers at churn risk (>0.7): {len(df[df['churn_score'] > 0.7]):,}")
        print(f"High-value customers (>0.7): {len(df[df['value_score'] > 0.7]):,}")
        
    except Exception as e:
        print(f"Note: Could not generate summary statistics: {e}")

if __name__ == "__main__":
    main()
