# %% Configuration and raw audit
import os, sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize
from statsmodels.tsa.holtwinters import SimpleExpSmoothing
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn import metrics as met
from sklearn.calibration import calibration_curve
import matplotlib.pyplot as plt
SEED=42
O=Path('out')
O.mkdir(exist_ok=True)
def save(name,data):
    data.to_csv(O/(name+'.csv'),index=False)
    return data
raw={}
schema=[]; dist=[]; issues=[]; audit=[]
def check(test,k,n,impact='Integrity',action='Investigate any failures'):
    issues.append([test,k,n,100*k/n,impact,action])
for name,key in zip('transactions transactions_item sessions events users products payment_method'.split(),
                    'transactions_id transaction_items_id sessions_id event_id user_id product_id payment_method_id'.split()):
    d=pd.read_csv(Path(os.getenv('QUICKU_DATA','upload'))/(name+'_qcommerce.csv'))
    raw[name]=d
    audit.append([name,*d.shape,key,d.duplicated().sum(),d[key].duplicated().sum(),d[key].isna().sum()])
    for c,x in d.items():
        if 'timestamp' in c or c=='register_date':
            z=pd.to_datetime(x,format='%Y-%m-%d %H:%M:%S.%f UTC',utc=True,errors='coerce')
            check(name+' invalid UTC',z.isna().sum(),len(x))
        else: z=x
        schema.append([name,c,str(x.dtype),str(z.dtype),x.nunique(),x.isna().sum(),100*x.isna().mean(),z.min() if z.dtype!='object' else '',z.max() if z.dtype!='object' else ''])
        if x.nunique()<100 or c in ['product_id','product name']:
            for v,n in x.value_counts(dropna=False).items():dist.append([name,c,v,n,100*n/len(x)])
    d.columns=d.columns.str.replace(' ','_')
save('schema',pd.DataFrame(schema,columns='table field raw_type parsed_type distinct missing missing_pct min max'.split()))
save('distribution',pd.DataFrame(dist,columns='table field level n pct'.split()))
print(save('audit',pd.DataFrame(audit,columns='table rows cols key duplicates duplicate_key null_key'.split())))
t,i,s,e,u,p,m=raw.values()
for child,parent,key in [('sessions','users','user_id'),('transactions','users','user_id'),('events','users','user_id'),('transactions','payment_method','payment_method_id'),('transactions_item','products','product_id'),('transactions_item','transactions','transactions_id'),('events','sessions','sessions_id'),('transactions','sessions','sessions_id')]:
    a=raw[child]
    check(child+' to '+parent,(~a[key].isin(raw[parent][key])).sum(),len(a),'Unattributed activity','Keep fact, exclude missing links from session measures')
for name,a in [('events',e),('orders',t)]:
    b=a.merge(s,on='sessions_id')
    check(name+' linked user conflict',(b.user_id_x!=b.user_id_y).sum(),len(b))
    check(name+' precedes visit',(b['timestamp' if name=='events' else 'transactions_timestamps']<b.visits_timestamps).sum(),len(b))
    check(name+' before signup',(a['timestamp' if name=='events' else 'transactions_timestamps']<a.user_id.map(u.set_index('user_id').register_date)).sum(),len(a))
