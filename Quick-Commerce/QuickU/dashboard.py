# %% Build a portable offline dashboard from aggregate CSVs only
from pathlib import Path
import pandas as pd
import json
datasets={k:json.loads(pd.read_csv('out/'+k+'.csv').to_json(orient='records')) for k in ['year','month','channels','by_previous','product_category','forecast']}
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>QuickU • Performance</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1210px;padding:28px;background:#f2f6f7;color:#142f4a;font:15px/1.45 system-ui}header,.head{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}h1,h2,p{margin:0 0 10px}h1{font-size:30px}h2{font-size:18px}small,label{font-size:13px;color:#436175}b{color:#00776e}select{border:1px solid #b7cfce;padding:9px 14px;color:#142f4a;background:white;border-radius:7px;font-weight:bold}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,435px),1fr));gap:14px;margin:14px 0}article,.metric{background:white;border-radius:11px;padding:18px;overflow:auto;border:1px solid #dde8e9}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:16px 0}strong{display:block;font-size:24px;margin-top:4px}table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 5px;border-bottom:1px solid #e6eeee}th{font-size:12px;color:#486475}td:first-child,th:first-child{text-align:left}td:first-child{font-weight:600}.bar{background:linear-gradient(90deg,#dcefeb var(--w),transparent var(--w))}#summary{border-left:4px solid #008679;background:#deefed;padding:13px 17px;margin:12px 0}footer{font-size:13px;padding:15px;color:#496278}svg{width:100%}svg text{fill:#466077;font:12px system-ui}
</style>
<header><div><b>QUICKU &nbsp; / &nbsp; OPERATING REVIEW</b><h1>Completed orders and demand</h1></div><label>Reporting year &nbsp;<select id="yr"><option>2022</option><option>2021</option><option>2020</option></select></label></header>
<div id="summary"></div><div class="metrics" id="cards"></div>
<section><article><h2>Monthly orders</h2><small><b>● Completed</b> &nbsp; <span style="color:#b8432e">● Cancelled</span> &nbsp; • &nbsp; Transactions per month</small><div id="plot"></div></article>
<article><h2>Risk by previous outcome</h2><div id="prior"></div><p id="risk"></p><small>Previous means the last recorded outcome before checkout. First means no earlier recorded outcome.</small></article></section>
<section><article><h2>Visit quality</h2><div id="traffic"></div><small>Conversion uses linked completions per visit. IDR per visit excludes unmatched orders.</small></article>
<article><h2>Category performance</h2><div id="cats"></div><small>GMV in IDR millions from lines. Cancelled units are attempted demand.</small></article></section>
<article><div class="head"><h2>Historical Q1 2023 planning scenario</h2><label>Series &nbsp;<select id="series"><option value="sold">Completed units</option><option value="attempt_cancel">Cancelled units</option></select></label></div><p>Fixed forecast origin • December 2022. The reporting-year filter above does not change this panel.</p><div id="fc"></div><small>WAPE uses rolling 2022 errors. Band ± is the 90th percentile absolute error in units. Clip lower bounds at zero. No guaranteed coverage. Blend averages last year’s month and simple exponential smoothing.</small></article>
<footer>Source • Seven QuickU CSVs, UTC. GMV is completed merchandise value. No spend, margins, stock or expiry records are available. Use the report for assumptions and decision rules.</footer>
<script>
const db=DATASET;
const el=k=>document.getElementById(k), n=x=>Math.round(x).toLocaleString('en-US'), pct=x=>(100*x).toFixed(1)+'%', m=x=>(x/1e6).toFixed(1),bar=(x,s)=>'<td class="bar" style="--w:'+pct(x)+'">'+s+'</td>';
function table(id,headers,rows){el(id).innerHTML='<table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(t=>String(t).startsWith('<td')?t:'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function show(){
 const year=+el('yr').value, get=k=>db[k].filter(v=>v.year===year),a=get('year')[0];
 el('summary').textContent=year===2022?'Completed orders grew 8.5% but GMV fell 3.6% as average order value dropped 11.2%.':year===2021?'Orders nearly doubled from 2020. Cancellation rose by 9.8 percentage points.':'The first full year provides a baseline. Only December order records are available for 2019.';
 el('cards').innerHTML=[['Completed GMV',m(a.gmv)+'m IDR'],['Completed orders',n(a.completed)],['Order cancellation',pct(a.cancel_rate)],['Average order',n(a.aov)+' IDR'],['Visit conversion',pct(a.conversion)],['Registrations',n(a.registered)]].map(([k,v])=>'<div class="metric"><small>'+k+'</small><strong>'+v+'</strong></div>').join('');
 const d=db.month.filter(v=>v.month.startsWith(year)),max=Math.ceil(Math.max(...d.map(v=>Math.max(v.completed,v.cancelled)))/200)*200;
 let svg='<svg viewBox="0 0 500 198" role="img" aria-label="Monthly orders by outcome">';
 for(let i=0;i<=4;i++){let y=166-i*37;svg+='<path stroke="#dde8e9" d="M44 '+y+'h450"/><text x="39" text-anchor="end" y="'+(y+4)+'">'+n(max*i/4)+'</text>'}
 d.forEach((v,i)=>{let x=50+i*37;svg+='<text x="'+(x+12)+'" text-anchor="middle" y="187">'+'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[i]+'</text>';['completed','cancelled'].forEach((k,j)=>{let h=v[k]*148/max;svg+='<rect x="'+(x+j*13)+'" y="'+(166-h)+'" height="'+h+'" width="12" fill="'+(j?'#ce5238':'#008679')+'"><title>'+v.month+' '+k+' '+n(v[k])+'</title></rect>'})});el('plot').innerHTML=svg+'</svg>';
 table('prior',['Prior status','Orders','Cancelled','Rate'],get('by_previous').map(v=>[v.previous,n(v.orders),n(v.cancelled),bar(v.cancel_rate,pct(v.cancel_rate))]));
 el('risk').textContent=n(a.completed-a.linked_completed)+' completed orders have no linked visit in the annual comparison.';
 table('traffic',['Channel','Visits','Completed','Conversion','IDR/visit'],get('channels').sort((a,b)=>b.conversion-a.conversion).map(v=>[v.channel.replace('Organic Social','organic'),n(v.sessions),n(v.linked_completed),bar(v.conversion*3,pct(v.conversion)),n(v.gmv_visit)]));
 table('cats',['Category','Sold units','Cancel units','GMV (m)'],get('product_category').sort((a,b)=>b.gmv-a.gmv).map(v=>[v.product_category,n(v.units),n(v.cancel_units),m(v.gmv)]))
}
function forecast(){const rows=db.forecast.filter(v=>v.series===el('series').value);table('fc',['Category','Method','Jan','Feb','Mar','WAPE','Band ±'],rows.filter(v=>v.step===1).map(v=>[v.category,v.model,...rows.filter(a=>a.category===v.category).map(a=>n(a.forecast)),pct(v.wape),n(v.p90)]))}
el('yr').onchange=show;el('series').onchange=forecast;show();forecast()
</script></html>"""
Path('QuickU_Dashboard.html').write_text(html.replace('DATASET',json.dumps(datasets,allow_nan=False)),encoding='utf8')
