# RevoFin | Loan portfolio and credit risk

**PostgreSQL 16 · Python · 33,595 issued loans · August 2012 to December 2019**

Should RevoFin tighten its policy for car loans? The adverse share is 4.80% for cars and 2.62% for credit cards. Restrict the comparison to the two grades well represented in both products and the difference falls to **0.04 percentage points**. The first priority is to investigate differences in portfolio composition and follow-up before changing access.

![Purpose comparison and confidence intervals](outputs/charts/purpose.png)

## Business context and objectives

RevoFin connects borrowers to lenders and earns fees, interest and partnership income. Management needs to decide where to focus servicing, whether loan pricing reflects risk and where responsible growth deserves investigation. This review measures originations, separates the frequency of adverse outcomes from their operational volume, and tests whether the initial comparison survives a change of population.

The supplied data support a historical review of issued loans. All money figures use source units because the files do not specify currency. The results describe this extract and should not be extrapolated to the entire platform.

## Evidence and data quality

Each source below ends in `_finance_revou.csv`. See [field-level audit](outputs/reports/profile.csv) for types, distinct values, missingness, padding and outlier counts.

| Source | Rows × fields | Grain and role |
|---|---:|---|
| loan | 33,595 × 18 | One row per loan, also one per observed customer ID. Source of status, purpose, terms and funding. |
| customer | 47,021 × 11 | Unique customer ID. Only 7,336 loans link. |
| loan_with_region | 270,299 × 3 | Unique loan ID. All detailed amounts and regions agree. |
| state_regions | 53 × 3 | Removing two repeated header lines leaves 51 unique state codes. |
| loan_count_by_year | 8 × 2 | One count per year. Counts sum to 270,299. |
| loan_purposes | 8 × 2 | Identical annual totals. No purpose column or independent evidence. |

**Question 1 • Which population is usable?** Detailed loans represent 12.43% of the regional file by count. Matching annual totals and regional row counts support a scale check, but there is no year field in the regional file to validate annual membership. Keep the two populations separate.

**SQL and Python method.** [Setup](sql/01_database_setup.sql) enforces unique keys in temporary tables. [Exploration](sql/02_data_exploration.sql) checks keys, missing fields, duplicate years and conflicts. [Cleaning](sql/03_data_cleaning.sql) adds verified foreign keys and preserves unmatched loans with a left join. The Python loader profiles all six files before the preparation module independently checks join cardinality. No loan was removed.

- Trim padded terms, reconcile the two month strings and year, and standardize individual and joint labels. Keep seven DIRECT_PAY records in totals. Display segment groups with at least 30 observations and rank groups with at least 200. These are reporting choices, not underwriting thresholds.
- Keep customer keys as supplied. Treat missing tenure as unknown among matches. Leave absent joint income blank. Exclude free text from analysis, including 302 missing descriptions. No salary or credit information is imputed.
- Validate funding, installment, rates and region. All recorded amounts equal funded amounts. Flag values beyond 1.5 interquartile ranges from the quartiles for review. The customer file contains 2,171 income flags. Keep them because a statistical tail alone does not establish error. Use medians and bands alongside means.
- For public summaries combine the sparse D through G grades. Grade G has seven records. Grouping conceals variation within that tail. Original records stay outside Git.

**Implication and action.** Only 21.84% of loans link to customers. The adverse share is 1.83% among matches versus 3.06% elsewhere. An inner join would understate the detailed portfolio rate by 0.96 points. Request a complete, documented crosswalk and measure linkage by cohort before using income for planning.

## 1 · What was issued and how is it performing?

[SQL 04](sql/04_business_analysis.sql) aggregates original principal and counts mutually exclusive statuses. The Python check recomputes the figures from the raw loan table. [Summary](outputs/reports/summary.csv) · [All seven statuses](outputs/reports/status.csv)

