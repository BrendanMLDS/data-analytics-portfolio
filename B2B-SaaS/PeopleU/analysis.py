"""Reconstruction from the supplied CSVs and published analysis. No source rows are exported."""
from pathlib import Path
import argparse
import sqlite3
import pandas as pd

HERE = Path(__file__).resolve().parent
TABLES = 'contract leads stage funnel_new discounts discount_type industries sessions_source google_analytics'.split()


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

    check(db.execute('SELECT count(*) FROM deals WHERE net IS NOT GMV').fetchone()[0], 0, 'net GMV')
    check(db.execute('''SELECT count(*) FROM deals WHERE discount_type IS NOT NULL
          AND campaign AND reten_flag=0 AND net*10=gross*CASE yr WHEN '2021' THEN 9 ELSE 8 END''').fetchone()[0],
          442, 'eligible discounts')
    annual = query('SELECT * FROM annual')
    check(annual.gmv.tolist(), [778387500, 2052240000], 'signed GMV')
    check(annual.new_deals.tolist(), [347, 554], 'new agreements')
    funnel = query('SELECT * FROM funnel')
    check(funnel.reached.tolist(), [3397,2891,2606,2232,1805,1391,1105,901], 'stage counts')
    reports = dict(annual=annual, funnel=funnel, renewal_moves=query('SELECT * FROM renewal_moves'))
    for dim in ['campaign', 'industry', 'session_source']:
        reports['registration_' + dim] = query(f"""SELECT registered_year,{dim},count(*) leads,
            sum(last_stage>=102) qualified, sum(won) wins,avg(won) conversion,avg(pages) mean_pages,
            avg(days_to_win) mean_days_to_win,sum(new_gmv) new_gmv
            FROM prospects GROUP BY registered_year,{dim}""")
    mix = query("""SELECT yr,campaign,subscription_type,count(*) agreements,
        sum(number_of_employee) seats,sum(gross) list_gmv,sum(net) actual
        FROM deals WHERE reten_flag=0 AND yr<='2022' GROUP BY yr,campaign,subscription_type""")
    reports['new_agreements'] = mix
    basket = mix[(mix.yr == '2022') & (mix.campaign == 1)].set_index('subscription_type')
    check((basket.agreements.sum(), basket.seats.sum()), (298, 39910), '2022 campaign basket')
    # D offers half of Business and Startup seats 10% and 5% off, respectively.
    # E cuts every list price 5%, then discounts half of all seats another 5%.
    gross = basket.list_gmv
    targeted = pd.Series({'Business': .10, 'Startup': .05, 'Enterprise': 0})
    policies = pd.DataFrame({'A': gross, 'B': gross*.90, 'C': basket.actual,
                             'D': gross*(1-targeted/2), 'E': gross*.95*.975})
    check(policies.sum().round(2).tolist(),
          [764675000,688207500,611740000,745573750,708280218.75], 'fixed-volume scenarios')
    reports['package_scenarios'] = policies.rename_axis('package').reset_index()
    rows = []
    for policy, total in policies.sum().items():
        for factor in [.8, .9, 1, 1.1]:
            rows.append((policy, factor, total*factor, total*factor-basket.actual.sum()))
    reports['scenarios'] = pd.DataFrame(rows, columns=['policy','volume_factor','gmv','delta_vs_actual'])
    # Price sensitivity is a descriptive contrast, not a causal elasticity estimate.
    from math import log
    monthly = query("""SELECT substr(date,1,7) month, subscription_type, count(*) wins
                       FROM deals WHERE reten_flag=0 GROUP BY 1,2""")
    wins = monthly.pivot(index='month', columns='subscription_type', values='wins')
    prior = query("""SELECT strftime('%Y-%m',substr(leads_registered,1,7)||'-01','+1 month') month,
                     count(*) leads FROM leads GROUP BY 1""").set_index('month').leads
    contrasts = []
    for package in wins:
        for adjust in [False, True]:
            volume = wins[package] / prior.reindex(wins.index) if adjust else wins[package]
            growth = [log(volume[f'2022-{m:02d}']/volume[f'2021-{m:02d}']) for m in range(1,13)]
            for q in range(4):
                first, second, third = growth[3*q:3*q+3]
                coefficient = (first-(second+third)/2)/log(.8/.9)
                contrasts.append((package, adjust, q+1, coefficient))
    ped = pd.DataFrame(contrasts, columns=['package','adjusted','quarter','coefficient'])
    check(ped[ped.adjusted].groupby('package').coefficient.mean().round(2).tolist(),
          [-3.54, 4.33, -0.03], 'adjusted price contrasts')
    reports['price_sensitivity'] = ped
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
