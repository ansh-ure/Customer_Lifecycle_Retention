import os
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
os.makedirs("data", exist_ok=True)

N_CUSTOMERS = 30000
START_DATE = pd.Timestamp("2024-01-01")
END_DATE = pd.Timestamp("2026-10-31")

LOCATIONS = [
    "Bangalore", "Delhi NCR", "Mumbai", "Hyderabad",
    "Pune", "Chennai", "Kolkata", "Jaipur"
]
CHANNELS = ["Organic Search", "Paid Ads", "Referral", "Affiliate", "Social"]
CAMPAIGNS = {
    "Organic Search": ["SEO_Intent_Q1", "Blog_Lifecycle_2025"],
    "Paid Ads": ["Google_Search_Broad", "Meta_Retarget_Sub"],
    "Referral": ["User_Invite_Bonus", "Partner_Perks"],
    "Affiliate": ["Tech_Review_Aff", "Creator_Bundle"],
    "Social": ["LinkedIn_B2B_Push", "YouTube_Demo_Ads"],
}
CAC_BY_CHANNEL = {
    "Organic Search": 450,
    "Paid Ads": 1650,
    "Referral": 600,
    "Affiliate": 1100,
    "Social": 1350,
}

PLANS = {"Starter": 499, "Growth": 1299, "Scale": 2999}
PLAN_NAMES = list(PLANS.keys())
PLAN_PROBS = [0.50, 0.35, 0.15]

# 1. Customers
total_days = (END_DATE - START_DATE).days
join_offsets = rng.integers(0, total_days - 30, size=N_CUSTOMERS)
joining_dates = START_DATE + pd.to_timedelta(join_offsets, unit="D")
acq_channels = rng.choice(
    CHANNELS, size=N_CUSTOMERS, p=[0.28, 0.30, 0.16, 0.14, 0.12]
)

customers = pd.DataFrame({
    "customer_id": [f"CUST_{i:06d}" for i in range(1, N_CUSTOMERS + 1)],
    "joining_date": joining_dates,
    "location": rng.choice(
        LOCATIONS, size=N_CUSTOMERS,
        p=[0.24, 0.20, 0.16, 0.12, 0.10, 0.08, 0.05, 0.05]
    ),
    "acquisition_channel": acq_channels,
})

# 8. Marketing
campaigns = [rng.choice(CAMPAIGNS[ch]) for ch in customers["acquisition_channel"]]
base_cac = np.array([CAC_BY_CHANNEL[ch] for ch in customers["acquisition_channel"]])
cac_noise = rng.normal(1.0, 0.15, size=N_CUSTOMERS).clip(0.6, 1.5)

marketing = pd.DataFrame({
    "customer_id": customers["customer_id"],
    "acquisition_campaign": campaigns,
    "acquisition_cost": np.round(base_cac * cac_noise, 2),
})

# 2-7. Subscriptions, Plan Changes, Payments, Usage, Tickets, Feedback
initial_plans = rng.choice(PLAN_NAMES, size=N_CUSTOMERS, p=PLAN_PROBS)
subscriptions_rows = []
plan_changes_rows = []
payments_rows = []
usage_rows = []
tickets_rows = []
feedback_rows = []

ISSUE_TYPES = [
    "Billing & Invoices",
    "Technical Bug / Outage",
    "Feature / Usability Help",
    "Account & Access",
    "Cancellation / Refund",
]
FEEDBACK_TEMPLATES = {
    "Pricing": [
        "Price feels high compared to the features we use monthly.",
        "Renewal cost jumped and budget approval is getting tough.",
    ],
    "Technical": [
        "Frequent lag and occasional sync errors during peak hours.",
        "App crashes on reports and exports take too long.",
    ],
    "Usability": [
        "Setup took longer than expected and some menus feel cluttered.",
        "Hard for new team members to find key workflows quickly.",
    ],
    "Billing": [
        "Got charged twice or invoice details didn't match our plan.",
        "Payment failed even though our card limit had plenty of room.",
    ],
    "Support": [
        "Waited too long for a meaningful reply on an open ticket.",
        "Support gave generic steps without solving the root issue.",
    ],
    "Positive": [
        "Smooth experience overall and saves our team hours every week.",
        "Reliable service and helpful onboarding when we started.",
    ],
}