check('visit before signup',(s.visits_timestamps<s.user_id.map(u.set_index('user_id').register_date)).sum(),len(s))
check('missing medium',s.traffic_medium.isna().sum(),len(s),'Instagram only','Keep source, unknown medium')
check('missing campaign name',s.traffic_name.isna().sum(),len(s),'Only CPC named','Use source and medium')
check('line math',(i.product_qty*i.product_price!=i.product_amount).sum(),len(i))
check('nonpositive price or units',((i.product_price<=0)|(i.product_qty<=0)).sum(),len(i))
check('bad status',(~t.status.isin(['completed','canceled'])).sum(),len(t))
check('duplicate session orders',t.sessions_id.duplicated().sum(),len(t))
check('duplicate SKU in order',i.duplicated(['transactions_id','product_id']).sum(),len(i))
save('event_status',pd.crosstab(e.event,e.sessions_id.map(t.set_index('sessions_id').status).fillna('no_order')).reset_index())
save('source_fields',s.groupby(['traffic_source','traffic_medium','traffic_name'],dropna=False).size().reset_index(name='sessions'))
# %% SQL backend. Use a fresh schema on PostgreSQL. Never replace existing tables.
def extract():
    if os.getenv('QUICKU_PG')=='1':
        from sqlalchemy import create_engine
        # libpq reads PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD or .pgpass
        conn=create_engine('postgresql+psycopg://').connect()
    else: conn=sqlite3.connect(':memory:')
    with conn:
        for name,d in raw.items():d.to_sql('qu_'+name,conn,index=False,if_exists='fail')
        for stmt in Path('views.sql').read_text().split(';'):
            if stmt.strip():
                if hasattr(conn,'exec_driver_sql'):conn.exec_driver_sql(stmt)
                else:conn.execute(stmt)
        save('sql_checks',pd.read_sql_query('SELECT * FROM qu_checks',conn))
        orders=pd.read_sql_query('SELECT * FROM qu_orders ORDER BY transactions_timestamps, transactions_id',conn)
        conn.commit()
    return orders
a=extract()
assert len(a)==len(t) and a.checkout_at.notna().all()
for d,c in [(a,'transactions_timestamps'),(s,'visits_timestamps'),(u,'register_date')]:
    d['dt']=pd.to_datetime(d[c],utc=True)
    d['year']=d.dt.dt.year
    d['month']=d.dt.dt.strftime('%Y-%m')
    d['quarter']=d.dt.dt.strftime('%Y')+'Q'+d.dt.dt.quarter.astype(str)
a['at']=pd.to_datetime(a.checkout_at,utc=True)
a['y']=a.cancel_flag
a['won']=1-a.y
a['gmv']=a.total_amount*a.won
a['lost_face']=a.total_amount*a.y
a['sold']=a.units*a.won
a['linked']=a.traffic_source.notna()
a['signup']=pd.to_datetime(a.register_date,utc=True)
a['tenure']=(a['at']-a.signup).dt.total_seconds()/86400
for label,mask,why,action in [
 ('missing items',a.lines.isna(),'Unknown units','Exclude from item results'),
 ('zero completed',(a.total_amount==0)&a.won.eq(1),'AOV dilution','Count as recorded, flag'),
 ('item mismatch',a.lines.notna()&a.total_amount.ne(a.item_value),'SKU allocation','Header for GMV, lines for products, verify source'),
 ('checkout after outcome',a['at']>=a.dt,'Leakage','Investigate'),
 ('negative tenure',a.tenure<0,'Chronology','Review')]:
    check(label,mask.sum(),len(a),why,action)
save('exceptions',a.loc[a.total_amount.ne(a.item_value),['transactions_id','month','status','total_amount','item_value']])
ce=e[e.event=='cancel'].merge(t,how='left',on='sessions_id')
check('cancel without order',ce.status.isna().sum(),len(ce),'Event overcount','Use header outcome only')
check('cancel time differs',ce.timestamp.ne(ce.transactions_timestamps)[ce.status.notna()].sum(),ce.status.notna().sum())
for x in [a.total_amount,i.product_qty,i.product_price,i.product_amount,u.age]:
    l,h=x.quantile([.25,.75])
    check(x.name+' outside 1.5 IQR',(~x.between(l-1.5*(h-l),h+1.5*(h-l))).sum(),len(x),'Tail observations','Keep plausible values')
save('quality',pd.DataFrame(issues,columns='check affected denominator pct impact treatment'.split()))
save('numeric',pd.concat([a[['total_amount','units','lines','tenure']].describe(),i[['product_qty','product_amount','product_price']].describe(),u.age.describe()],axis=1).T.reset_index())
# %% Denominators and reconciliation
def channels(d):
    return np.where(d.traffic_source=='Facebook','Facebook '+d.traffic_medium.fillna('?'),d.traffic_source.fillna('Unlinked'))
