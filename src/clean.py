import pandas as pd
import numpy as np
import re
import os
from datetime import datetime

RAW_DATA_PATH = "data/raw/"
PROCESSED_DATA_PATH = "data/processed/"


def load_raw_data(filename):
    filepath = os.path.join(RAW_DATA_PATH, filename)
    print(f"Loading: {filepath}")
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found at {filepath}")
    
    if filename.endswith(".csv"):
        try:
            df = pd.read_csv(filepath, encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(filepath, encoding="latin-1")
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        df = pd.read_excel(filepath)
    else:
        raise ValueError("Use .csv or .xlsx only")
    
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print(f"Columns: {list(df.columns)}")
    return df


def standardize_columns(df):
    df.columns = [col.strip().lower() for col in df.columns]
    
    column_mapping = {
        "date": "date",
        "transaction date": "date",
        "txn date": "date",
        "value date": "date",
        "time": "date",
        "timestamp": "date",
        "description": "merchant_raw",
        "narration": "merchant_raw",
        "particulars": "merchant_raw",
        "remarks": "merchant_raw",
        "transaction details": "merchant_raw",
        "details": "merchant_raw",
        "merchant": "merchant_raw",
        "name": "merchant_raw",
        "amount": "amount",
        "transaction amount": "amount",
        "txn amount": "amount",
        "withdrawal amt (inr)": "amount",
        "type": "type",
        "transaction type": "type",
        "dr/cr": "type",
        "debit/credit": "type",
    }
    
    df = df.rename(columns=column_mapping)
    
    required = ["date", "merchant_raw", "amount"]
    missing = [col for col in required if col not in df.columns]
    
    if missing:
        print(f"Could not detect these columns: {missing}")
        print(f"Available: {list(df.columns)}")
    
    return df


def clean_dates(df):
    df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    
    null_dates = df["date"].isnull().sum()
    if null_dates > 0:
        print(f"{null_dates} dates could not be parsed, dropping them")
    
    df = df.dropna(subset=["date"])
    
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%B")
    df["day_of_week"] = df["date"].dt.day_name()
    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)
    df["is_weekend"] = df["date"].dt.dayofweek >= 5
    
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    return df


def clean_amounts(df):
    df["amount"] = df["amount"].astype(str)
    df["amount"] = df["amount"].str.replace(r"[₹,\s]", "", regex=True).str.strip()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    
    if "type" in df.columns:
        df["type"] = df["type"].astype(str).str.upper().str.strip()
        
        debit_keywords = ["DR", "DEBIT", "D", "WITHDRAWAL", "PURCHASE"]
        is_debit = df["type"].str.contains("|".join(debit_keywords), na=False)
        df.loc[is_debit, "amount"] = df.loc[is_debit, "amount"].abs() * -1
        
        credit_keywords = ["CR", "CREDIT", "C", "DEPOSIT"]
        is_credit = df["type"].str.contains("|".join(credit_keywords), na=False)
        df.loc[is_credit, "amount"] = df.loc[is_credit, "amount"].abs()
    
    df["transaction_type"] = np.where(df["amount"] < 0, "DEBIT", "CREDIT")
    df["amount_abs"] = df["amount"].abs()
    
    df = df.dropna(subset=["amount"])
    
    print(f"Debits: {len(df[df['transaction_type'] == 'DEBIT'])}")
    print(f"Credits: {len(df[df['transaction_type'] == 'CREDIT'])}")
    return df


def clean_merchant_names(df):
    df["merchant_raw"] = df["merchant_raw"].astype(str)
    df["merchant_clean"] = df["merchant_raw"].str.upper().str.strip()
    
    upi_prefixes = [
        r"UPI/\d+/",
        r"UPI-",
        r"POS/",
        r"NEFT/",
        r"IMPS/\d+/",
        r"P2M/\d+/",
        r"MMT/",
        r"TP[A-Z]*/",
    ]
    for prefix in upi_prefixes:
        df["merchant_clean"] = df["merchant_clean"].str.replace(prefix, "", regex=True)
    
    df["merchant_clean"] = df["merchant_clean"].str.replace(r"\*\w+", "", regex=True)
    df["merchant_clean"] = df["merchant_clean"].str.replace(r"/\d{6,}", "", regex=True)
    df["merchant_clean"] = df["merchant_clean"].str.replace(r"\d{8,}", "", regex=True)
    df["merchant_clean"] = df["merchant_clean"].str.replace(r"[^A-Z0-9\s]", " ", regex=True)
    df["merchant_clean"] = df["merchant_clean"].str.replace(r"\s+", " ", regex=True).str.strip()
    
    merchant_map = {
        r"ZOMATO.*": "ZOMATO",
        r"SWIGGY.*": "SWIGGY",
        r"AMAZON.*": "AMAZON",
        r"FLIPKART.*": "FLIPKART",
        r"NETFLIX.*": "NETFLIX",
        r"SPOTIFY.*": "SPOTIFY",
        r"HOTSTAR.*|DISNEY.*": "HOTSTAR",
        r"PHONEPE.*": "PHONEPE",
        r"PAYTM.*": "PAYTM",
        r"GPAY.*|GOOGLE PAY.*": "GOOGLE PAY",
        r"UBER.*": "UBER",
        r"OLA.*CABS.*|OLA.*RIDE.*": "OLA",
        r"RAPIDO.*": "RAPIDO",
        r"BLINKIT.*|GROFERS.*": "BLINKIT",
        r"ZEPTO.*": "ZEPTO",
        r"BIGBASKET.*": "BIGBASKET",
        r"MYNTRA.*": "MYNTRA",
        r"NYKAA.*": "NYKAA",
        r"MEESHO.*": "MEESHO",
    }
    
    for pattern, name in merchant_map.items():
        df["merchant_clean"] = df["merchant_clean"].str.replace(pattern, name, regex=True)
    
    print(f"Sample output:")
    print(df[["merchant_raw", "merchant_clean"]].head(10).to_string())
    return df


def remove_junk(df):
    initial = len(df)
    df = df.drop_duplicates()
    df = df[df["amount_abs"] > 0]
    df = df[df["merchant_clean"].str.strip() != ""]
    df = df.dropna(subset=["date", "amount", "merchant_clean"])
    print(f"Removed {initial - len(df)} bad rows. Clean rows: {len(df)}")
    return df


def save_cleaned_data(df, filename="transactions_cleaned.csv"):
    os.makedirs(PROCESSED_DATA_PATH, exist_ok=True)
    output_path = os.path.join(PROCESSED_DATA_PATH, filename)
    df.to_csv(output_path, index=False)
    print(f"Saved to: {output_path}")
    print(f"Shape: {df.shape}")


def run_cleaning_pipeline(filename):
    print("Starting cleaning pipeline...")
    df = load_raw_data(filename)
    df = standardize_columns(df)
    df = clean_dates(df)
    df = clean_amounts(df)
    df = clean_merchant_names(df)
    df = remove_junk(df)
    save_cleaned_data(df)
    print("Done.")
    return df


if __name__ == "__main__":
    df = run_cleaning_pipeline("sample_transactions.csv")