import pandas as pd
import sqlite3
import re
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

DB_PATH = "data/financial_behavior.db"

TRAINING_DATA = [
    ("ZOMATO", "Food & Dining"),
    ("SWIGGY", "Food & Dining"),
    ("DOMINOS", "Food & Dining"),
    ("MCDONALDS", "Food & Dining"),
    ("KFC", "Food & Dining"),
    ("SUBWAY", "Food & Dining"),
    ("CAFE COFFEE DAY", "Food & Dining"),
    ("STARBUCKS", "Food & Dining"),
    ("BLINKIT", "Groceries"),
    ("ZEPTO", "Groceries"),
    ("BIGBASKET", "Groceries"),
    ("DMART", "Groceries"),
    ("MORE SUPERMARKET", "Groceries"),
    ("RELIANCE FRESH", "Groceries"),
    ("AMAZON", "Shopping"),
    ("FLIPKART", "Shopping"),
    ("MYNTRA", "Shopping"),
    ("NYKAA", "Shopping"),
    ("MEESHO", "Shopping"),
    ("AJIO", "Shopping"),
    ("SNAPDEAL", "Shopping"),
    ("NETFLIX", "Entertainment"),
    ("SPOTIFY", "Entertainment"),
    ("HOTSTAR", "Entertainment"),
    ("YOUTUBE", "Entertainment"),
    ("PRIME VIDEO", "Entertainment"),
    ("BOOKMYSHOW", "Entertainment"),
    ("UBER", "Transport"),
    ("OLA", "Transport"),
    ("RAPIDO", "Transport"),
    ("IRCTC", "Transport"),
    ("REDBUS", "Transport"),
    ("PHONEPE", "Transfers"),
    ("PAYTM", "Transfers"),
    ("GOOGLE PAY", "Transfers"),
    ("MOM", "Transfers"),
    ("DAD", "Transfers"),
    ("COLLEGE FEES", "Education"),
    ("UDEMY", "Education"),
    ("COURSERA", "Education"),
    ("BYJU", "Education"),
    ("UNACADEMY", "Education"),
    ("APOLLO PHARMACY", "Healthcare"),
    ("MEDPLUS", "Healthcare"),
    ("NETMEDS", "Healthcare"),
    ("1MG", "Healthcare"),
    ("ELECTRICITY BILL", "Utilities"),
    ("WATER BILL", "Utilities"),
    ("GAS BILL", "Utilities"),
    ("AIRTEL", "Utilities"),
    ("JIO", "Utilities"),
    ("VODAFONE", "Utilities"),
    ("BSNL", "Utilities"),
]


def train_classifier():
    merchants = [row[0] for row in TRAINING_DATA]
    categories = [row[1] for row in TRAINING_DATA]

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))),
        ("clf", MultinomialNB())
    ])

    X_train, X_test, y_train, y_test = train_test_split(
        merchants, categories, test_size=0.2, random_state=42
    )

    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    print("Model Performance:")
    print(classification_report(y_test, y_pred, zero_division=0))

    return pipeline


def classify_unknown_transactions(pipeline):
    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql("""
        SELECT DISTINCT merchant_clean 
        FROM transactions 
        WHERE category = 'Uncategorized'
    """, conn)

    if df.empty:
        print("No uncategorized transactions found.")
        conn.close()
        return

    print(f"Found {len(df)} uncategorized merchants to classify")

    df["predicted_category"] = pipeline.predict(df["merchant_clean"])

    for _, row in df.iterrows():
        conn.execute("""
            UPDATE transactions
            SET category = ?
            WHERE merchant_clean = ? AND category = 'Uncategorized'
        """, (row["predicted_category"], row["merchant_clean"]))

    conn.commit()

    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM transactions WHERE category = 'Uncategorized'")
    remaining = cursor.fetchone()[0]
    print(f"Classification done. Remaining uncategorized: {remaining}")

    conn.close()
    return df


def show_category_distribution():
    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql("""
        SELECT category, COUNT(*) as count, ROUND(SUM(amount_abs), 2) as total_spent
        FROM transactions
        WHERE transaction_type = 'DEBIT'
        GROUP BY category
        ORDER BY total_spent DESC
    """, conn)

    conn.close()

    print("\nSpending by Category:")
    print(df.to_string(index=False))
    return df


def run_classification():
    print("Training classifier...")
    pipeline = train_classifier()

    print("\nClassifying unknown merchants...")
    classify_unknown_transactions(pipeline)

    show_category_distribution()
    print("\nClassification pipeline complete.")


if __name__ == "__main__":
    run_classification()