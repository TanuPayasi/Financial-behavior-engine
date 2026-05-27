import pandas as pd
import numpy as np
import sqlite3
from scipy import stats

DB_PATH = "data/financial_behavior.db"

ESSENTIAL_CATEGORIES = ["Groceries", "Utilities", "Transport", "Healthcare", "Education"]
DISCRETIONARY_CATEGORIES = ["Shopping", "Entertainment", "Food & Dining"]
SUBSCRIPTION_MERCHANTS = ["NETFLIX", "SPOTIFY", "HOTSTAR", "AMAZON PRIME", "YOUTUBE"]


def load_data():
    conn = sqlite3.connect(DB_PATH)
    transactions = pd.read_sql("SELECT * FROM transactions", conn)
    monthly = pd.read_sql("SELECT * FROM monthly_summary", conn)
    conn.close()
    return transactions, monthly


def detect_recurring_payments(transactions):
    print("Detecting recurring payments...")

    debits = transactions[transactions["transaction_type"] == "DEBIT"].copy()
    debits["date"] = pd.to_datetime(debits["date"])
    debits = debits.sort_values("date")

    recurring = []

    for merchant in debits["merchant_clean"].unique():
        merchant_txns = debits[debits["merchant_clean"] == merchant].copy()

        if len(merchant_txns) < 2:
            continue

        merchant_txns = merchant_txns.sort_values("date")
        dates = merchant_txns["date"].tolist()
        amounts = merchant_txns["amount_abs"].tolist()

        gaps = [(dates[i+1] - dates[i]).days for i in range(len(dates)-1)]
        avg_gap = np.mean(gaps)
        avg_amount = np.mean(amounts)
        amount_std = np.std(amounts)

        is_monthly = 25 <= avg_gap <= 35
        is_consistent_amount = amount_std < (avg_amount * 0.1)

        if is_monthly and is_consistent_amount:
            recurring.append({
                "merchant": merchant,
                "avg_amount": round(avg_amount, 2),
                "frequency_days": round(avg_gap, 1),
                "occurrences": len(merchant_txns),
                "annual_cost": round(avg_amount * 12, 2)
            })

    conn = sqlite3.connect(DB_PATH)
    for item in recurring:
        conn.execute("""
            UPDATE transactions SET is_recurring = 1
            WHERE merchant_clean = ?
        """, (item["merchant"],))
    conn.commit()
    conn.close()

    df_recurring = pd.DataFrame(recurring)

    if not df_recurring.empty:
        print(f"\nFound {len(df_recurring)} recurring payments:")
        print(df_recurring.to_string(index=False))
        total_annual = df_recurring["annual_cost"].sum()
        print(f"\nTotal annual subscription cost: Rs {total_annual}")
    else:
        print("No recurring payments detected")

    return df_recurring


def detect_anomalies(transactions):
    print("\nDetecting spending anomalies...")

    debits = transactions[transactions["transaction_type"] == "DEBIT"].copy()

    monthly_category = debits.groupby(["year", "month", "category"])["amount_abs"].sum().reset_index()

    anomalies = []

    for category in monthly_category["category"].unique():
        cat_data = monthly_category[monthly_category["category"] == category]

        if len(cat_data) < 3:
            continue

        mean_spend = cat_data["amount_abs"].mean()
        std_spend = cat_data["amount_abs"].std()

        if std_spend == 0:
            continue

        for _, row in cat_data.iterrows():
            z_score = (row["amount_abs"] - mean_spend) / std_spend

            if abs(z_score) > 2:
                anomalies.append({
                    "year": int(row["year"]),
                    "month": int(row["month"]),
                    "category": row["category"],
                    "amount_spent": round(row["amount_abs"], 2),
                    "avg_spend": round(mean_spend, 2),
                    "z_score": round(z_score, 2),
                    "flag": "HIGH SPEND" if z_score > 2 else "UNUSUALLY LOW"
                })

    df_anomalies = pd.DataFrame(anomalies)

    if not df_anomalies.empty:
        print(f"Found {len(df_anomalies)} anomalies:")
        print(df_anomalies.to_string(index=False))
    else:
        print("No anomalies detected")

    return df_anomalies