s['channel']=channels(s);a['channel']=channels(a)
s=s.merge(a[['sessions_id','won','y','gmv']],how='left',on='sessions_id',validate='1:1').fillna({'won':0,'y':0,'gmv':0})
def stats_table(x,keys):
    b=x.groupby(keys,observed=True).agg(orders=('y','size'),users=('user_id','nunique'),completed=('won','sum'),cancelled=('y','sum'),cancel_rate=('y','mean'),gmv=('gmv','sum'),cancel_idr=('lost_face','sum'),units=('sold','sum'))
    b['completion']=1-b.cancel_rate
    b['aov']=b.gmv/b.completed
    b['abs']=b.units/b.completed
    return b
def traffic(x,k):
    b=x.groupby(k).agg(sessions=('won','size'),active=('user_id','nunique'),linked_completed=('won','sum'),linked_cancelled=('y','sum'),linked_gmv=('gmv','sum'),conversion=('won','mean'))
    b['gmv_visit']=b.linked_gmv/b.sessions
    return b
for key in ['year','quarter','month']:
    b=stats_table(a,key).join(traffic(s,key)).join(u.groupby(key).size().rename('registered'),how='outer')
    save(key,b.reset_index())
    if key=='year':print(b.T.to_string())
# %% As-of history. Only earlier recorded outcomes qualify, even for overlapping sessions.
g=a.groupby('user_id')
h=a[['user_id','dt','status']].rename(columns={'dt':'last_time','status':'previous'})
h['prior']=g.cumcount()+1
h['bad']=g.y.cumsum()
h['good']=h.prior-h.bad
a=pd.merge_asof(a.sort_values('at'),h,left_on='at',right_on='last_time',by='user_id',allow_exact_matches=False).sort_values('dt')
a[['prior','good','bad']]=a[['prior','good','bad']].fillna(0)
a['previous']=a.previous.fillna('first')
a['risk_history']=a.bad/a.prior.clip(lower=1)
a['gap']=(a['at']-a.last_time).dt.total_seconds().div(86400).fillna(-1)
a['rate30']=30*a.prior/(30+a.tenure)
a['recent_cancel']=a.previous.eq('canceled').astype(int)
a['high']=a.total_amount.ge(150000).astype(int)
a['large']=a.lines.ge(3).astype(int)
a['established']=a.tenure.ge(180).astype(int)
a['cohort']=a.signup.dt.year
for c,f,bins in [('age_group','age',[0,24,34,44,54,100]),('tenure_band','tenure',[-1,30,90,180,365,2000]),('value_band','total_amount',[-1,49999,99999,149999,199999,500000]),('prior_bad','bad',[-1,0,1,2,100]),('qty','units',[0,1,2,4,6,100])]:
    a[c]=pd.cut(a[f],bins)
x=a[a.year>=2020].copy()
z=x[x.year==2022].copy()
for k in 'age_group location cohort previous prior_bad high large lines qty value_band payment_method channel tenure_band established linked'.split():
    save('by_'+k,stats_table(x,['year',k]).reset_index())
save('correlations',z[['y','total_amount','units','lines','bad','prior','risk_history','tenure','age']].corr(method='spearman').reset_index())
save('mix',stats_table(x,['year','previous','large']).reset_index())
save('channels',traffic(s[s.year>=2020],['year','channel']).reset_index())
# %% Customer profiles at the end of 2022 and equal-exposure cohorts
buyers=a[a.won==1]
customer=u.set_index('user_id')[['age','location','year']].join(stats_table(a,'user_id').drop(columns='users')).join(buyers.groupby('user_id').dt.max().rename('last'))
customer=customer.join(stats_table(z,'user_id')[['orders','cancelled','gmv','completed']].add_prefix('_22'))
for col in ['orders','cancelled','completed','gmv','_22orders','_22cancelled','_22completed','_22gmv']:customer[col]=customer[col].fillna(0)
customer['recency']=(pd.Timestamp('2023-01-01',tz='UTC')-customer['last']).dt.days
customer['repeat']=customer.completed>=2
customer['frequent_low']=(customer._22orders>=4)&(customer._22completed<customer._22orders*.5)
customer['multi_cancel']=customer._22cancelled>=2
c=customer
rich=c.gmv>=c.loc[c.completed>0,'gmv'].quantile(.75)
print('cut',c.loc[c.completed>0,'gmv'].quantile(.75))
c['segment']=np.select([rich&c.multi_cancel,c.multi_cancel,c.completed.eq(0),c.recency>=180,c.recency>=90,rich&(c.completed>=3),c.completed>=3,c.index.isin(u.loc[u.dt>='2022-10-01','user_id'])],
 ['Valuable at risk','Repeat cancellations','Never converted','Dormant','Lapsing','Loyal high value','Loyal regular','New buyer'],default='Occasional')