for idx, row in customers.iterrows():
  cid = row["customer_id"]
  j_date = row["joining_date"]
  ch = row["acquisition_channel"]
  curr_plan = initial_plans[idx]

  channel_risk = {
      "Referral": -0.35, "Organic Search": -0.15,
      "Affiliate": 0.05, "Social": 0.15, "Paid Ads": 0.25
  }[ch]
  plan_risk = {"Starter": 0.20, "Growth": -0.05, "Scale": -0.20}[curr_plan]

  max_months = max(1, (END_DATE.year - j_date.year) * 12 + (END_DATE.month - j_date.month))
  sub_start = j_date
  cancel_date = pd.NaT
  status = "active"
  churned = False

  base_logins = max(2.0, rng.normal(14 if curr_plan != "Starter" else 9, 5))
  support_prone = rng.random() < 0.28

  for m in range(max_months):
    billing_month = (j_date + pd.DateOffset(months=m)).replace(day=1)
    if billing_month > END_DATE:
      break

    tenure_months = m + 1
    early_boost = 0.045 if tenure_months <= 3 else 0.015
    churn_prob = np.clip(
        0.03 + early_boost + channel_risk * 0.04 + plan_risk * 0.04
        + (0.04 if support_prone and m >= 1 else 0),
        0.01, 0.35
    )

    # Intentional bad record (~0.4%) for Step 2 cleaning practice
    if rng.random() < 0.004:
      bad_cancel = sub_start - pd.Timedelta(days=int(rng.integers(1, 10)))
      subscriptions_rows.append({
          "customer_id": cid, "plan": curr_plan,
          "subscription_date": sub_start, "cancellation_date": bad_cancel,
          "status": "cancelled",
      })
      churned = True
      status = "cancelled"
      cancel_date = bad_cancel
      break

    if rng.random() < churn_prob:
      day_offset = int(rng.integers(1, 28))
      candidate_cancel = billing_month + pd.Timedelta(days=day_offset - 1)
      cancel_date = min(candidate_cancel, END_DATE)
      status = "cancelled"
      churned = True
      break

    if m >= 1 and rng.random() < 0.03:
      old_plan = curr_plan
      change_type = None
      if curr_plan == "Starter" and rng.random() < 0.75:
        curr_plan = "Growth"
        change_type = "Upgrade"
      elif curr_plan == "Growth":
        if rng.random() < 0.45:
          curr_plan = "Scale"
          change_type = "Upgrade"
        else:
          curr_plan = "Starter"
          change_type = "Downgrade"
      elif curr_plan == "Scale" and rng.random() < 0.65:
        curr_plan = "Growth"
        change_type = "Downgrade"

      if change_type:
        plan_changes_rows.append({
            "customer_id": cid,
            "change_date": billing_month + pd.Timedelta(days=4),
            "old_plan": old_plan,
            "new_plan": curr_plan,
            "change_type": change_type,
        })

    charge = PLANS[curr_plan]
    pay_status = "Paid" if rng.random() > 0.04 else rng.choice(["Failed", "Pending"], p=[0.7, 0.3])
    payments_rows.append({
        "customer_id": cid,
        "payment_date": billing_month + pd.Timedelta(days=2),
        "monthly_charges": charge,
        "payment_status": pay_status,
    })

    usage_mult = 0.55 if (churned or rng.random() < 0.12) else rng.uniform(0.75, 1.35)
    logins = int(max(0, round(base_logins * usage_mult)))
    sessions = int(max(0, round(logins * rng.uniform(1.1, 1.8))))
    active_days = int(np.clip(round(logins * 0.75), 0, 28))
    feature_usage = int(np.clip(round((logins / 2.5) * rng.uniform(0.6, 1.4)), 1, 25))

    usage_rows.append({
        "customer_id": cid,
        "usage_month": billing_month,
        "login_frequency": logins,
        "sessions": sessions,
        "active_days": active_days,
        "feature_usage": feature_usage,
    })

    if rng.random() < (0.14 if support_prone else 0.04):
      issue = rng.choice(ISSUE_TYPES)
      res_hours = round(float(rng.exponential(18 if not support_prone else 42)), 1)
      tickets_rows.append({
          "customer_id": cid,
          "ticket_date": billing_month + pd.Timedelta(days=int(rng.integers(1, 25))),
          "issue_type": issue,
          "resolution_time_hours": res_hours,
      })

  subscriptions_rows.append({
      "customer_id": cid,
      "plan": curr_plan,
      "subscription_date": sub_start,
      "cancellation_date": cancel_date,
      "status": status,
  })

  if rng.random() < (0.55 if churned else 0.25):
    if churned:
      rating = int(rng.choice([1, 2, 3, 4], p=[0.35, 0.35, 0.20, 0.10]))
      theme = rng.choice(
          ["Pricing", "Technical", "Usability", "Billing", "Support", "Positive"],
          p=[0.24, 0.24, 0.16, 0.14, 0.16, 0.06],
      )
    else:
      rating = int(rng.choice([2, 3, 4, 5], p=[0.08, 0.17, 0.38, 0.37]))
      theme = rng.choice(
          ["Positive", "Usability", "Pricing", "Technical", "Support"],
          p=[0.55, 0.15, 0.12, 0.10, 0.08],
      )

    fb_date = cancel_date if pd.notna(cancel_date) else END_DATE - pd.Timedelta(days=int(rng.integers(1, 45)))
    feedback_rows.append({
        "customer_id": cid,
        "feedback_date": fb_date,
        "rating": rating,
        "feedback_comment": rng.choice(FEEDBACK_TEMPLATES[theme]),
    })

datasets = {
    "customers": customers,
    "subscriptions": pd.DataFrame(subscriptions_rows),
    "payments": pd.DataFrame(payments_rows),
    "product_usage": pd.DataFrame(usage_rows),
    "support_tickets": pd.DataFrame(tickets_rows),
    "plan_changes": pd.DataFrame(plan_changes_rows),
    "customer_feedback": pd.DataFrame(feedback_rows),
    "marketing": marketing,
}

for name, df in datasets.items():
  out_path = os.path.join("data", f"{name}.csv")
  df.to_csv(out_path, index=False)
  print(f"Saved {out_path}: {len(df):,} rows")
