# %% Historical regression checks
from pathlib import Path
import pandas as pd
import numpy as np
def load_result(key):
    return pd.read_csv(Path('out')/(key+'.csv'))
assert load_result('reconciliation').rounded_difference.eq(0).all()
assert load_result('audit').duplicate_key.sum()==0
assert len(load_result('exceptions'))==24
assert len(load_result('forecast'))==60
assert len(load_result('demand'))==360
assert len(load_result('backtest'))==2640
assert load_result('customers').user_id.nunique()==11102
assert load_result('segments').cancelled.sum()==7032
assert load_result('segments').gmv.sum()==1225336000
assert load_result('models').eval('tn+tp+fn+fp==n').all()
assert load_result('tiers').orders.sum()==6095
assert np.isclose(load_result('gmv_bridge').change_idr.sum(),-46213500)
assert np.isclose(load_result('bridge_previous')[['within_pp','mix_pp']].sum().sum(),100*(7032/17753-3401/13280))
assert load_result('forecast').query("series=='sold'").forecast.sum()==23608
print('All historical regression checks passed.')
