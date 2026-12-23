# QuickU | Historical analytics project

Start with QuickU_Report.pdf. Open QuickU_Dashboard.html locally in a JavaScript-enabled browser. The year selector controls business and acquisition views. The forecast has a separate selector and a fixed December 2022 origin. All inputs are historical. The report narrative and validation checks refer to this specific snapshot.

## Run on the seven original CSVs

Use Python 3.12, a fresh virtual environment and this folder as the working directory. Put the files unchanged in upload/ or set QUICKU_DATA to their directory. The expected stems are users, sessions, events, transactions, transactions_item, products and payment_method, each followed by _qcommerce.csv. Raw files are omitted to avoid duplicating user records. The out/customers.csv and exceptions.csv outputs contain identifiers. Keep them private, including when sharing code.

```bash
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python pipeline.py
python checks.py
python charts.py
python dashboard.py
python report.py
```

Alternatively open QuickU.ipynb with a Python kernel in this directory and run the cells in order. The notebook contains the pipeline, regression checks and visualization code. It is provided with cleared outputs. The Python scripts produced the accompanying CSVs and charts. Re-running replaces generated files. Report and dashboard prose should be reviewed manually if inputs change. The dashboard is self-contained.

## SQL and Python

The default pipeline uses an in-memory SQLite database. Pandas inspects raw files and normalizes column names. SQL reduces line rows to one order, joins features and checks accounting. Pandas extracts each result and computes period metrics and strict as-of histories. Statsmodels runs tests and smoothing. Scikit-learn trains and scores the models. Dashboard data comes from aggregate CSV exports. No credentials are needed for the default run.

To load PostgreSQL instead, choose a fresh dedicated database or empty schema with create privileges. Tables and views beginning qu_ persist. Reusing these names fails by design. Use environment variables PGHOST, PGPORT, PGDATABASE and PGUSER with a secure libpq password file or PGPASSWORD supplied by your secret manager. Set QUICKU_PG=1 and run pipeline.py. Do not put credentials in a notebook. The same views.sql runs on both engines. Dates are staged as UTC strings and converted explicitly after extraction. Example after loading:

```python
from sqlalchemy import create_engine, text
import pandas as pd
engine = create_engine("postgresql+psycopg://")
with engine.connect() as connection:
    checks = pd.read_sql_query(text("SELECT * FROM qu_checks"), connection)
    monthly = pd.read_sql_query(text("""
        SELECT left(transactions_timestamps, 7) AS month,
               count(*) AS orders, sum(cancel_flag) AS cancelled,
               sum(CASE WHEN status='completed' THEN total_amount ELSE 0 END) AS gmv
        FROM qu_orders GROUP BY 1 ORDER BY 1
    """), connection)
print(checks, monthly.tail())
```

Verification used the default workflow and a second load with PostgreSQL 16.2 in standalone mode via COPY. The SQL checks matched exactly. The live SQLAlchemy network connection was not exercised. PostgreSQL credentials and database setup are external. The dashboard calculations were tested in JavaScript without a browser layout review.

## Reading the outputs

- audit, schema, distribution, numeric, quality, source_fields, event_status, sql_checks, exceptions and coverage document raw checks. Distribution includes categorical and low-cardinality values. Some issues overlap. Use each indicated denominator.
- year, quarter, month and days use UTC. Active means distinct visit users. Users in order tables count distinct people ordering. Conversion uses visits that link to a completion by session ID. Sessions use visit dates, orders use outcome dates. Full-period ABS uses summed known fulfilled quantities divided by recorded completions. No units were imputed for the four missing baskets. The 2019 records are partial.
- by_* reports order metrics by dimension. Interval notation (a,b] excludes a and includes b. For value bands the boundaries are whole rupiah. mix splits previous outcome by the three-line indicator. Bridge effects are in percentage points, computed with prior-year rates for mix and new-year weights for within-group changes. They depend on the chosen grouping.
- customers contains lifetime metrics, end-of-2022 recency and _22 fields for that year. Empty recency means no completion. segments uses ordered policy rules. cohorts uses registration, retention uses the first completion and first_touch uses the first observed visit. Only fully observed windows enter 90-day metrics. First-touch outcomes can occur on another channel.
- product_category and product_name allocate line values. pairs uses unordered SKU pairs in 2022 completed orders. Lift = pair count × total completed orders / (first SKU count × second SKU count).
- tests and sensitivity report raw and Holm-adjusted p-values within each family. Zeros reflect floating-point underflow. adjusted and interaction use clustered logistic odds ratios. In interaction, multiply the main large coefficient on the odds-ratio scale by the relevant interaction factor. Correlations use Spearman ranks.
- models uses each validation cutoff frozen on test. AP is average precision. Brier is mean squared probability error. tn/fp/fn/tp refer to cancellation as positive. calibration groups use quantile bins. importance is mean reduction in AP across five permutations. The historical model assumes outcomes are available at their recorded timestamp. It excludes the final cart and payment, ignores the cancel event and does not learn intervention effects.
- demand, forecast, volatility, backtest, horizon, pooled and forecast_metrics separate sold from attempt_cancel. Seasonal copies the same month last year. SES means simple exponential smoothing. Blend averages those two. Each origin only sees prior months. WAPE is sum of absolute errors / sum of actual units. Error bands are descriptive. Do not add the cancelled series to stock requirements.
- power uses independent binary outcomes with equal allocation and illustrative rates. Recalculate on eligible customers and power GMV guardrails independently before launch.

## Calendar context

[Ramadan start, Indonesian Ministry of Religious Affairs](https://dki.kemenag.go.id/berita/pemerintah-tetapkan-ramadan-jatuh-3-april-2022-81f03) and [Idul Fitr determination, KMA 435/2022](https://jdih.kemenag.go.id/regulation-download/keputusan-menteri-agama-nomor-435-tahun-2022-tentang-tanggal-1-syawal-1443-hijriyah2022-masehi). These dates are contextual information only.
