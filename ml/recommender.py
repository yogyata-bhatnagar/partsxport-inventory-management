# ml/recommender.py

import os
import csv
import pandas as pd
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, 'data', 'demand_forecasting_data.csv')
RULES_PATH = os.path.join(BASE_DIR, 'data', 'rules.csv')


def build_rules():
    df = pd.read_csv(CSV_PATH)
    df['Date'] = pd.to_datetime(df['Date'])
    df['YearMonth'] = df['Date'].dt.to_period('M').astype(str)

    # Compute each product's average demand per month
    monthly_avg = df.groupby(['YearMonth', 'Product_ID'])['Demand'].mean().reset_index()
    monthly_avg.columns = ['YearMonth', 'Product_ID', 'AvgDemand']

    # Compute each product's median across its 36 monthly averages
    per_product_median = monthly_avg.groupby('Product_ID')['AvgDemand'].median()

    # A product is "active" in a month only if that month's avg > its median
    # This means only peak-season months count — different for each product
    monthly_avg['active'] = monthly_avg.apply(
        lambda row: row['AvgDemand'] > per_product_median[row['Product_ID']], axis=1
    )
    active = monthly_avg[monthly_avg['active']]

    # Build transactions from active product-month combinations
    transactions = active.groupby('YearMonth')['Product_ID'].apply(list).tolist()
    transactions = [t for t in transactions if len(t) >= 2]

    # Count co-occurrences
    co_occur = defaultdict(int)
    item_count = defaultdict(int)

    for basket in transactions:
        basket = list(set(basket))
        for item in basket:
            item_count[item] += 1
        for i in range(len(basket)):
            for j in range(len(basket)):
                if i != j:
                    co_occur[(basket[i], basket[j])] += 1

    rules = []
    for (a, b), count in co_occur.items():
        if item_count[a] == 0:
            continue
        confidence = count / item_count[a]
        if confidence >= 0.15:   # ← lowered from 0.5 to catch all meaningful rules
            rules.append({
                'antecedent': a,
                'consequent': b,
                'confidence': round(confidence, 2)
            })

    with open(RULES_PATH, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['antecedent', 'consequent', 'confidence'])
        writer.writeheader()
        writer.writerows(rules)

    print(f"Rules saved: {len(rules)} rules.")
    return rules


def get_recommendations(product_id):
    """Returns list of dicts: [{part_id, confidence}] sorted by confidence."""
    if not os.path.exists(RULES_PATH):
        build_rules()

    recommendations = []
    with open(RULES_PATH, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['antecedent'] == product_id:
                recommendations.append({
                    'part_id': row['consequent'],
                    'confidence': float(row['confidence'])
                })

    recommendations.sort(key=lambda x: x['confidence'], reverse=True)
    return recommendations[:5]  # top 5