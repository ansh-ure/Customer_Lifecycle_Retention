-- 1. Master customer lifecycle table (from data/clean/customer_lifecycle_master.csv)
CREATE TABLE IF NOT EXISTS customer_lifecycle_master (
    customer_id VARCHAR(20) PRIMARY KEY,
    joining_date DATE NOT NULL,
    location VARCHAR(50),
    acquisition_channel VARCHAR(50),
    acquisition_campaign VARCHAR(80),
    acquisition_cost NUMERIC(10, 2),
    plan VARCHAR(20),
    subscription_date DATE,
    cancellation_date DATE,
    status VARCHAR(20),
    is_churned INT,
    tenure_days INT,
    tenure_months INT,
    tenure_bucket VARCHAR(25),
    active_months INT,
    avg_logins NUMERIC(10, 2),
    total_sessions INT,
    avg_active_days NUMERIC(10, 2),
    max_features_used INT,
    total_paid_amount NUMERIC(12, 2),
    failed_payments INT,
    payment_records INT,
    ticket_count INT,
    avg_resolution_hours NUMERIC(10, 2),
    upgrades INT,
    downgrades INT,
    avg_rating NUMERIC(4, 2),
    feedback_count INT,
    cohort_month VARCHAR(10)
);

-- 2. Clean subscriptions table (from data/clean/subscriptions_clean.csv)
CREATE TABLE IF NOT EXISTS subscriptions_clean (
    customer_id VARCHAR(20) PRIMARY KEY,
    plan VARCHAR(20),
    subscription_date DATE,
    cancellation_date DATE,
    status VARCHAR(20),
    is_churned INT,
    tenure_days INT,
    tenure_months INT,
    tenure_bucket VARCHAR(25)
);

-- 3. Clean payments table (from data/clean/payments_clean.csv)
CREATE TABLE IF NOT EXISTS payments_clean (
    customer_id VARCHAR(20),
    payment_date DATE,
    monthly_charges NUMERIC(10, 2),
    payment_status VARCHAR(20)
);

-- 4. Clean plan changes table (from data/clean/plan_changes_clean.csv)
CREATE TABLE IF NOT EXISTS plan_changes_clean (
    customer_id VARCHAR(20),
    change_date DATE,
    old_plan VARCHAR(20),
    new_plan VARCHAR(20),
    change_type VARCHAR(20)
);

ALTER TABLE public.customer_lifecycle_master
    ALTER COLUMN active_months TYPE NUMERIC,
    ALTER COLUMN total_sessions TYPE NUMERIC,
    ALTER COLUMN max_features_used TYPE NUMERIC,
    ALTER COLUMN failed_payments TYPE NUMERIC,
    ALTER COLUMN payment_records TYPE NUMERIC,
    ALTER COLUMN ticket_count TYPE NUMERIC,
    ALTER COLUMN upgrades TYPE NUMERIC,
    ALTER COLUMN downgrades TYPE NUMERIC,
    ALTER COLUMN feedback_count TYPE NUMERIC;