save('customers',c.reset_index())
seg=c.groupby('segment').agg(users=('orders','size'),recency=('recency','median'),frequency=('completed','mean'),mean_idr=('gmv','mean'),orders=('_22orders','sum'),completed=('_22completed','sum'),cancelled=('_22cancelled','sum'),gmv=('_22gmv','sum'),frequent_low=('frequent_low','sum'))
seg['cancel_rate']=seg.cancelled/seg.orders
save('segments',seg.reset_index())
save('concentration',c.groupby('_22cancelled').agg(users=('orders','size'),orders=('_22orders','sum'),gmv=('_22gmv','sum'),cancelled=('_22cancelled','sum')).reset_index())
def window(base,anchor):
    b=base[['user_id',anchor]].merge(buyers[['user_id','dt']].rename(columns={'dt':'buy'}))
    days=(b.buy-b[anchor]).dt.total_seconds()/86400
    result=base[base[anchor]<=pd.Timestamp('2023-01-01',tz='UTC')-pd.Timedelta(days=90)].copy()
    result['n90']=result.user_id.map(b[days.between(0,90,inclusive='left')].groupby('user_id').size()).fillna(0)
    result['repeat90']=(result.n90>=2).astype(int)
    result['buy90']=result.n90.gt(0)
    return result
def cohort_table(d,k):
    return d.groupby(k).agg(users=('user_id','size'),purchase90=('buy90','mean'),repeat90=('repeat90','mean'),orders90=('n90','mean')).reset_index()
co=window(u,'dt')
save('cohorts',cohort_table(co,'year'))
save('signup_quarter',cohort_table(co,'quarter'))
first=s.sort_values('dt').drop_duplicates('user_id')
save('first_touch',cohort_table(window(first,'dt'),['year','channel']))
firstbuy=buyers.drop_duplicates('user_id')
r=window(firstbuy,'dt')
save('retention',cohort_table(r,'quarter'))
save('retention_year',cohort_table(r,'year'))
for yr in [2020,2021]:
    ids=buyers.loc[buyers.year==yr,'user_id'].unique()
    print('return',yr,len(ids),np.isin(ids,buyers.loc[buyers.year==yr+1,'user_id']).mean())
# %% Demand at line grain and distinct order incidence
j=i.merge(p).merge(a[['transactions_id','month','year','y','won','status']])
j['sold']=j.product_qty*j.won
j['attempt_cancel']=j.product_qty*j.y
j['sales']=j.product_amount*j.won
j['void']=j.product_amount*j.y
for k in ['product_category','product_name']:
    b=j.groupby(['year',k]).agg(units=('sold','sum'),cancel_units=('attempt_cancel','sum'),gmv=('sales','sum'),cancel_value=('void','sum'))
    v=j.drop_duplicates(['transactions_id',k]).groupby(['year',k]).agg(completed=('won','sum'),cancelled=('y','sum'),cancel_rate=('y','mean'))
    save(k,b.join(v).reset_index())
q=j[(j.year==2022)&(j.won==1)]
pairs=q.merge(q,on='transactions_id',suffixes=('_a','_b'))
pairs=pairs[pairs.product_id_a<pairs.product_id_b].groupby(['product_name_a','product_name_b']).size().reset_index(name='baskets')
freq=q.product_name.value_counts()
pairs['lift']=pairs.baskets*z.won.sum()/(pairs.product_name_a.map(freq)*pairs.product_name_b.map(freq))
save('pairs',pairs.sort_values('baskets',ascending=False))
demand=j[j.year>=2020].groupby(['month','product_category'])[['sold','attempt_cancel']].sum().reset_index()
save('demand',demand)
# %% Standardisation, association tests with customer-clustered covariance
def bridge(key):
    b=stats_table(x,[key,'year'])
    left,right=[b.xs(y,level='year') for y in (2021,2022)]
    w0=left.orders/left.orders.sum(); w1=right.orders/right.orders.sum()
    return save('bridge_'+key,pd.DataFrame({'mix_pp':100*(w1-w0)*left.cancel_rate,'within_pp':100*w1*(right.cancel_rate-left.cancel_rate)}).reset_index())
