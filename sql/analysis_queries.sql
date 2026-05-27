-- 1. Total spending by category
SELECT 
    category,
    COUNT(*) as transaction_count,
    ROUND(SUM(amount_abs), 2) as total_spent,
    ROUND(AVG(amount_abs), 2) as avg_transaction,
    ROUND(SUM(amount_abs) * 100.0 / (SELECT SUM(amount_abs) FROM transactions WHERE transaction_type = 'DEBIT'), 2) as pct_of_total
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY category
ORDER BY total_spent DESC;


-- 2. Monthly spending trend
SELECT
    year,
    month,
    month_name,
    total_spent,
    total_credited,
    net_cashflow,
    ROUND(AVG(total_spent) OVER (ORDER BY year, month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) as rolling_3month_avg,
    ROUND((total_spent - LAG(total_spent) OVER (ORDER BY year, month)) * 100.0 / LAG(total_spent) OVER (ORDER BY year, month), 2) as mom_growth_pct
FROM monthly_summary
ORDER BY year, month;


-- 3. Top 10 merchants by total spend
SELECT
    merchant_clean,
    category,
    COUNT(*) as visits,
    ROUND(SUM(amount_abs), 2) as total_spent,
    ROUND(AVG(amount_abs), 2) as avg_spend_per_visit
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY merchant_clean, category
ORDER BY total_spent DESC
LIMIT 10;


-- 4. Weekend vs weekday spending behavior
SELECT
    CASE WHEN is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END as day_type,
    COUNT(*) as transaction_count,
    ROUND(SUM(amount_abs), 2) as total_spent,
    ROUND(AVG(amount_abs), 2) as avg_transaction_size
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY is_weekend;


-- 5. Recurring vs non recurring spend
SELECT
    CASE WHEN is_recurring = 1 THEN 'Recurring' ELSE 'One-time' END as spend_type,
    COUNT(*) as transaction_count,
    ROUND(SUM(amount_abs), 2) as total_spent,
    ROUND(AVG(amount_abs), 2) as avg_amount
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY is_recurring;


-- 6. Day of week spending pattern
SELECT
    day_of_week,
    COUNT(*) as transaction_count,
    ROUND(SUM(amount_abs), 2) as total_spent,
    ROUND(AVG(amount_abs), 2) as avg_spend
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY day_of_week
ORDER BY total_spent DESC;


-- 7. Monthly health score trend
SELECT
    month_name,
    year,
    total_spent,
    net_cashflow,
    health_score,
    RANK() OVER (ORDER BY health_score DESC) as health_rank
FROM monthly_summary
ORDER BY year, month;


-- 8. Spending in current month vs last month
SELECT
    month_name,
    year,
    total_spent,
    LAG(total_spent) OVER (ORDER BY year, month) as last_month_spent,
    ROUND(total_spent - LAG(total_spent) OVER (ORDER BY year, month), 2) as difference,
    CASE 
        WHEN total_spent > LAG(total_spent) OVER (ORDER BY year, month) THEN 'Increased'
        WHEN total_spent < LAG(total_spent) OVER (ORDER BY year, month) THEN 'Decreased'
        ELSE 'Same'
    END as trend
FROM monthly_summary
ORDER BY year, month;


-- 9. Essential vs discretionary split per month
SELECT
    t.year,
    t.month,
    t.month_name,
    ROUND(SUM(CASE WHEN t.category IN ('Groceries','Utilities','Transport','Healthcare','Education') THEN t.amount_abs ELSE 0 END), 2) as essential_spend,
    ROUND(SUM(CASE WHEN t.category IN ('Shopping','Entertainment','Food & Dining') THEN t.amount_abs ELSE 0 END), 2) as discretionary_spend,
    ROUND(SUM(CASE WHEN t.category IN ('Groceries','Utilities','Transport','Healthcare','Education') THEN t.amount_abs ELSE 0 END) * 100.0 / NULLIF(SUM(t.amount_abs), 0), 2) as essential_pct
FROM transactions t
WHERE t.transaction_type = 'DEBIT'
GROUP BY t.year, t.month, t.month_name
ORDER BY t.year, t.month;


-- 10. Merchants appearing for first time this month (new spending habits)
SELECT
    merchant_clean,
    category,
    MIN(date) as first_seen,
    COUNT(*) as total_transactions,
    ROUND(SUM(amount_abs), 2) as total_spent
FROM transactions
WHERE transaction_type = 'DEBIT'
GROUP BY merchant_clean, category
HAVING MIN(date) >= DATE('now', '-30 days')
ORDER BY first_seen DESC;