| Indicator | Result | Interpretation |
|---|---:|---|
| Original funded amount | 494,099,025 | Best available disbursement proxy. No transfer ledger. |
| Mean / median amount | 14,707.52 / 12,000 | Large loans pull the mean above the middle loan. |
| Mean / principal-weighted interest | 8.50% / 8.39% | The second measure gives more weight to larger loans. |
| Current / fully paid | 22,758 / 9,583 | Current loans still have uncertain final outcomes. |
| Explicit Default | 1 (0.003%) | Literal label only. |
| Charged Off | 936 (2.79%) | Separate from the explicit default label. |
| Adverse snapshot | 937 / 33,595 (2.79%) | Charged Off or Default divided by all detailed loans. |
| Late snapshot | 207 / 33,595 (0.62%) | 47 late by 16–30 days and 160 by 31–120 days. Grace adds 110 separate records. |
| Charge-offs among closed loans | 936 / 10,519 (8.90%) | Denominator includes only fully paid and charged-off loans. Early closures may differ from open loans. |

**Interpretation.** The same 936 charge-offs appear in both the snapshot and closed-only measures. Removing open loans makes the denominator much smaller. Neither measure estimates a fixed-horizon probability of default. The 937 adverse loans originally received 12,949,375. Their unpaid principal and recoveries are unknown, so this amount cannot be called a loss.

**Questions 2–3 • How many borrowers applied or got approved?** Applications, approvals, declines and approval rate are unavailable. Issued loans exclude people who were declined or approved but never funded. Capture application ID, submission time, decision, reason, decision time and funding linkage. Define the decision rate as approvals divided by approved plus declined applications, show pending and withdrawn separately, and track funding after approval.

**Action.** Report these status definitions side by side. Obtain dated installments and payment events before reporting cure rates, prior delinquency or migration into later buckets.

## 2 · Did the portfolio grow?

![Monthly loan issuance](outputs/charts/volume.png)

[SQL 04](sql/04_business_analysis.sql) groups months before using LAG and LEAD to expose adjacent observations. It joins both annual controls after aggregation so the totals cannot multiply. Python verifies each of 89 months and eight years. [Monthly series](outputs/reports/monthly.csv) · [Annual cohorts](outputs/reports/cohorts.csv)

**Question 11.** From 2018 to 2019 detailed issuance fell from 7,253 to 7,181 (−0.99%), yet funding grew from 109.16 million to 113.64 million (+4.10%). Average size rose around 5.14%. The broader count grew 4.87%. Coverage changed, so the detailed decline does not establish a platform slowdown. Compare full years only. 2012 begins in August.

![Closure share by year](outputs/charts/closure.png)

The 2015 cohort contributes 499 of 937 adverse loans (53.3%) on 17.1% of originations. Its observed adverse share was 8.67%, versus 0.45% for 2019. Closure was 93.10% versus 6.25%. Closure also moves irregularly, from 64.83% in 2014 to 93.10% in 2015 and 10.82% in 2016. Loan age alone may not explain this pattern.

**Action.** Have data operations verify extraction dates, sampling and status updates for 2014–2016. Rebuild performance at a common 12 months after issue using dated events and loans with sufficient follow-up. Report how many loans are excluded.

## 3 · Which purposes account for volume and risk?

**Questions 4 and 10.** Credit cards represent 30,950 loans (92.13%) and 468.57 million funded. Cars represent 2,645 and 25.53 million. This measures issued mix. Actual demand requires applications by requested purpose.

| Comparison | Car | Credit card | Difference in percentage points |
|---|---:|---:|---:|
| All grades | 127 / 2,645 | 810 / 30,950 | +2.18 |
| Grade A | 11 / 659 | 315 / 19,407 | +0.05 |
| Grade B | 28 / 808 | 495 / 11,535 | −0.83 |
| A and B combined | 39 / 1,467 | 810 / 30,942 | +0.04 |

