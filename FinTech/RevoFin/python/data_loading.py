"""Read only the six named exports. Share field statistics, never row samples."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'outputs/reports'
NAMES = ['loan','customer','loan_with_region','loan_count_by_year','loan_purposes','state_regions']

def load():
    return {k:pd.read_csv(ROOT/f'data/raw/{k}_finance_revou.csv',low_memory=False)
            for k in NAMES}

def profile(d):
    rows = []
    for name,frame in d.items():
        duplicates = frame.duplicated().sum()
        for field,x in frame.items():
            spaces = (x.notna() & (x != x.str.strip())).sum() if x.dtype == object else 0
            outliers = None
            if field in ['annual_inc','annual_inc_joint','loan_amount','int_rate','installment','funded_amount','avg_cur_bal','Tot_cur_bal']:
                q1,q3 = x.quantile([.25,.75])
                step = 1.5*(q3-q1)
                outliers = ((x<q1-step)|(x>q3+step)).sum()
            rows.append([name,len(frame),len(frame.columns),duplicates,field,str(x.dtype),
                         x.nunique(),x.isna().sum(),spaces,outliers])
    result = pd.DataFrame(rows,columns='source rows columns duplicate_rows field dtype distinct missing padded iqr_flags'.split())
    result.to_csv(REPORT/'profile.csv',index=False)
    return result

if __name__ == '__main__':
    print(profile(load()).to_string(index=False))
