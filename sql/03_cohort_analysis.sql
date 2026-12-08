WITH base AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', subscription_date)::date AS cohort_month,
        DATE_TRUNC('month', COALESCE(cancellation_date, DATE '2026-10-31'))::date AS end_month
    FROM subscriptions_clean
),
months AS (
    SELECT generate_series(
        DATE '2024-01-01',
        DATE '2026-10-01',
        INTERVAL '1 month'
    )::date AS activity_month
),
cohort_activity AS (
    SELECT
        b.cohort_month,
        m.activity_month,
        ((EXTRACT(YEAR FROM m.activity_month) - EXTRACT(YEAR FROM b.cohort_month)) * 12
         + (EXTRACT(MONTH FROM m.activity_month) - EXTRACT(MONTH FROM b.cohort_month)))::int AS months_since_join,
        COUNT(DISTINCT b.customer_id) AS active_customers
    FROM base b
    LEFT JOIN months m
      ON m.activity_month >= b.cohort_month
     AND m.activity_month <= b.end_month
    GROUP BY 1, 2, 3
),
cohort_sizes AS (
    SELECT
        cohort_month,
        active_customers AS cohort_size
    FROM cohort_activity
    WHERE months_since_join = 0
)
SELECT
    TO_CHAR(ca.cohort_month, 'YYYY-MM') AS cohort_month,
    cs.cohort_size,
    ca.months_since_join,
    ca.active_customers,
    ROUND(100.0 * ca.active_customers / NULLIF(cs.cohort_size, 0), 2) AS retention_pct
FROM cohort_activity ca
JOIN cohort_sizes cs
  ON ca.cohort_month = cs.cohort_month
ORDER BY ca.cohort_month, ca.months_since_join;