[SQL 05](sql/05_credit_risk_analysis.sql) supplies the overall split. [SQL 06](sql/06_advanced_analysis.sql) uses GROUPING SETS for the common grades and their combined result. Python builds approximate 95% Newcombe intervals from Wilson limits. [Counts](outputs/reports/mix.csv) · [Intervals](outputs/reports/sensitivity.csv)

**Why the gap changes.** Grades C–G represent 1,178 car loans but just eight credit-card loans. Restricting to A and B removes 88 adverse car loans and zero adverse credit-card loans. This changes the question to one about a narrower group. The interval moves from +1.41 to +3.08 points overall to −0.69 to +1.01 within A and B. These intervals assume independent observations and cannot account for selective sampling or differing follow-up. A small estimated gap does not prove equal risk.

**Action.** Avoid a purpose-wide restriction. Investigate the excluded car segment separately. Compare common grades at the same age and term, then test whether additional affordability support improves repayment without reducing access.

## 4 · Where should servicing and pricing teams focus?

![Case counts versus shares](outputs/charts/grade.png)

**Questions 6–9.** [SQL 05](sql/05_credit_risk_analysis.sql) calculates event shares, late shares and principal for each dimension. [SQL 06](sql/06_advanced_analysis.sql) ranks counts and rates separately. Python independently checks group counts and weighted results. [Segments](outputs/reports/segments.csv) · [Ranks](outputs/reports/priorities.csv)

| Grade | Loans | Mean rate | Adverse | Late |
|---|---:|---:|---:|---:|
| A | 20,066 | 7.18% | 1.62% | 0.39% |
| B | 12,343 | 9.90% | 4.24% | 0.92% |
| C | 719 | 14.38% | 5.29% | 0.70% |
| D–G | 467 | 19.59% | 10.71% | 2.14% |

Grade B accounts for 55.8% of observed adverse cases and 114 of 207 late loans. Grades D–G have a higher share but only 50 adverse cases. Grade is a recorded category. Without bureau scores or grade documentation, a credit-score relationship cannot be measured.

![Grade by cohort](outputs/charts/heat.png)

**Sensitivity check.** Within each year, term and purpose combination with at least 30 loans in each of A and B, compute separate event shares. Weight each grade's shares by the same pooled counts. The 19 qualifying groups retain 19,914 A and 12,121 B loans. The gap narrows from 2.61 to 1.96 points (1.77% A versus 3.73% B). Remaining differences can reflect borrower selection or unequal follow-up. [Adjusted estimates](outputs/reports/adjusted.csv)

![Interest distribution](outputs/charts/rates.png)

![Mean pricing and adverse share by grade and year](outputs/charts/pricing.png)

Loans priced at 15% or above have 8.16% adverse status versus 1.65% below 8%. The pattern is not strictly increasing. The 8–<10% band has 3.76% versus 3.37% at 10–<15%. Risk may influence the offered rate. The data cannot show that higher rates caused repayment problems or covered losses.

**Action.** Compare collected interest and fees plus recoveries against charge-offs, servicing and funding costs by equal-age cohort before repricing. Customer balances describe broader credit holdings and cannot substitute for remaining RevoFin principal. Request posting dates, balance histories, costs, partnership payments and recoveries.

## 5 · Which borrowers receive larger loans?

![Term and loan amount](outputs/charts/term.png)

**Question 5.** The [segment query](sql/05_credit_risk_analysis.sql) uses CASE bands and a lateral list to produce comparable counts, means and medians. Each loan contributes once per applicable dimension. Never add across dimensions. Python checks term and regional totals and displays the matched subset.

