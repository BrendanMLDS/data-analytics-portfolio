# Data Analyst Portfolio

Five case studies on customer behavior, pricing, sales performance and lending risk. Each project starts with a business decision and includes supporting evidence.

| Industry | Project and decision | Start here |
|---|---|---|
| E-commerce | [Olist](E-Commerce/Olist) · Which sellers should the team review first after a decline in daily orders? | [Presentation](E-Commerce/Olist/deepp.pptx) · [Category gaps](E-Commerce/Olist/results/categories.csv) |
| E-commerce | [EcommerceU](E-Commerce/EcommerceU) · How much of the GMV decline came from first orders? | [Report](E-Commerce/EcommerceU/EcommerceU_Report.pdf) · [Executive slides](E-Commerce/EcommerceU/EcommerceU_Executive_Review.pptx) |
| Quick commerce | [QuickU](Quick-Commerce/QuickU) · Where should the team investigate cancellations and demand variability? | [Report](Quick-Commerce/QuickU/QuickU_Report.pdf) · [Dashboard](Quick-Commerce/QuickU/QuickU_Dashboard.html) · [Slides](Quick-Commerce/QuickU/QuickU_Presentation.pptx) |
| B2B SaaS | [PeopleU](B2B-SaaS/PeopleU) · What would narrower discounts mean for subscription revenue at fixed volume? | [Pricing review](B2B-SaaS/PeopleU/PeopleU_Pricing_Review.pdf) · [Evidence](B2B-SaaS/PeopleU/PeopleU_Aggregates.xlsx) · [Slides](B2B-SaaS/PeopleU/PeopleU_Presentation.pptx) |
| FinTech | [RevoFin](FinTech/RevoFin) · How does loan grade affect the comparison of adverse outcomes across products? | [Analysis](FinTech/RevoFin/README.md) · [Notebook](FinTech/RevoFin/notebooks/revofin_loan_analysis.ipynb) · [Executive slides](FinTech/RevoFin/RevoFin_Presentation.pptx) · [Detailed report](FinTech/RevoFin/RevoFin_Report.pptx) |

Download HTML files and open them locally in a browser. The findings describe historical data. Recovery and pricing scenarios are estimates under stated assumptions.

## Reproducing the analyses

QuickU and RevoFin include their original code, notebooks, setup instructions and aggregate outputs. Follow the README inside each project.

The Python and SQLite scripts for Olist, EcommerceU and PeopleU were reconstructed from the source CSVs and the earlier analyses. They reproduce the main findings and check them against the original presentations, reports or workbooks. They do not rebuild every exhibit. Each project contains its own analysis.py and analysis.sql. From the project directory, use Python 3.11 or later with SQLite 3.32 or later.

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
