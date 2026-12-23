"""Reconstruction from the supplied CSVs and published analysis. No source rows are exported."""
from pathlib import Path
import argparse
import sqlite3
import pandas as pd

HERE = Path(__file__).resolve().parent
TABLES = 'olist_orders_dataset olist_order_items_dataset olist_customers_dataset olist_products_dataset product_category_name_translation'.split()


def run(folder):
    db = sqlite3.connect(':memory:')
    for table in TABLES:
        # The discount definition file has a metadata row above its real header.
        data = pd.read_csv(folder / (table + '.csv'), encoding='utf-8-sig',
                           skiprows=int(table == 'discount_type'))
        data.to_sql(table, db, index=False)
    db.executescript((HERE / 'analysis.sql').read_text(encoding='utf-8'))

    def query(sql):
        return pd.read_sql_query(sql, db)

    def check(actual, expected, label):
        if actual != expected:
            raise ValueError(f'{label}: found {actual}, expected {expected}')

    periods = query('SELECT * FROM performance ORDER BY period')
    categories = query('SELECT * FROM category_gap ORDER BY gap DESC')
    sellers = query('SELECT * FROM priority')
    gap = categories.head(2).gap.sum()
    change = periods[['daily_gmv', 'daily_orders', 'aov']].pct_change().iloc[1]
    print(periods, categories.head(2), gap, sellers.gap.sum(), change, sep='\n')
    check((change * 100).round(1).tolist(), [-5.1, -9.7, 5.1], 'slide 5')
    check(round(gap / 1000), 188, 'category gap in thousands')
    check(sellers.seller_id.nunique(), 10, 'unique sellers')
    check(round(sellers.gap.sum() / 1000), 97, 'seller gap in thousands')
    scenarios = pd.DataFrame({'recovery': [0.25, 0.5, 1.0]})
    scenarios['incremental_gmv'] = gap * scenarios.recovery
    scenarios['growth'] = scenarios.incremental_gmv / periods.gmv.iloc[-1]
    benchmarks = []
    for start, end in [('01', '04'), ('02', '05'), ('04', '05'), ('05', '06')]:
        a, b = [pd.Timestamp(f'2018-{month}-01') for month in (start, end)]
        value = db.execute('''SELECT sum(cents)/100.0 FROM sold
            WHERE day>=? AND day<? AND category IN (SELECT DISTINCT category FROM focus)''',
                           (str(a.date()), str(b.date()))).fetchone()[0]
        benchmarks.append((a.date(), b.date(), value * 92 / (b-a).days - categories.head(2).later.sum()))
    sensitivity = pd.DataFrame(benchmarks, columns=['start', 'end_exclusive', 'gap'])
    check((sensitivity.gap/1000).round().tolist(), [227, 188, 86, 34], 'slide 14')
    reports = dict(periods=periods, categories=categories, sellers=sellers,
                   scenarios=scenarios, benchmarks=sensitivity)
    audit = query('SELECT * FROM audit')
    check(tuple(audit.iloc[0]), (775, 13591643.70, 13221498.11), 'slide 13 audit')
    check(round(sellers.gap.sum(), 2), 97007.92, 'slide 8 chart')
    reports['audit'] = audit
    reports['drivers'] = query("""SELECT period, count(distinct seller_id) sellers,
        count(*) items,sum(cents)/100.0 gmv FROM focus GROUP BY period""")
    db.close()
    output = HERE / 'results'
    output.mkdir(exist_ok=True)
    for name, frame in reports.items():
        frame.to_csv(output / f'{name}.csv', index=False)
        print(name, len(frame), 'rows')
    print('Historical checks passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory containing the original CSVs')
    run(parser.parse_args().folder)
