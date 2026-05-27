import pandas as pd
import numpy as np
import os

np.random.seed(42)

merchants = [
    "ZOMATO*ORDER78234", "Swiggy Internet Pvt", "AMAZON.IN/TXN9823",
    "UPI/123456789/Rahul Sharma", "NETFLIX.COM", "SPOTIFY INDIA",
    "POS/FLIPKART/TXN456", "UBER INDIA TRIP", "BLINKIT ORDER",
    "ZEPTO*GRO123", "BIGBASKET RETAIL", "MYNTRA DESIGNS",
    "UPI/987654/Mom", "PHONEPE TRANSFER", "RAPIDO RIDE",
    "NYKAA FASHION", "HOTSTAR PREMIUM", "PAYTM MERCHANT",
    "UPI/456123/College Fees", "MEESHO SUPPLY",
]

amounts = np.random.choice(
    [49, 79, 99, 129, 149, 199, 249, 299, 349, 399, 499, 599, 649, 799, 999, 1299, 1499, 1999],
    size=200
)

dates = pd.date_range(start="2024-01-01", end="2024-12-31", periods=200)

types = np.random.choice(["DR", "CR"], size=200, p=[0.85, 0.15])

df = pd.DataFrame({
    "Date": dates.strftime("%d/%m/%Y"),
    "Description": np.random.choice(merchants, size=200),
    "Amount": amounts,
    "Type": types
})

os.makedirs("data/raw", exist_ok=True)
df.to_csv("data/raw/sample_transactions.csv", index=False)
print("Sample data created: data/raw/sample_transactions.csv")
print(df.head(10))