# ml/predictor.py

import os
import pickle
import pandas as pd
from sklearn.linear_model import LinearRegression

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, 'data', 'demand_forecasting_data.csv')
MODEL_PATH = os.path.join(BASE_DIR, 'data', 'demand_model.pkl')


def _make_month_features(month_int, trend=0):
    """Returns a one-hot list for month (1–12) plus a numeric trend index."""
    return [1 if m == month_int else 0 for m in range(1, 13)] + [trend]


def train_model():
    df = pd.read_csv(CSV_PATH)
    df['Date'] = pd.to_datetime(df['Date'])
    df['Month'] = df['Date'].dt.month

    # Numeric trend index: months since the earliest date in the dataset,
    # shared across all products so the model can learn growth/decline.
    min_date = df['Date'].min()
    df['Trend'] = (
        (df['Date'].dt.year - min_date.year) * 12
        + (df['Date'].dt.month - min_date.month)
    )

    models = {}
    last_trend = {}  # remember each product's latest trend index for forecasting forward

    for pid in df['Product_ID'].unique():
        df_p = df[df['Product_ID'] == pid].copy()

        X = pd.DataFrame(
            [_make_month_features(m, t) for m, t in zip(df_p['Month'], df_p['Trend'])],
            columns=[f'M_{i}' for i in range(1, 13)] + ['Trend']
        )
        y = df_p['Demand'].values

        model = LinearRegression()
        model.fit(X, y)
        models[pid] = model
        last_trend[pid] = int(df_p['Trend'].max())

    with open(MODEL_PATH, 'wb') as f:
        pickle.dump({'models': models, 'last_trend': last_trend}, f)

    print(f"Trained {len(models)} per-product models (with trend) and saved.")
    return models


def load_model():
    if not os.path.exists(MODEL_PATH):
        train_model()
    with open(MODEL_PATH, 'rb') as f:
        data = pickle.load(f)
    return data['models'], data.get('last_trend', {})


def predict_demand(product_id, month):
    """Returns predicted demand (int) for a product_id in given month (1–12),
    projected one step beyond the product's most recent known trend index."""
    models, last_trend = load_model()
    if product_id not in models:
        return None
    trend = last_trend.get(product_id, 0) + 1
    X = [_make_month_features(month, trend)]
    pred = models[product_id].predict(X)[0]
    return max(0, int(round(pred)))


def get_monthly_forecast(product_id):
    """Returns list of 12 monthly predictions for Chart.js, continuing the trend forward."""
    models, last_trend = load_model()
    if product_id not in models:
        return []
    base_trend = last_trend.get(product_id, 0)
    forecasts = []
    for i, month in enumerate(range(1, 13), start=1):
        X = [_make_month_features(month, base_trend + i)]
        pred = models[product_id].predict(X)[0]
        forecasts.append(max(0, int(round(pred))))
    return forecasts