- Joint loans average 19,823 versus 14,437 for individuals. Their adverse count is only eight. Selection and age may differ, so this is weak evidence for expansion.
- Among linked loans, reported individual income of 100,000 or more corresponds to mean funding of 18,273 versus 9,510 under 50,000. The adverse shares are 1.44% and 2.06%. Matched median income is 76,000. Joint income is a separate field.
- Employment length is available for 6,828 linked loans. Two years of tenure shows 17 events in 569 loans, compared with 53 in 2,660 for ten years or more. These uneven counts cannot establish an employment effect. There is no employment status, age, bureau score or monthly debt obligation field. Annual income alone cannot supply debt-to-income ratios.
- The South leads volume with 11,452 loans. The Northeast has the highest regional adverse share at 3.21%. Use geography to inspect service coverage. Avoid geographic exclusion or using tenure and home ownership as proxies for sensitive traits.
- The 60-month mean of 21,543 exceeds 13,629 at 36 months. Snapshot adverse shares are similar (2.75% and 2.79%), but only 801 of 4,577 longer loans closed versus 9,718 of 29,018 shorter loans. Closed-only charge-off shares of 15.73% and 8.34% are also subject to selection.

**Action.** Verify monthly obligations, income basis and installment schedules before testing affordability changes. Compare payment burden, take-up, subsequent distress and complaints across terms. Avoid using unusually low rates in the largest amount band as evidence that larger loans are safer.

## 6 · What should RevoFin do next?

**Questions 12–14 • Proposed tests, with no assumed benefit**

| Owner | Evidence and intervention | Decision rule |
|---|---|---|
| Servicing | 160 of 207 late loans are already 31–120 days past due. Test optional early reminders and accessible hardship support against standard service. Include all eligible borrowers and stratify by grade. | Track 30-day cures and progression to 31+ days among newly late accounts. Expand only if outcomes improve without higher complaints or disproportionate harm. |
| Credit strategy | Grade A has 20,066 loans and 1.62% adverse status. Common-grade car results also merit study. Pilot simpler document collection for otherwise eligible applicants without relaxing affordability checks. | Measure completion, approval, funding and 12-month distress against a concurrent control. Require stable affordability and positive measured contribution before expansion. |
| Analytics | The matched group underrepresents adverse cases. Issuance cannot measure rejection or fairness. | Reconcile applications through servicing, audit missingness and assess disparities with appropriately governed data. Provide review and appeal routes. Pause changes if harm appears. |

There is no predictive model here. The missing observation date, varying closure and absent event history prevent a defensible forecast target. A future model needs a documented horizon, time-based holdout, calibration checks, comparison with existing policy and a fairness review.

## Reproduce locally

The [executed notebook](notebooks/revofin_loan_analysis.ipynb), charts and aggregate tables can be reviewed without the private source files. Full reproduction requires authorized copies of the six CSVs. Keep them in `data/raw/` under the original names listed above. The processed directory is reserved for private local work. This pipeline uses temporary PostgreSQL tables and in-memory Python frames.

Use Python 3.12 and PostgreSQL 16 with a running local server and a role allowed to create a database. Run these commands from the project root. Skip createdb if using an existing private database. On Windows use `.venv\Scripts\Activate.ps1` in PowerShell instead of source.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python python/data_loading.py
createdb revofin
psql -X -d revofin -f sql/run.sql
python python/exploratory_analysis.py
python python/visualization.py
python -m jupyterlab notebooks/revofin_loan_analysis.ipynb
~~~

The psql driver runs all six scripts in one session, stops on errors and writes CSVs with client-side copy. Re-running replaces generated summaries. The Python scripts profile fields, independently prepare the data, assert agreement, estimate uncertainty with SciPy and render eight charts using pandas, NumPy, seaborn and matplotlib. The written interpretation applies to the supplied snapshot. Refresh it if inputs change.

**Publication.** The archive excludes source rows. Keep raw files, local extracts, credentials and logs out of Git. Inspect notebook outputs and staged changes before publishing.

## Conclusion

The most useful decision is to separate two priorities. Investigate the concentration of adverse outcomes in the 2015 cohort and grade B, and preserve access while testing borrower support. A product-wide tightening decision would rely on comparisons that change substantially with grade mix and follow-up.
