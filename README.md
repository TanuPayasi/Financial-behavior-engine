# Financial Behavior Analytics Engine

A personal finance analytics system that transforms raw UPI transaction exports into behavioral insights — detecting spending patterns, flagging anomalies, identifying subscription leaks, and predicting next month's savings.

Built to answer one question most expense trackers ignore: not just what you spent, but how you behave with money.

---

## Problem Statement

UPI transaction data is raw, messy, and unstructured. Merchant names like ZOMATO*ORDER78234 or UPI/123456789/Rahul are meaningless to any analytics tool out of the box. Most people either ignore this data or dump it into a basic pie chart.

This project builds a full pipeline from messy raw export to a behavioral intelligence layer that automatically cleans, classifies, and analyzes spending behavior to surface actionable financial insights.

---

## Architecture

Raw UPI Export (CSV)
        ↓
clean.py — standardize dates, amounts, merchant names using regex
        ↓
classify.py — Naive Bayes classifier for unknown merchant categorization
        ↓
load_to_db.py — SQLite database with star schema (fact + dimension tables)
        ↓
features.py — Financial Health Score, anomaly detection, savings prediction
        ↓
Dashboard (Tableau / Power BI)

---

## Key Features

Financial Health Score
A composite 0 to 100 score computed per month from savings rate (40% weight), essential vs discretionary ratio (20% weight), and subscription burden (15% weight). Gives a single number to track financial discipline over time.

Recurring Payment Detector
Identifies subscriptions by detecting merchants that charge consistent amounts on approximately 30 day intervals. Computes annual cost of each subscription to surface hidden financial leaks.

Anomaly Detection
Uses Z-score statistical method to flag months where spending in any category is more than 2 standard deviations above historical average.

Savings Predictor
Fits a linear regression on last 6 months of net cashflow to predict next month savings trajectory. Displays R-squared value alongside prediction so reliability is transparent.

Auto Merchant Categorization
Two layer system. Layer 1 uses a regex based merchant standardization map for known merchants. Layer 2 uses a Naive Bayes classifier with TF-IDF character n-grams for unknown merchants.

---

## Tech Stack

Python 3.13 — Core pipeline
Pandas — Data cleaning and transformation
NumPy — Numerical computations
SciPy — Statistical analysis and linear regression
Scikit-learn — Naive Bayes classifier and TF-IDF vectorizer
SQLite — Relational database storage
Regex — Merchant name standardization
Tableau / Power BI — Dashboard and visualization

---

## Database Schema

Three table star schema design.

transactions (fact table) — every individual transaction with cleaned fields, assigned category, and recurring payment flag

merchant_categories (dimension table) — maps each merchant to a category. Kept separate from fact table to avoid redundancy. This follows the normalization principle — the same merchant appears hundreds of times but its category never changes, so storing category in every row would be wasteful.

monthly_summary (aggregate table) — pre-computed monthly KPIs including health score, total spent, net cashflow, and top spending category.

---

## Key Insights from Analysis

Discretionary spending categories Shopping and Entertainment together account for 54% of total outflows

Weekend transactions have 13% higher average ticket size compared to weekdays suggesting impulse buying behavior on weekends

Thursday has the highest average spend per transaction at Rs 618 which correlates with pre-weekend planning behavior

April 2024 Entertainment spending was flagged as anomalous at 2.01 standard deviations above the monthly average

---

## How to Run

Clone the repo
git clone https://github.com/yourusername/financial-behavior-engine.git
cd financial-behavior-engine

Create and activate virtual environment
python -m venv venv
source venv/Scripts/activate

Install dependencies
pip install -r requirements.txt

Add your transaction CSV to data/raw/ folder

Run the full pipeline in order
python src/clean.py
python src/load_to_db.py
python src/classify.py
python src/features.py

---

## Project Structure

financial-behavior-engine/
├── data/
│   ├── raw/
│   └── processed/
├── sql/
│   ├── schema.sql
│   └── analysis_queries.sql
├── src/
│   ├── clean.py
│   ├── classify.py
│   ├── features.py
│   └── load_to_db.py
├── dashboard/
├── requirements.txt
└── README.md

---

## What I Learned

The hardest part was merchant name standardization. The same merchant appears in 15 or more different string formats in real UPI data. Building the two layer classification system with a regex map for known merchants and a Naive Bayes fallback for unknown ones was the most interesting engineering problem in this project.

One bug that caught me during testing — pandas defaults to American MM/DD/YYYY date format but Indian UPI exports use DD/MM/YYYY. This silently dropped 60% of records until I debugged it and added dayfirst=True to the date parser. It was a lesson about always validating data after each pipeline step.