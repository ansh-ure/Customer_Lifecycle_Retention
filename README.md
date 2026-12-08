# Customer Lifecycle, Retention & Revenue Quality Analytics

An end-to-end Business Analytics project built with **Python (pandas, NumPy, SciPy)**, **PostgreSQL (pgAdmin)**, and **Power BI Desktop** on a synthetic subscription dataset of **30,000 customers** across 8 relational tables (`2024-01-01` to `2026-10-31`). The project diagnoses where and why customer churn occurs, tracks cohort retention over time, evaluates product usage and plan movements, and models the revenue impact of churn reduction.

---

## 1. Problem Statement & Business Objectives

Subscription businesses often grow top-line signups or cumulative billing while quietly losing early-tenure customers and downgrading high-value accounts. This project addresses four core questions:

* **Lifecycle & Revenue Health:** How many customers are active vs. churned across plans (`Starter`, `Growth`, `Scale`), acquisition channels, and locations, and how does recurring billing scale over time?
* **Retention & Cohort Timing:** At what tenure stage (`M1 (First Month)` through `M12+`) does churn peak, and how do monthly signup cohorts retain over subsequent months (`Month 0` to `Month 23+`)?
* **Behavioral & Friction Drivers:** How do feature breadth (`max_features_used`), support ticket volume (`ticket_count`), login frequency (`avg_logins`), active days (`avg_active_days`), and ticket resolution time (`avg_resolution_hours`) differ between active and cancelled users?
* **Revenue Quality & Retention Impact:** How do upgrades compare against downgrades (`plan_changes_clean`), which channels generate the highest paid revenue, and how much revenue is recovered if churn is reduced by a target percentage?

---

## 2. How the Project Was Built (End-to-End Architecture)

1. **Synthetic Dataset Generation (Python — Jupyter Notebook):**
   * Simulated **30,000 customers** (`CUST_000001` to `CUST_000030`) across 8 relational tables: `customers`, `subscriptions`, `payments`, `product_usage`, `support_tickets`, `plan_changes`, `customer_feedback`, and `marketing`.
   * Modeled realistic churn mechanics influenced by early tenure (`<= 3` months), acquisition channel risk, plan tier, usage dips, and support friction.
2. **Data Cleaning & Feature Engineering (Python -> CSV):**
   * Standardized dates, resolved edge-case cancellation timestamps, deduplicated subscription records, computed `is_churned`, `tenure_days`, `tenure_months`, `tenure_bucket`, and `cohort_month`, and aggregated usage, payment, ticket, plan-change, and feedback metrics into `customer_lifecycle_master`.
   * Stored files under `D:\SQL_Projects\customer_lifecycle_retention\data` and `D:\SQL_Projects\customer_lifecycle_retention\data\clean` in UTF-8 CSV format.
3. **Relational Storage & SQL Analysis (PostgreSQL 19 & pgAdmin):**
   * Created database `Customer_lifecycle_db` and loaded cleaned tables (`customer_lifecycle_master`, `subscriptions_clean`, `payments_clean`, `plan_changes_clean`).
   * Ran SQL queries for churn breakdowns, cohort analysis, revenue/LTV segmentation, and RFM/usage-drop diagnostics.
4. **Interactive BI Modeling & 4-Page Dashboard (Power BI Desktop):**
   * Imported PostgreSQL tables (`'public customer_lifecycle_master'`, `'public payments_clean'`, `'public plan_changes_clean'`, `'public subscriptions_clean'`).
   * Built relationships on `customer_id`, added a disconnected `CohortAge` helper table (`0` to `24` months), created a `Churn Reduction %` What-If parameter, wrote core DAX measures (`Total Customers`, `Active Customers`, `Overall Churn %`, `Paid MRR`, `ARPU`, `Cohort Retention %`, `Est Retained Customers`, `Est Saved Monthly Revenue`), and designed four focused report pages.

---

## 3. Key Results & Quantitative Findings

Based on the current dashboard run across the **30,000-customer** dataset:

* **Headline Totals & Churn:**
  * **Total Customers:** `30K` (`30,000`) | **Active Customers:** `12K` | **Overall Churn:** `0.61` (`61%` on current unformatted decimal scale—format as `%` in Power BI).
  * **Paid MRR (Cumulative Paid Billing Measure):** `306.39M` | **ARPU:** `11.18K`.
* **Acquisition Channel Churn & Paid Revenue:**
  * Churn rate is highest on **Paid Ads** (`~0.65` / `65%`), followed by **Social** (`~0.63` / `63%`), **Affiliate** (`~0.61` / `61%`), and **Organic Search** (`~0.59` / `59%`), while **Referral** has the lowest churn (`~0.53` / `53%`).
  * In total paid amount (`total_paid_amount`), **Organic Search** leads (`~90M`), followed by **Paid Ads** (`~81M`), **Referral** (`~57M`), **Affiliate** (`~43M`), and **Social** (`~35M`).
