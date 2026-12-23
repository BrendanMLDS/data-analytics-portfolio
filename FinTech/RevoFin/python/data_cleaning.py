"""Rebuild the analytical population independently of PostgreSQL."""
import pandas as pd

def prepare(d):
    s = d['state_regions']
    s = s.loc[~s.eq(s.columns,axis=1).all(axis=1)]
    a,b = d['loan_count_by_year'],d['loan_purposes']
    assert a.sort_values('issue_year').reset_index(drop=True).equals(b.sort_values('issue_year').reset_index(drop=True))
    assert a.loan_count.sum()==len(d['loan_with_region'])
    x = (d['loan'].merge(s,on='state',how='left',validate='m:1')
         .merge(d['loan_with_region'],on='loan_id',how='left',validate='1:1',suffixes=('','_ref'))
         .merge(d['customer'][['customer_id','annual_inc','emp_length','home_ownership','addr_state']],
                on='customer_id',how='left',validate='1:1',indicator=True))
    assert x.region.eq(x.region_ref).all() and x.loan_amount.eq(x.loan_amount_ref).all()
    assert x.funded_amount.eq(x.loan_amount).all() and x.funded_amount.gt(0).all()
    assert x.int_rate.between(0,1).all() and x.installment.gt(0).all()
    x['linked'] = x['_merge'].eq('both')
    assert (x.addr_state.eq(x.state)|~x.linked).all()
    x['month'] = pd.to_datetime(x.issue_d,format='%b-%y')
    assert x.month.eq(pd.to_datetime(x.issue_date,format='%B %Y')).all()
    assert x.month.dt.year.eq(x.issue_year).all()
    x['term'] = x.term.str.strip()
    x['kind'] = x.type.str.upper().replace({'JOINT APP':'Joint','JOINT':'Joint','INDIVIDUAL':'Individual'})
    x['band'] = x.grade.where(x.grade.isin(['A','B','C']),'D-G')
    x['event'] = x.loan_status.isin(['Charged Off','Default'])
    x['late'] = x.loan_status.str.startswith('Late')
    x['closed'] = x.loan_status.isin(['Fully Paid','Charged Off'])
    return x.drop(columns=['loan_id','customer_id','description','notes','_merge'])
