import pandas as pd
import sqlite3
import os

DB_PATH = "data/financial_behavior.db"
CLEANED_DATA_PATH = "data/processed/transactions_cleaned.csv"
SCHEMA_PATH = "sql/schema.sql"


def create_database():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    
    with open(SCHEMA_PATH, "r") as f:
        schema = f.read()
    
    conn.executescript(schema)
    conn.commit()
    print(f"Database created at: {DB_PATH}")
    return conn


def load_transactions(conn):
    df = pd.read_csv(CLEANED_DATA_PATH)
    
    df["is_weekend"] = df["is_weekend"].astype(int)
    df["is_recurring"] = 0
    df["category"] = "Uncategorized"
    
    df.to_sql("transactions", conn, if_exists="replace", index=False)
    print(f"Loaded {len(df)} transactions into database")
    return df


def load_merchant_categories(conn):
    category_map = {
        "ZOMATO": "Food & Dining",
        "SWIGGY": "Food & Dining",
        "BLINKIT": "Groceries",
        "ZEPTO": "Groceries",
        "BIGBASKET": "Groceries",
        "AMAZON": "Shopping",
        "FLIPKART": "Shopping",
        "MYNTRA": "Shopping",
        "NYKAA": "Shopping",
        "MEESHO": "Shopping",
        "NETFLIX": "Entertainment",
        "SPOTIFY": "Entertainment",
        "HOTSTAR": "Entertainment",
        "UBER": "Transport",
        "OLA": "Transport",
        "RAPIDO": "Transport",
        "PHONEPE": "Transfers",
        "PAYTM": "Transfers",
        "GOOGLE PAY": "Transfers",
    }
    
    rows = [(merchant, category) for merchant, category in category_map.items()]
    cursor = conn.cursor()
    cursor.executemany(
        "INSERT OR IGNORE INTO merchant_categories (merchant_clean, category) VALUES (?, ?)",
        rows
    )
    conn.commit()
    print(f"Loaded {len(rows)} merchant categories")


def update_transaction_categories(conn):
    conn.execute("""
        UPDATE transactions
        SET category = (
            SELECT mc.category
            FROM merchant_categories mc
            WHERE mc.merchant_clean = transactions.merchant_clean
        )
        WHERE EXISTS (
            SELECT 1 FROM merchant_categories mc
            WHERE mc.merchant_clean = transactions.merchant_clean
        )
    """)
    conn.commit()
    
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM transactions WHERE category != 'Uncategorized'")
    categorized = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM transactions")
    total = cursor.fetchone()[0]
    print(f"Categorized {categorized} out of {total} transactions")


def compute_monthly_summary(conn):
    conn.execute("DELETE FROM monthly_summary")
    
    conn.execute("""
        INSERT INTO monthly_summary (year, month, month_name, total_spent, total_credited, net_cashflow, transaction_count, top_category)
        SELECT
            year,
            month,
            month_name,
            ROUND(SUM(CASE WHEN transaction_type = 'DEBIT' THEN amount_abs ELSE 0 END), 2) AS total_spent,
            ROUND(SUM(CASE WHEN transaction_type = 'CREDIT' THEN amount_abs ELSE 0 END), 2) AS total_credited,
            ROUND(SUM(CASE WHEN transaction_type = 'CREDIT' THEN amount_abs ELSE -amount_abs END), 2) AS net_cashflow,
            COUNT(*) AS transaction_count,
            (
                SELECT category
                FROM transactions t2
                WHERE t2.year = t1.year
                AND t2.month = t1.month
                AND t2.transaction_type = 'DEBIT'
                AND t2.category != 'Uncategorized'
                GROUP BY category
                ORDER BY SUM(amount_abs) DESC
                LIMIT 1
            ) AS top_category
        FROM transactions t1
        GROUP BY year, month, month_name
        ORDER BY year, month
    """)
    
    conn.commit()
    
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM monthly_summary")
    months = cursor.fetchone()[0]
    print(f"Monthly summary computed for {months} months")


def verify_database(conn):
    cursor = conn.cursor()
    
    print("\n--- Database Verification ---")
    
    cursor.execute("SELECT COUNT(*) FROM transactions")
    print(f"Total transactions: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT COUNT(*) FROM merchant_categories")
    print(f"Merchant categories: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT COUNT(*) FROM monthly_summary")
    print(f"Monthly summaries: {cursor.fetchone()[0]}")
    
    print("\nSample monthly summary:")
    cursor.execute("SELECT year, month_name, total_spent, net_cashflow, top_category FROM monthly_summary LIMIT 4")
    rows = cursor.fetchall()
    for row in rows:
        print(f"  {row[1]} {row[0]} | Spent: ₹{row[2]} | Net: ₹{row[3]} | Top: {row[4]}")


def run_pipeline():
    print("Loading data into database...")
    conn = create_database()
    load_transactions(conn)
    load_merchant_categories(conn)
    update_transaction_categories(conn)
    compute_monthly_summary(conn)
    verify_database(conn)
    conn.close()
    print("\nDatabase pipeline complete.")


if __name__ == "__main__":
    run_pipeline()