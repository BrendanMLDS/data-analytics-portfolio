"""Reconstruction from the supplied CSVs and published analysis. No source rows are exported."""
from pathlib import Path
import argparse
import sqlite3
import pandas as pd

HERE = Path(__file__).resolve().parent
TABLES = 'users transactions transactions_items products sessions locations events vouchers payment_methods'.split()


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

    check(db.execute('SELECT count(*) FROM orders WHERE value IS NOT total_amount').fetchone()[0],
          0, 'order reconciliation')
    check(db.execute('SELECT sum(missing_session) FROM orders').fetchone()[0], 3442, 'unmatched orders')
    check(db.execute('''SELECT count(*) FROM events LEFT JOIN sessions USING(sessions_id)
                        WHERE sessions.sessions_id IS NULL''').fetchone()[0], 41712, 'unmatched events')
    annual = query('SELECT * FROM annual')
    check(annual.gmv.tolist(), [3358235000, 6466260000, 5458930000], 'completed GMV')
    check(annual.first_gmv.tolist(), [1846840000, 2394970000, 1206010000], 'first GMV')
    check(annual.new_buyers.tolist(), [1493, 2245, 2052], 'first buyers')
    buyers = query('SELECT * FROM rfm')
    # Historical score bands and first-match priority from management report page 7.
    def classify(row):
        r = 5 - sum(row.recency > v for v in (80, 220, 350, 496))
        f = min(5, row.frequency)
        m = 1 + sum(row.monetary > v for v in (110000, 485000, 2870000, 4748000))
        rules = [(r >= 4 and f >= 3 and m >= 4, 'Champions'),
                 (r >= 3 and f >= 3, 'Loyal Customers'),
                 (r >= 4 and f == 2, 'Potential Loyalists'),
                 (r == 5, 'Recent Customers'), (r == 4, 'Promising'),
                 (r == 3 and (f >= 2 or m >= 4), 'Customers Needing Attention'),
                 (r == 3, 'About to Sleep'), (f >= 3 and m >= 4, 'Cannot Lose Them'),
                 (f >= 2, 'At Risk'), (r == 2, 'Hibernating'), (True, 'Lost')]
        return next(label for match, label in rules if match)

    buyers['segment'] = [classify(row) for row in buyers.itertuples()]
    segments = buyers.groupby('segment').agg(customers=('user_id','size'), orders=('frequency','sum'),
                                             gmv=('monetary','sum'), mean_recency=('recency','mean'))
    check(segments.customers.tolist(), [447, 682, 448, 612, 375, 483, 706, 375, 657, 455, 573],
          'segment profile in alphabetical order')
    reports = dict(annual=annual, segments=segments.reset_index(),
                   retention=query('SELECT * FROM retention'), categories=query('SELECT * FROM categories'))
    for dim in ['month', 'source', 'payment_method', 'location', 'voucher']:
        reports[dim] = query(f"""SELECT yr,{dim},count(*) orders,sum(value) gmv,avg(value) aov,
            sum(seq=1) first_buyers FROM sales WHERE yr>='2020' GROUP BY yr,{dim}""")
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