* **Tenure & Cohort Retention:**
  * Churn drops steadily as tenure increases: highest in **`M1 (First Month)`** (`~1.00` / `100%` of first-month churn bucket), stepping down across **`M2-M3`** (`~0.73`), **`M4-M6`** (`~0.62`), **`M7-M12`** (`~0.58`), and **`M12+`** (`~0.39`).
  * Across monthly cohorts (`2024-01` onward), Month `0` starts at `1.00` (`100%`) and decays gradually across subsequent cohort ages (`0.85`–`0.92` in early months down toward `0.20`–`0.40` over extended horizons).
* **Product Usage & Support Behaviour:**
  * Customers using `0` features show the highest churn spike (`1.00`), while broader feature adoption generally aligns with lower churn across mid-range feature counts.
  * **Active** users average higher login frequency (`~11.6` vs. `~9.9` for `cancelled`) and more active days (`~8.8` vs. `~7.4` for `cancelled`).
* **Plan Movement & Retention Scenario Simulator:**
  * Plan changes show **3,499 Upgrades** vs. **2,213 Downgrades** (a net positive upgrade-to-downgrade count).
  * At a **`0.24` (`24%`)** churn reduction setting on the What-If slider, the simulator projects **`4.38K` retained customers** and **`4.56M` in estimated saved monthly revenue** (using the current formula setup).

---

## 4. Power BI Dashboard Walkthrough (4 Pages)

### Page 1: Business Overview (`Customer Lifecycle & Recurring Revenue Overview`)
Includes interactive slicers for **Plan** (`Growth`, `Scale`, `Starter`), **Acquisition Channel**, and **Location**, five top KPI cards (`Total Customers`, `Active Customers`, `Overall Churn %`, `Paid MRR`, `ARPU`), a time-series trend of paid billing, and a horizontal bar chart of churn by acquisition channel.

![Business Overview](powerbi/Business_Overview.png)

### Page 2: Retention & Cohorts (`Retention & Cohorts`)
Combines a churn-by-tenure column chart and a cohort-month churned customer trend on the left with a **Cohort Retention Heatmap Matrix** (`cohort_month` by `CohortAge` month offset) on the right.

![Retention & Cohorts](powerbi/Retention_and_Cohorts.png)

### Page 3: Customer Behaviour (`Usage Intensity, Support Friction & Churn Risk`)
Examines `Overall Churn %` across `max_features_used` and `ticket_count`, paired with a comparison of average active days, logins, and resolution hours between `active` and `cancelled` customers.

![Customer Behaviour](powerbi/Customer_Behaviour.png)

### Page 4: Revenue Quality (`Plan Movement, Revenue Quality & Retention Scenario Simulator`)
Features the interactive `Churn Reduction %` slider and scenario impact cards (`Est Retained Customers` and `Est Saved Monthly Revenue`), alongside upgrade vs. downgrade counts (`3,499` vs. `2,213`) and total paid revenue by acquisition channel.

![Revenue Quality](powerbi/Revenue_Quality.png)

---

## 5. Key Recommendations

1. **Fix First-Month Onboarding (`M1` Retention Intervention):**
   * Because first-month churn (`M1 (First Month)`) is the sharpest cliff, introduce a structured Day 1–Day 14 onboarding checklist, guided setup prompts, and early feature-activation nudges so new users adopt core features before their first renewal cycle.
2. **Rebalance Paid Acquisition Toward Higher-Retention & Higher-LTV Channels:**
   * **Paid Ads** and **Social** show higher churn than **Referral** and **Organic Search**, while **Organic Search** drives the highest cumulative paid revenue. Audit ad targeting and landing-page intent on paid channels, and expand referral incentives to bring in stickier cohorts.
3. **Trigger Proactive Nudges on Low Usage & Early Downgrade Signals:**
   * Since cancelled users exhibit lower average logins and active days—and `2,213` downgrades occur alongside `3,499` upgrades—set up automated health checks when login frequency drops or feature usage stalls, offering targeted walkthroughs or plan-fit guidance before full cancellation.
4. **Standardize Metric Definitions & Formatting Before Executive Rollout:**
   * Format percentage measures (`Overall Churn %`, `Cohort Retention %`, and the `Churn Reduction %` parameter) as `%`, sort `cohort_month` chronologically on all time/cohort axes, and distinguish **Cumulative Paid Revenue** from **Current Monthly MRR** so stakeholders interpret every KPI unambiguously.

---

## 6. Repository Structure

```text
customer_lifecycle_retention/
├── data/
│   └── *.csv                    # Raw generated datasets (8 tables)
├── clean_data/
│       ├── customer_lifecycle_master.csv
│       ├── subscriptions_clean.csv
│       ├── payments_clean.csv
│       └── plan_changes_clean.csv
├── sql/                         # PostgreSQL schema & analysis scripts
├── powerbi/
│   └── customer_lifecycle_dashboard.pbix
└── README.md
