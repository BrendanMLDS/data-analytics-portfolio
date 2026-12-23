"""Fail on reconciliation differences. Treat intervals as descriptive diagnostics."""
import pandas as pd
import numpy as np
from scipy.stats import binomtest
from data_loading import REPORT,load,profile
from data_cleaning import prepare

def read(name):
    return pd.read_csv(REPORT/f'{name}.csv')

def validate(x):
    s = read('summary').iloc[0]
    np.testing.assert_allclose(
        s[['loans','funded','mean_amount','median_amount','rate_pct','weighted_pct','defaults',
           'charged','late','adverse','matched','closed_charge_pct','adverse_original']],
        [len(x),x.funded_amount.sum(),x.loan_amount.mean(),x.loan_amount.median(),
         100*x.int_rate.mean(),100*np.average(x.int_rate,weights=x.funded_amount),
         x.loan_status.eq('Default').sum(),x.loan_status.eq('Charged Off').sum(),
         x.late.sum(),x.event.sum(),x.linked.sum(),
         100*x.loan_status.eq('Charged Off').sum()/x.closed.sum(),x.loc[x.event,'funded_amount'].sum()])
    for name,key,field in [('status','loan_status','loan_status'),('monthly','month_start','month'),('cohorts','yr','issue_year')]:
        sql = read(name).set_index(key)
        if name=='monthly':
            sql.index = pd.to_datetime(sql.index)
        group = x.groupby(field)
        np.testing.assert_allclose(sql.loans,group.size().loc[sql.index])
        visible = sql.funded.dropna()
        np.testing.assert_allclose(visible,group.funded_amount.sum().loc[visible.index])
        assert sql.loans.sum()==len(x)
    seg = read('segments')
    for dim,col in [('grade','band'),('purpose','purpose'),('term','term'),('region','region')]:
        rows = seg[seg.dimension==dim].set_index('label').sort_index()
        np.testing.assert_allclose(rows.events,x.groupby(col).event.sum())
        np.testing.assert_allclose(rows.loans,x.groupby(col).size())
    ab = x[x.grade.isin(['A','B'])]
    g = ab.groupby(['issue_year','term','purpose','grade']).event.agg(['size','mean']).unstack()
    valid = g['size'].fillna(0).min(axis=1)>=30
    weights = g['size'][valid].sum(axis=1)
    standardized = np.average(g['mean'][valid],axis=0,weights=weights)*100
    np.testing.assert_allclose(standardized,read('adjusted')[['a_pct','b_pct']].iloc[0])
    print('Reconciled portfolio, statuses, months, years, four segment dimensions and standardized rates.')

def purpose_test(x):
    # Newcombe interval for a difference of two independent proportions using Wilson limits.
    rows=[]
    for label,f in [('All',x),('A+B',x[x.grade.isin(['A','B'])])]:
        rates,limits=[],[]
        for purpose in ['car','credit_card']:
            z=f.loc[f.purpose==purpose,'event']
            rates.append(z.mean())
            limits.append(binomtest(int(z.sum()),len(z)).proportion_ci(method='wilson'))
        a,b=rates
        (la,ua),(lb,ub)=limits
        gap=a-b
        rows.append([label,100*a,100*b,100*gap,100*(gap-np.hypot(a-la,ub-b)),
                     100*(gap+np.hypot(ua-a,b-lb))])
    out=pd.DataFrame(rows,columns='scope car_pct card_pct gap_pp low_pp high_pp'.split())
    np.testing.assert_allclose(out.iloc[1,1:3].astype(float),read('mix').query("band=='A+B'").adverse_pct)
    out.to_csv(REPORT/'sensitivity.csv',index=False)
    return out

if __name__=='__main__':
    d=load()
    profile(d)
    x=prepare(d)
    validate(x)
    print(purpose_test(x))
