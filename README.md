# Brendan Ramdani Syahrul | Data Analyst Portfolio

I use SQL, Python and Excel to investigate changes in sales, customer behavior and credit risk. These five case studies connect a business decision to the queries, calculations and evidence behind it.

## Portfolio website

Open [index.html](index.html) in a browser to explore the responsive portfolio site. It uses no build tools or dependencies; project cards link directly to the analysis and reports in this repository.

## Projects

| Case study | Finding and business decision | Explore the work |
|---|---|---|
| [EcommerceU](E-Commerce/EcommerceU) · E-commerce | First-order merchandise value fell **50%** in 2022. First-time buyers declined 8.6%, while their average order value fell 44.9%. Investigate which products new buyers chose before increasing acquisition spend. | [SQL](E-Commerce/EcommerceU/analysis.sql) · [Python](E-Commerce/EcommerceU/analysis.py) · [Excel](E-Commerce/EcommerceU/EcommerceU_Evidence.xlsx) · [Slides](E-Commerce/EcommerceU/EcommerceU_Executive_Review.pptx) |
| [Olist](E-Commerce/Olist) · Marketplace | Daily orders fell **9.7%** while average order value rose 5.1%. Ten sellers accounted for 52% of the shortfall in two categories, giving the category team a shortlist for review. | [Excel dashboard](E-Commerce/Olist/Olist_Interactive.xlsx) · [SQL](E-Commerce/Olist/analysis.sql) · [Python](E-Commerce/Olist/analysis.py) · [Category gaps](E-Commerce/Olist/results/categories.csv) · [Slides](E-Commerce/Olist/deepp.pptx) |
| [QuickU](Quick-Commerce/QuickU) · Quick commerce | Orders rose **34%** in 2022, yet completed sales fell **Rp46.2 million**. Cancellations rose from 25.6% to 39.6%. Review cancellation risk alongside basket size when planning demand. | [Excel dashboard](Quick-Commerce/QuickU/QuickU_Interactive.xlsx) · [SQL](Quick-Commerce/QuickU/views.sql) · [Notebook](Quick-Commerce/QuickU/QuickU.ipynb) · [Dashboard](Quick-Commerce/QuickU/QuickU_Dashboard.html) · [Report](Quick-Commerce/QuickU/QuickU_Report.pdf) · [Slides](Quick-Commerce/QuickU/QuickU_Presentation.pptx) |
| [PeopleU](B2B-SaaS/PeopleU) · B2B SaaS | A targeted discount would raise modeled sales by **21.9%** at unchanged volume. Test whether enough customers still buy at the higher price before scaling the offer. | [SQL](B2B-SaaS/PeopleU/analysis.sql) · [Python](B2B-SaaS/PeopleU/analysis.py) · [Excel](B2B-SaaS/PeopleU/PeopleU_Aggregates.xlsx) · [Report](B2B-SaaS/PeopleU/PeopleU_Pricing_Review.pdf) · [Slides](B2B-SaaS/PeopleU/PeopleU_Presentation.pptx) |
| [RevoFin](FinTech/RevoFin) · Lending | The gap in adverse outcomes between car and credit card loans fell from **2.18 to 0.04 percentage points** when comparing only grades A and B. Review borrower mix before tightening car loan rules. | [Excel dashboard](FinTech/RevoFin/RevoFin_Interactive.xlsx) · [PostgreSQL](FinTech/RevoFin/sql/06_advanced_analysis.sql) · [Notebook](FinTech/RevoFin/notebooks/revofin_loan_analysis.ipynb) · [Executive slides](FinTech/RevoFin/RevoFin_Presentation.pptx) · [Detailed report](FinTech/RevoFin/RevoFin_Report.pptx) |

## Interactive Excel dashboards

Download a workbook and open it in Excel. Each uses embedded summaries and works offline.

- **QuickU** — On **Explore**, filter by year, month, region and payment method. Compare a selected month with the full-year trend.
- **Olist** — On **Dashboard**, choose **Both focus categories** and change the recovery percentage in G3 to model how much of the sales gap would remain.
- **RevoFin** — On **GradeMix**, compare car and credit card loans across all grades and then within grades A and B. Change the region on **Portfolio** to repeat the comparison.

## How the analysis works

- **SQL joins and window functions** — The [EcommerceU query](E-Commerce/EcommerceU/analysis.sql) sums line items before joining orders to sessions. It ranks purchases across the full history before filtering by year so returning buyers keep their correct classification.
- **Python and pandas** — The [PeopleU model](B2B-SaaS/PeopleU/analysis.py) separates new agreements from renewals and compares five pricing policies across four sales volumes. It checks the baseline against the original workbook.
- **Statistical analysis** — The [RevoFin comparison](FinTech/RevoFin/outputs/reports/sensitivity.csv) includes confidence intervals. For grades A and B, the interval spans zero, so the data leave the direction of the risk difference uncertain.
- **Data validation** — The [QuickU checks](Quick-Commerce/QuickU/checks.py) reconcile order totals and check customer counts, cancellations and forecast coverage before reporting results.

Download the HTML dashboard and open it in a browser to use the filters.

<details>
<summary><strong>Technical notes, source files and run instructions</strong></summary>

### Reproducing the analyses

[QuickU](Quick-Commerce/QuickU/README.md) and [RevoFin](FinTech/RevoFin/README.md) include the original pipelines and notebooks. Each project README covers setup and dependencies.

For Olist, EcommerceU and PeopleU, the Python and SQLite scripts were reconstructed from the source data and checked against the earlier reports. They reproduce the central metrics and selected tables. The presentations contain additional exhibits.

Run the following commands from the relevant project folder with Python 3.11 or later and SQLite 3.32 or later.

```bash
python -m pip install pandas==2.2.3
python analysis.py /path/to/original/csv/folder
```

The scripts read the named files below, load them into an in-memory database and write summaries to results/. Historical checks are specific to the original extracts. Keep raw data outside this repository.

### Olist

Use olist_orders_dataset.csv, olist_order_items_dataset.csv, olist_products_dataset.csv, olist_customers_dataset.csv and product_category_name_translation.csv from the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

The comparison uses 89 and 92 calendar days. The seller ranking uses seller and category together. The ten largest gaps belong to ten distinct sellers and account for R$97,008 of the R$188,207 combined gap. These values describe the change from the earlier daily pace.

### EcommerceU

Use users.csv, transactions.csv, transactions_items.csv, products.csv, sessions.csv, locations.csv, events.csv, vouchers.csv and payment_methods.csv.

First purchases use all available completed orders, including December 2019. The 2020–2022 comparison retains orders with missing session matches. The RFM scores use the original January 2023 snapshot and fixed thresholds. The retention table includes months with observed purchases.

### PeopleU

Use contract.csv, leads.csv, stage.csv, funnel_new.csv, discounts.csv, discount_type.csv, industries.csv, sessions_source.csv and google_analytics.csv.

Registration cohorts and signing periods use different dates. The signing analysis ends in 2022. The renewal table includes 2023 follow-up. Scenario D raises modeled GMV by 133,833,750 source currency units at unchanged volume. The analysis does not establish the effect of price on demand. The public workbook omits individual contracts, matched renewals, lead records and browsing paths.

</details>
