import os
import numpy as np
import pandas as pd
from scipy import stats

DATA_DIR = "data"
CLEAN_DIR = os.path.join(DATA_DIR, "clean")
os.makedirs(CLEAN_DIR, exist_ok=True)
ANALYSIS_END = pd.Timestamp("2026-10-31")

# 1. Load raw CSVs
customers = pd.read_csv(f"{DATA_DIR}/customers.csv", parse_dates=["joining_date"])
subscriptions = pd.read_csv(
    f"{DATA_DIR}/subscriptions.csv",
    parse_dates=["subscription_date", "cancellation_date"],
)
payments = pd.read_csv(f"{DATA_DIR}/payments.csv", parse_dates=["payment_date"])
usage = pd.read_csv(f"{DATA_DIR}/product_usage.csv", parse_dates=["usage_month"])
tickets = pd.read_csv(f"{DATA_DIR}/support_tickets.csv", parse_dates=["ticket_date"])
plan_changes = pd.read_csv(f"{DATA_DIR}/plan_changes.csv", parse_dates=["change_date"])
feedback = pd.read_csv(f"{DATA_DIR}/customer_feedback.csv", parse_dates=["feedback_date"])
marketing = pd.read_csv(f"{DATA_DIR}/marketing.csv")

# 2. Data quality & anomaly audit
bad_dates = subscriptions[
    subscriptions["cancellation_date"].notna()
    & (subscriptions["cancellation_date"] < subscriptions["subscription_date"])
]
print(f"Anomalous rows (cancellation_date < subscription_date): {len(bad_dates)}")

# Fix anomalous cancellation dates by clamping to subscription_date
subscriptions["cancellation_date"] = np.where(
    subscriptions["cancellation_date"].notna()
    & (subscriptions["cancellation_date"] < subscriptions["subscription_date"]),
    subscriptions["subscription_date"],
    subscriptions["cancellation_date"],
)
subscriptions["cancellation_date"] = pd.to_datetime(subscriptions["cancellation_date"])

# Deduplicate subscriptions per customer (keep latest record if multiple exist)
subscriptions = (
    subscriptions.sort_values(["customer_id", "subscription_date"])
    .drop_duplicates(subset=["customer_id"], keep="last")
    .reset_index(drop=True)
)

# Standardize status and create churn flag
subscriptions["status"] = subscriptions["status"].str.strip().str.lower()
subscriptions["is_churned"] = (
    (subscriptions["status"] == "cancelled") | subscriptions["cancellation_date"].notna()
).astype(int)

# Calculate tenure in days and whole months
end_ref = subscriptions["cancellation_date"].fillna(ANALYSIS_END)
subscriptions["tenure_days"] = (end_ref - subscriptions["subscription_date"]).dt.days.clip(lower=0)
subscriptions["tenure_months"] = (
    (end_ref.dt.year - subscriptions["subscription_date"].dt.year) * 12
    + (end_ref.dt.month - subscriptions["subscription_date"].dt.month)
    + 1
).clip(lower=1)

subscriptions["tenure_bucket"] = pd.cut(
    subscriptions["tenure_months"],
    bins=[0, 1, 3, 6, 12, 100],
    labels=["M1 (First Month)", "M2-M3", "M4-M6", "M7-M12", "M12+"],
)

# 3. Aggregate behavioral & financial features per customer
usage_agg = (
    usage.groupby("customer_id", as_index=False)
    .agg(
        active_months=("usage_month", "nunique"),
        avg_logins=("login_frequency", "mean"),
        total_sessions=("sessions", "sum"),
        avg_active_days=("active_days", "mean"),
        max_features_used=("feature_usage", "max"),
    )
)

payments_agg = (
    payments.groupby("customer_id", as_index=False)
    .agg(
        total_paid_amount=(
            "monthly_charges",
            lambda s: s[payments.loc[s.index, "payment_status"] == "Paid"].sum(),
        ),
        failed_payments=("payment_status", lambda s: (s == "Failed").sum()),
        payment_records=("payment_status", "count"),
    )
)

tickets_agg = (
    tickets.groupby("customer_id", as_index=False)
    .agg(
        ticket_count=("issue_type", "count"),
        avg_resolution_hours=("resolution_time_hours", "mean"),
    )
)

changes_agg = (
    plan_changes.groupby("customer_id", as_index=False)
    .agg(
        upgrades=("change_type", lambda s: (s == "Upgrade").sum()),
        downgrades=("change_type", lambda s: (s == "Downgrade").sum()),
    )
)

feedback_agg = (
    feedback.groupby("customer_id", as_index=False)
    .agg(
        avg_rating=("rating", "mean"),
        feedback_count=("rating", "count"),
    )
)

# Master customer lifecycle table
master = (
    customers.merge(marketing, on="customer_id", how="left")
    .merge(subscriptions, on="customer_id", how="left")
    .merge(usage_agg, on="customer_id", how="left")
    .merge(payments_agg, on="customer_id", how="left")
    .merge(tickets_agg, on="customer_id", how="left")
    .merge(changes_agg, on="customer_id", how="left")
    .merge(feedback_agg, on="customer_id", how="left")
)

fill_zeros = [
    "active_months", "avg_logins", "total_sessions", "avg_active_days",
    "max_features_used", "total_paid_amount", "failed_payments",
    "payment_records", "ticket_count", "avg_resolution_hours",
    "upgrades", "downgrades", "feedback_count",
]
for col in fill_zeros:
  master[col] = master[col].fillna(0)

master["cohort_month"] = master["joining_date"].dt.to_period("M").astype(str)

# 4. Statistical tests vs. churn
# Categorical: Plan vs Churn (Chi-square)
ct_plan = pd.crosstab(master["plan"], master["is_churned"])
chi2, p_chi2, dof, _ = stats.chi2_contingency(ct_plan)
print(f"\nChi-Square (Plan vs Churn): chi2={chi2:.2f}, dof={dof}, p={p_chi2:.4e}")

# Numerical: Avg logins for Churned vs Active (Mann-Whitney U)
churn_logins = master.loc[master["is_churned"] == 1, "avg_logins"]
active_logins = master.loc[master["is_churned"] == 0, "avg_logins"]
u_stat, p_mw = stats.mannwhitneyu(churn_logins, active_logins, alternative="two-sided")
print(
    f"Mann-Whitney U (Avg Logins - Churned vs Active): U={u_stat:.1f}, p={p_mw:.4e} | "
    f"Median logins churned={churn_logins.median():.1f}, active={active_logins.median():.1f}"
)

# 5. Export cleaned datasets
master.to_csv(f"{CLEAN_DIR}/customer_lifecycle_master.csv", index=False)
subscriptions.to_csv(f"{CLEAN_DIR}/subscriptions_clean.csv", index=False)
payments.to_csv(f"{CLEAN_DIR}/payments_clean.csv", index=False)
usage.to_csv(f"{CLEAN_DIR}/product_usage_clean.csv", index=False)
tickets.to_csv(f"{CLEAN_DIR}/support_tickets_clean.csv", index=False)
plan_changes.to_csv(f"{CLEAN_DIR}/plan_changes_clean.csv", index=False)
feedback.to_csv(f"{CLEAN_DIR}/customer_feedback_clean.csv", index=False)
print("\nExported cleaned tables to data/clean/")
