-- 1. Monthly paid MRR and ARPU
WITH monthly_paid AS (
    SELECT
        DATE_TRUNC('month', payment_date)::date AS billing_month,
        COUNT(DISTINCT customer_id) AS paying_customers,
        SUM(monthly_charges) AS mrr
    FROM payments_clean
    WHERE payment_status = 'Paid'
    GROUP BY 1
)
SELECT
    TO_CHAR(billing_month, 'YYYY-MM') AS month,
    paying_customers,
    mrr,
    ROUND(mrr::numeric / NULLIF(paying_customers, 0), 2) AS arpu
FROM monthly_paid
ORDER BY month;

-- 2. Upgrade vs. downgrade MRR impact
WITH plan_prices (plan_name, price) AS (
    VALUES ('Starter', 499), ('Growth', 1299), ('Scale', 2999)
)
SELECT
    TO_CHAR(DATE_TRUNC('month', pc.change_date), 'YYYY-MM') AS change_month,
    SUM(CASE WHEN pc.change_type = 'Upgrade' THEN (np.price - op.price) ELSE 0 END) AS upgrade_mrr_gained,
    SUM(CASE WHEN pc.change_type = 'Downgrade' THEN (op.price - np.price) ELSE 0 END) AS downgrade_mrr_lost,
    SUM(np.price - op.price) AS net_plan_change_mrr
FROM plan_changes_clean pc
JOIN plan_prices op ON pc.old_plan = op.plan_name
JOIN plan_prices np ON pc.new_plan = np.plan_name
GROUP BY 1
ORDER BY 1;

-- 3. Monthly Net Revenue Retention (NRR)
WITH monthly_cust_mrr AS (
    SELECT
        DATE_TRUNC('month', payment_date)::date AS month_start,
        customer_id,
        SUM(monthly_charges) AS mrr
    FROM payments_clean
    WHERE payment_status = 'Paid'
    GROUP BY 1, 2
),
mrr_bridge AS (
    SELECT
        curr.month_start,
        COALESCE(prev.mrr, 0) AS prev_mrr,
        COALESCE(curr.mrr, 0) AS curr_mrr,
        CASE WHEN prev.mrr IS NOT NULL AND curr.mrr > prev.mrr THEN curr.mrr - prev.mrr ELSE 0 END AS expansion_mrr,
        CASE WHEN prev.mrr IS NOT NULL AND curr.mrr < prev.mrr THEN prev.mrr - curr.mrr ELSE 0 END AS contraction_mrr,
        CASE WHEN prev.mrr IS NOT NULL AND curr.mrr IS NULL THEN prev.mrr ELSE 0 END AS churned_mrr
    FROM monthly_cust_mrr curr
    FULL OUTER JOIN monthly_cust_mrr prev
      ON curr.customer_id = prev.customer_id
     AND curr.month_start = (prev.month_start + INTERVAL '1 month')::date
    WHERE prev.month_start IS NOT NULL
)
SELECT
    TO_CHAR(month_start, 'YYYY-MM') AS month,
    SUM(prev_mrr) AS starting_mrr,
    SUM(expansion_mrr) AS expansion_mrr,
    SUM(contraction_mrr) AS contraction_mrr,
    SUM(churned_mrr) AS churned_mrr,
    ROUND(
        100.0 * (SUM(prev_mrr) + SUM(expansion_mrr) - SUM(contraction_mrr) - SUM(churned_mrr))
        / NULLIF(SUM(prev_mrr), 0),
        2
    ) AS nrr_pct
FROM mrr_bridge
GROUP BY month_start
ORDER BY month_start;

-- 4. Estimated LTV by acquisition channel
WITH channel_stats AS (
    SELECT
        acquisition_channel,
        COUNT(*) AS customers,
        AVG(total_paid_amount / NULLIF(active_months, 0)) AS avg_monthly_arpu,
        AVG(is_churned::numeric) AS churn_rate
    FROM customer_lifecycle_master
    GROUP BY acquisition_channel
)
SELECT
    acquisition_channel,
    customers,
    ROUND(avg_monthly_arpu, 2) AS monthly_arpu,
    ROUND(100.0 * churn_rate, 2) AS churn_pct,
    ROUND(avg_monthly_arpu / NULLIF(churn_rate, 0), 2) AS estimated_ltv
FROM channel_stats
ORDER BY estimated_ltv DESC;

-- 5. Retention opportunity segments
SELECT
    CASE
        WHEN ticket_count >= 3 AND avg_resolution_hours > 36 THEN 'Repeated / Slow Support Friction'
        WHEN avg_logins < 5 AND tenure_months <= 2 THEN 'Low Early Usage (First ~60 Days)'
        WHEN downgrades > 0 AND is_churned = 0 THEN 'Downgraded Active (Pre-Churn Risk)'
        WHEN max_features_used < 5 THEN 'Low Feature Adoption'
        ELSE 'Standard / Healthy'
    END AS retention_segment,
    COUNT(*) AS total_users,
    SUM(is_churned) AS churned_users,
    ROUND(100.0 * AVG(is_churned), 2) AS churn_pct,
    ROUND(SUM(CASE WHEN is_churned = 1 THEN total_paid_amount / NULLIF(tenure_months, 0) ELSE 0 END), 2) AS est_lost_monthly_run_rate
FROM customer_lifecycle_master
GROUP BY 1
ORDER BY est_lost_monthly_run_rate DESC;