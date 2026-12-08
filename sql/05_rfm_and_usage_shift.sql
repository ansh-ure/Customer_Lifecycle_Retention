-- 1. RFM segmentation on customer_lifecycle_master (anchored to 2026-10-31)
WITH rfm_base AS (
    SELECT
        customer_id,
        plan,
        acquisition_channel,
        is_churned,
        (DATE '2026-10-31' - COALESCE(cancellation_date, DATE '2026-10-31')) AS recency_days,
        active_months AS frequency_months,
        total_paid_amount AS monetary_spend
    FROM customer_lifecycle_master
),
rfm_scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC, customer_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency_months ASC, customer_id ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_spend ASC, customer_id ASC) AS m_score
    FROM rfm_base
)
SELECT
    CASE
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Champions'
        WHEN r_score <= 2 AND m_score >= 3 THEN 'High-Spend At Risk'
        WHEN (r_score + f_score + m_score) >= 7 THEN 'Loyal / Core'
        ELSE 'Low-Engagement / Churned'
    END AS rfm_segment,
    COUNT(*) AS customers,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct,
    ROUND(SUM(monetary_spend), 2) AS total_revenue
FROM rfm_scored
GROUP BY 1
ORDER BY total_revenue DESC;