print(bridge('previous'))
bridge('large')
def fit(formula,d,logit=False):
    model=smf.glm(formula,d,family=sm.families.Binomial()) if logit else smf.ols(formula,d)
    return model.fit(cov_type='cluster',cov_kwds={'groups':d.user_id})
tests=[]
def contrast(label,d,field,target='y',joint=False):
    b=fit(target+' ~ '+('C('+field+')' if joint else field),d)
    if joint:
        w=b.wald_test(np.eye(len(b.params))[1:],scalar=True,use_f=False)
        tests.append([label,len(d),d.user_id.nunique(),100*d.groupby(field)[target].mean().agg(lambda x:x.max()-x.min()),np.nan,np.nan,'chi2',len(b.params)-1,w.statistic,w.pvalue])
    else:
        tests.append([label,len(d),d.user_id.nunique(),b.params.iloc[1]*100,*list(b.conf_int().iloc[1]*100),'z',1,b.tvalues.iloc[1],b.pvalues.iloc[1]])
contrast('H1 last cancel vs completion',z[z.prior>0],'recent_cancel')
contrast('H2 IDR 150k+',z,'high')
for channel in ['Direct','Google']:
    tmp=s[(s.year==2022)&s.channel.isin([channel,'Facebook CPC'])].assign(cpc=lambda v:v.channel.eq('Facebook CPC').astype(int))
    contrast('H3 CPC vs '+channel,tmp,'cpc','won')
contrast('H4 tenure 180d+',z,'established')
for field in ['location','payment_method']:contrast('H5 '+field,z,field,joint=True)
contrast('H6 2022 vs 2021 signup',co[co.year>=2021].assign(latest=lambda v:v.year.eq(2022).astype(int)),'latest','repeat90')
contrast('3+ lines',z,'large')
tt=pd.DataFrame(tests,columns='test n clusters effect_pp low high stat df value p'.split())
tt['holm']=multipletests(tt.p,method='holm')[1]
print(save('tests',tt).to_string())
adj=fit('y ~ C(previous, Treatment("completed")) + bad + good + high + large + established + age + C(location) + C(payment_method) + C(month) + C(channel)',z,True)
save('adjusted',pd.DataFrame(dict(OR=np.exp(adj.params),low=np.exp(adj.conf_int()[0]),high=np.exp(adj.conf_int()[1]),p=adj.pvalues)).reset_index())
# %% History-only model. Checkout is the observation time. No final cart, payment or outcome event.
features=['tenure','prior','bad','good','risk_history','recent_cancel','gap','rate30']
train,val,test=[x[(x['at']>=start)&(x['at']<end)&(x.dt<end)] for start,end in [('2020','2022'),('2022','2022-07-01'),('2022-07-01','2023')]]
models={'Logistic':LogisticRegression(max_iter=1000),'Tree':DecisionTreeClassifier(max_depth=4,min_samples_leaf=100,random_state=SEED),
'Forest':RandomForestClassifier(n_estimators=150,max_depth=8,min_samples_leaf=40,random_state=SEED),
'Boost':HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=10,min_samples_leaf=80,l2_regularization=2,early_stopping=False,random_state=SEED)}
rows=[];bins=[];fitted={};thresholds={}
def evaluate(name,d,prob,cut,period):
    y=d.y; pred=prob>=cut
    tn,fp,fn,tp=met.confusion_matrix(y,pred).ravel()
    rows.append([period,name,len(y),y.mean(),cut,met.accuracy_score(y,pred),met.precision_score(y,pred,zero_division=0),met.recall_score(y,pred),met.f1_score(y,pred),met.roc_auc_score(y,prob),met.average_precision_score(y,prob),met.brier_score_loss(y,prob),prob.mean(),tn,fp,fn,tp])
    obs,est=calibration_curve(y,prob,n_bins=10,strategy='quantile')
    bins.extend([[period,name,v,o] for v,o in zip(est,obs)])
