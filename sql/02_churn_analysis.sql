-- Overall churn rate
SELECT
    COUNT(*) AS total_customers,
    SUM(is_churned) AS churned_customers,
    ROUND(100.0 * SUM(is_churned) / NULLIF(COUNT(*), 0), 2) AS overall_churn_pct
FROM customer_lifecycle_master;

-- Monthly churn rate (churned in month t / active at start of month t)
WITH months AS (
    SELECT generate_series(
        DATE '2024-01-01',
        DATE '2026-10-01',
        INTERVAL '1 month'
    )::date AS month_start
)
SELECT
    TO_CHAR(m.month_start, 'YYYY-MM') AS churn_month,
    COUNT(s.customer_id) FILTER (
        WHERE s.subscription_date < m.month_start
          AND (s.cancellation_date IS NULL OR s.cancellation_date >= m.month_start)
    ) AS active_at_start,
    COUNT(s.customer_id) FILTER (
        WHERE s.cancellation_date >= m.month_start
          AND s.cancellation_date < (m.month_start + INTERVAL '1 month')::date
    ) AS churned_in_month,
    ROUND(
        100.0 * COUNT(s.customer_id) FILTER (
            WHERE s.cancellation_date >= m.month_start
              AND s.cancellation_date < (m.month_start + INTERVAL '1 month')::date
        ) / NULLIF(
            COUNT(s.customer_id) FILTER (
                WHERE s.subscription_date < m.month_start
                  AND (s.cancellation_date IS NULL OR s.cancellation_date >= m.month_start)
            ),
            0
        ),
        2
    ) AS monthly_churn_pct
FROM months m
CROSS JOIN subscriptions_clean s
GROUP BY m.month_start
ORDER BY m.month_start;

-- Churn by subscription plan
SELECT
    plan,
    COUNT(*) AS customers,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct
FROM customer_lifecycle_master
GROUP BY plan
ORDER BY churn_pct DESC;

-- Churn by tenure bucket
SELECT
    tenure_bucket,
    COUNT(*) AS customers,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct
FROM customer_lifecycle_master
GROUP BY tenure_bucket
ORDER BY tenure_bucket;

-- Churn by acquisition channel
SELECT
    acquisition_channel,
    COUNT(*) AS customers,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct
FROM customer_lifecycle_master
GROUP BY acquisition_channel
ORDER BY churn_pct DESC;

-- Churn by usage frequency tier
WITH usage_tiered AS (
    SELECT
        customer_id,
        is_churned,
        CASE
            WHEN avg_logins < 5 THEN 'Low (<5 logins/mo)'
            WHEN avg_logins < 12 THEN 'Medium (5-11 logins/mo)'
            ELSE 'High (12+ logins/mo)'
        END AS usage_tier
    FROM customer_lifecycle_master
)
SELECT
    usage_tier,
    COUNT(*) AS customers,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct
FROM usage_tiered
GROUP BY usage_tier
ORDER BY churn_pct DESC;