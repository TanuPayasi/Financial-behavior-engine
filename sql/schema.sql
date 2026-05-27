CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    year INTEGER,
    month INTEGER,
    month_name TEXT,
    day_of_week TEXT,
    week_of_year INTEGER,
    is_weekend INTEGER,
    merchant_raw TEXT,
    merchant_clean TEXT,
    amount REAL,
    amount_abs REAL,
    transaction_type TEXT,
    category TEXT,
    is_recurring INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS merchant_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    merchant_clean TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS monthly_summary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER,
    month INTEGER,
    month_name TEXT,
    total_spent REAL,
    total_credited REAL,
    net_cashflow REAL,
    transaction_count INTEGER,
    top_category TEXT,
    health_score REAL
);