for name,clf in models.items():
    pipe=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),clf).fit(train[features],train.y)
    fitted[name]=pipe
    prob=pipe.predict_proba(val[features])[:,1]
    precision,recall,cuts=met.precision_recall_curve(val.y,prob)
    # Proposed service floor, to be revisited with actual operating costs
    ok=np.flatnonzero(precision[:-1]>=.70)
    cut=cuts[ok[0]] if len(ok) else 1.01
    thresholds[name]=cut
    evaluate(name,val,prob,cut,'validation')
cols='period model n prevalence cutoff accuracy precision recall f1 auc ap brier mean_score tn fp fn tp'.split()
rank=pd.DataFrame(rows,columns=cols).set_index('model')
best=rank.ap.idxmax()
if rank.ap.max()-rank.loc['Logistic','ap']<=.01: best='Logistic'
print('selected',best,len(train),train.y.mean())
for name,pipe in fitted.items():
    evaluate(name,test,pipe.predict_proba(test[features])[:,1],thresholds[name],'test')
for period,d in [('validation',val),('test',test)]:
    evaluate('Last cancel',d,d.recent_cancel.values,.5,period)
print(save('models',pd.DataFrame(rows,columns=cols)).round(4).to_string())
save('calibration',pd.DataFrame(bins,columns=['period','model','score','observed']))
imp=permutation_importance(fitted[best],test[features],test.y,scoring='average_precision',n_repeats=5,random_state=SEED)
save('importance',pd.DataFrame(dict(feature=features,drop=imp.importances_mean,sd=imp.importances_std)).sort_values('drop',ascending=False))
score=fitted[best].predict_proba(test[features])[:,1]
tier=np.select([score>=thresholds[best],score>=thresholds[best]/2],['High','Medium'],default='Low')
save('tiers',stats_table(test.assign(tier=tier),'tier').reset_index())
save('subgroups',stats_table(test.assign(tier=tier),['tier','previous']).reset_index())
# %% Check effect heterogeneity rather than relying on a single basket coefficient
inter=fit('y ~ C(previous, Treatment("completed")) * large + bad + good + high + established + age + C(location) + C(payment_method) + C(month) + C(channel)',z,True)
save('interaction',pd.DataFrame(dict(OR=np.exp(inter.params),low=np.exp(inter.conf_int()[0]),high=np.exp(inter.conf_int()[1]),p=inter.pvalues)).reset_index())
# %% Rolling one to three month forecasts. Evaluate both series independently.
def forecasts(hist):
    smooth=SimpleExpSmoothing(hist,initialization_method='estimated').fit().forecast(3)
    return {'Naive':np.repeat(hist[-1],3),'Seasonal':hist[-12:-9],'SES':smooth,'Blend':.5*(hist[-12:-9]+smooth)}
errors=[];future=[];vol=[]
for cat,frame in demand.groupby('product_category'):
    for field in ['sold','attempt_cancel']:
        series=frame.sort_values('month')[field].to_numpy(dtype=float)
        assert len(series)==36
        vol.append([cat,field,series[-12:].mean(),series[-12:].std(ddof=1)/series[-12:].mean(),series[-12:-9].sum()/series[-12:].sum()])
        for end in range(24,36):
            for model,values in forecasts(series[:end]).items():
                for step,yhat in enumerate(values[:36-end],1):
                    errors.append([cat,field,model,frame.month.iloc[end-1],step,series[end+step-1],yhat])
        for model,values in forecasts(series).items():
            for step,yhat in enumerate(values,1):future.append([cat,field,model,step,'2023-0'+str(step),yhat])
err=pd.DataFrame(errors,columns='category series model origin step actual estimate'.split())
err['ae']=(err.estimate-err.actual).abs()
err['se']=err.ae**2
save('backtest',err)
def evaluate_series(keys):
    b=err.groupby(keys).agg(mae=('ae','mean'),mse=('se','mean'),mean=('actual','mean'),p90=('ae',lambda v:v.quantile(.9)))
    b['rmse']=np.sqrt(b.mse);b['wape']=b.mae/b['mean']
    return b.reset_index()