def compute_health_score(transactions, monthly):
    print("\nComputing Financial Health Scores...")

    debits = transactions[transactions["transaction_type"] == "DEBIT"].copy()
    credits = transactions[transactions["transaction_type"] == "CREDIT"].copy()

    health_scores = []

    for _, row in monthly.iterrows():
        year = row["year"]
        month = row["month"]

        total_spent = row["total_spent"] if row["total_spent"] else 0
        total_credited = row["total_credited"] if row["total_credited"] else 1

        month_debits = debits[(debits["year"] == year) & (debits["month"] == month)]

        savings_rate = max(0, (total_credited - total_spent) / total_credited) if total_credited > 0 else 0
        savings_score = min(savings_rate * 100, 100)

        essential_spend = month_debits[month_debits["category"].isin(ESSENTIAL_CATEGORIES)]["amount_abs"].sum()
        discretionary_spend = month_debits[month_debits["category"].isin(DISCRETIONARY_CATEGORIES)]["amount_abs"].sum()
        total_categorized = essential_spend + discretionary_spend

        if total_categorized > 0:
            essential_ratio = essential_spend / total_categorized
            essential_score = min(essential_ratio * 100, 100)
        else:
            essential_score = 50

        recurring_spend = month_debits[month_debits["is_recurring"] == 1]["amount_abs"].sum()
        subscription_burden = recurring_spend / total_spent if total_spent > 0 else 0
        subscription_score = max(0, 100 - (subscription_burden * 200))

        health_score = (
            (savings_score * 0.40) +
            (essential_score * 0.20) +
            (subscription_score * 0.15)
        )

        health_score = round(min(max(health_score, 0), 100), 2)

        health_scores.append({
            "year": year,
            "month": month,
            "month_name": row["month_name"],
            "total_spent": total_spent,
            "total_credited": total_credited,
            "savings_rate_pct": round(savings_rate * 100, 1),
            "essential_score": round(essential_score, 1),
            "subscription_score": round(subscription_score, 1),
            "health_score": health_score
        })

    conn = sqlite3.connect(DB_PATH)
    for item in health_scores:
        conn.execute("""
            UPDATE monthly_summary SET health_score = ?
            WHERE year = ? AND month = ?
        """, (item["health_score"], item["year"], item["month"]))
    conn.commit()
    conn.close()

    df_scores = pd.DataFrame(health_scores)
    print("\nMonthly Health Scores:")
    print(df_scores[["month_name", "year", "total_spent", "savings_rate_pct", "health_score"]].to_string(index=False))

    return df_scores


def predict_next_month_savings(monthly):
    print("\nPredicting next month savings...")

    monthly_sorted = monthly.sort_values(["year", "month"]).tail(6)

    if len(monthly_sorted) < 3:
        print("Not enough data for prediction")
        return None

    net_cashflows = monthly_sorted["net_cashflow"].tolist()
    x = np.arange(len(net_cashflows))

    slope, intercept, r_value, p_value, std_err = stats.linregress(x, net_cashflows)

    next_month_prediction = slope * len(net_cashflows) + intercept

    print(f"Last 6 months net cashflow: {[round(n, 0) for n in net_cashflows]}")
    print(f"Trend slope: {round(slope, 2)} per month")
    print(f"Predicted next month savings: Rs {round(next_month_prediction, 2)}")
    print(f"R-squared: {round(r_value**2, 3)} (how reliable this prediction is)")

    if next_month_prediction < 0:
        print("WARNING: You are predicted to overspend next month")
    elif next_month_prediction < 2000:
        print("CAUTION: Savings are projected to be low next month")
    else:
        print("GOOD: You are on track to save next month")

    return round(next_month_prediction, 2)


def run_features_pipeline():
    print("="*60)
    print("Running Features Pipeline...")
    print("="*60)

    transactions, monthly = load_data()

    recurring = detect_recurring_payments(transactions)
    anomalies = detect_anomalies(transactions)
    health_scores = compute_health_score(transactions, monthly)
    prediction = predict_next_month_savings(monthly)

    print("\n" + "="*60)
    print("Features Pipeline Complete.")
    print("="*60)

    return {
        "recurring": recurring,
        "anomalies": anomalies,
        "health_scores": health_scores,
        "next_month_prediction": prediction
    }


if __name__ == "__main__":
    results = run_features_pipeline()