save('pooled',evaluate_series(['series','model']))
save('horizon',evaluate_series(['series','model','step']))
results=save('forecast_metrics',evaluate_series(['category','series','model']))
winners=results.sort_values('wape').drop_duplicates(['category','series'])
fc=pd.DataFrame(future,columns='category series model step month forecast'.split()).merge(winners)
fc['low']=(fc.forecast-fc.p90).clip(lower=0)
fc['high']=fc.forecast+fc.p90
save('forecast',fc.round(4))
save('volatility',pd.DataFrame(vol,columns='category series mean cv q1_share'.split()).sort_values(['series','cv'],ascending=[True,False]))
# %% Trial planning. One binary observation per randomized person.
power=[]
for label,p0,delta in [('Assistance',.29,.05),('Basket',.24,.07),('Retention',.36,.06),('CPC',.065,.02)]:
    n=NormalIndPower().solve_power(abs(proportion_effectsize(p0,p0+delta)),power=.8,alpha=.05,ratio=1)
    power.append([label,p0,delta,int(np.ceil(n))])
save('power',pd.DataFrame(power,columns=['experiment','assumed_control','mde','per_arm']))
# Equal calendar windows for the registration comparison
save('matched',cohort_table(co[(co.year>=2020)&(co.dt.dt.month<=9)],'year'))
save('funnel',e[e.event=='checkout'].assign(year=lambda v:v.timestamp.str[:4],has_order=lambda v:v.sessions_id.isin(t.sessions_id),has_visit=lambda v:v.sessions_id.isin(s.sessions_id)).groupby('year').agg(checkouts=('event','size'),orders=('has_order','sum'),linked=('has_visit','sum')).reset_index())
# %% Sensitivities, including the difference between an observed first visit and an acquisition.
tests=[]
contrast('Any prior cancel vs none among returners',z[z.prior>0].assign(any_bad=lambda b:b.bad.gt(0).astype(int)),'any_bad')
ft=window(first,'dt')
for channel in ['Direct','Google']:
    for target in ['buy90','repeat90']:
        tmp=ft[(ft.year==2022)&ft.channel.isin([channel,'Facebook CPC'])].copy()
        tmp['cpc']=tmp.channel.eq('Facebook CPC').astype(int)
        tmp[target]=tmp[target].astype(int)
        contrast('First CPC vs '+channel+' '+target,tmp,'cpc',target)
extra=pd.DataFrame(tests,columns=tt.columns[:-1])
extra['holm']=multipletests(extra.p,method='holm')[1]
save('sensitivity',extra)
# KPI reconciliation in displayed units
annual=pd.read_csv(O/'year.csv').set_index('year')
recon=[]
for field,values,scale,digits in [('sessions',[21289,42604,59216],1,0),('active',[3988,8125,10856],1,0),('orders',[6667,13280,17753],1,0),('completed',[5610,9879,10721],1,0),('cancel_rate',[15.9,25.6,39.6],.01,1),('gmv',[695.4,1271.5,1225.3],1e6,1),('aov',[123961,128712,114293],1,0),('abs',[4.22,4.23,3.82],1,2)]:
    for yr,ref in enumerate(values,2020):
        actual=annual.loc[yr,field]/scale
        recon.append([yr,field,ref,actual,round(actual,digits)-ref])
save('reconciliation',pd.DataFrame(recon,columns=['year','metric','brief','calculated','rounded_difference']))
base=annual.loc[2021];end=annual.loc[2022]
change=(end.orders-base.orders)*base.completion*base.aov
conversion=end.orders*(end.completion-base.completion)*base.aov
price=end.completed*(end.aov-base.aov)
assert np.isclose(change+conversion+price,end.gmv-base.gmv)
save('gmv_bridge',pd.DataFrame({'factor':['order volume','completion','AOV'],'change_idr':[change,conversion,price]}))
save('coverage',a.groupby('year').agg(orders=('y','size'),linked=('linked','sum'),linked_share=('linked','mean')).reset_index())
save('days',a.groupby(a.dt.dt.date).agg(orders=('y','size'),cancelled=('y','sum'),completed=('won','sum'),gmv=('gmv','sum')).reset_index())
save('cancel_reasons_unavailable',pd.DataFrame({'item':['cancellation initiator','reason code','resolution time','payment error','stock status'],'observed':[False]*5}))
