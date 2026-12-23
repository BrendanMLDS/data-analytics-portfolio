# %% Management report. Narrative is specific to this historical snapshot.
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit,ImageReader
import pandas as pd
from pathlib import Path
for font,suffix in [('R',''),('B','-Bold')]:
    pm.registerFont(TTFont(font,str(Path(__import__('matplotlib').get_data_path())/'fonts'/'ttf'/('DejaVuSans'+suffix+'.ttf'))))
c=Canvas('QuickU_Report.pdf',pagesize=(612,842))
c.setTitle('QuickU | Protecting completed orders and GMV')
ink='#122D48';teal='#00776E';red='#B8432E';slate='#455D72';pale='#EAF4F2'
def text(x,y,string,size=10,font='R',color=ink):
    c.setFillColor(color);c.setFont(font,size);c.drawString(x,842-y,str(string))
def rect(x,y,w,h,col):
    c.setFillColor(col);c.rect(x,842-y-h,w,h,fill=1,stroke=0)
num=0
def page(section,title,lead):
    global y,num
    if num:
        print(num,round(y));c.showPage()
    num+=1
    rect(0,0,612,6,teal)
    text(38,36,'QUICKU    /    DECISION REPORT',9,'B',teal);text(385,36,section.upper(),8,'B',slate)
    text(38,76,title,min(21,534/pm.stringWidth(title,'B',1)),'B')
    y=101;para(lead,11.3,slate)
    rect(38,800,536,1,'#C6D7DB');text(38,820,'QUICKU    /    Historical planning exercise     •     UTC     /     2020–2022',8,'B',slate);text(549,820,'%02d'%num,9,'B',teal)
def para(s,size=10.1,col=ink):
    global y
    for line in simpleSplit(s,'R',size,534):
        text(38,y,line,size,'R',col);y+=size*1.43
    y+=9
def h(s):
    global y
    y+=4;text(38,y,s,12,'B',teal);y+=19
def table(labels,rows,widths=None,sz=9,height=22):
    global y
    if not widths:widths=[1]*len(labels)
    for j,row in enumerate([labels]+list(rows)):
        rect(38,y-12,536,height,ink if j==0 else ('#EDF3F6' if j%2 else '#F8FAFB'))
        x=38
        for label,w in zip(row,widths):
            wd=536*w/sum(widths);f='B' if not j or x==38 else 'R'
            size=min(sz,(wd-11)/max(1,pm.stringWidth(str(label),f,1)))
            if size<7:print('small',num,label,size)
            text(x+6,y+2,label,size,f,'white' if not j else ink);x+=wd
        y+=height
    y+=11
def chart(name):
    global y
    pic=ImageReader('figures/'+name+'.png');w,hh=pic.getSize();ht=535*hh/w
    c.drawImage(pic,38,842-y-ht,535,ht);y+=ht+20
def note(s):
    global y
    lines=simpleSplit(s,'B',10,505);ht=len(lines)*15+18
    rect(38,y-11,536,ht,pale);rect(38,y-11,3,ht,teal)
    for line in lines:text(50,y+4,line,10,'B',teal);y+=15
    y+=22
def data(k):return pd.read_csv('out/'+k+'.csv')
page('01   Executive summary','More orders, IDR 46.2 million less GMV','QuickU recorded 4,473 more transactions in 2022. Cancellations absorbed 3,631 of that increase, and customers spent less on the orders they completed.')
chart('annual')
h('Where to intervene first')
para('Offer help when a customer returns after cancelling. Of 4,535 such orders in 2022, 3,716 cancelled again. Prioritise unresolved payment, availability and delivery questions. The records cannot tell us which problem occurred.')
para('Give special attention to first baskets with three or more product lines. They cancelled 76.4% of the time, compared with 17.0% for smaller first baskets. Among customers whose last order completed, this relationship reversed.')
h('What management should approve')
table(['Decision','Evidence from 2022','First measure'],[
['Test optional checkout help','71.3% precision on flagged orders','Completions per eligible user'],
['Repair session attribution','2,068 completions lack a visit','Order-to-visit match rate'],
['Test second-order reminders','35.7% repeat within 90 days¹','Repeat completed purchases'],
['Review supply weekly','58% of sold units fell in Q1','Unit error and stock-outs']],[1.15,1.27,1.16])
para('¹ Among first-time buyers with 90 days of follow-up. GMV measures the value of completed merchandise. Fees, net revenue, contribution and profit are unavailable.',9,slate)
note('Protect both completed orders and completed GMV. A lower cancellation rate achieved by deterring good orders would fail the business objective.')
page('02   Business understanding','Judge growth by completed purchases','The original 2023 planning decision was how to grow sustainable sales while reducing cancellations and exposure to excess stock. The analysis uses the supplied historical observation window.')
h('Keep three denominators separate')
table(['Question','Measure','2022 result'],[
['Did an order complete?','Completed / recorded transactions','10,721 / 17,753 = 60.4%'],
['Did a visit convert?','Visits with a linked completion / visits','8,653 / 59,216 = 14.6%'],
['Who cancelled repeatedly?','Users with 2+ cancels / ordering users','1,817 / 9,014 = 20.2%'],
['What did buyers spend?','Completed header GMV / completions','IDR 114,293'],
['How large was a basket?','Completed units / completions','3.82 units']],[1.15,1.62,1.03],8.5)
h('Follow the application journey')
para('A visit can lead to checkout, address selection, payment and a recorded outcome. Logging is incomplete. The checkout event is much more common than the address event. Requiring every step would exclude genuine completions.')
para('In 2022, 50,695 checkout events yielded 17,753 linked order records. The other 32,942 are a separate investigation. They cannot be labelled cancellations, and their absence from the order table makes the risk model conditional on an order being recorded.')
h('Define success before changing the app')
para('Use completed orders and GMV per eligible user as decision metrics. Track order cancellation, AOV, checkout abandonment and complaints alongside them. In acquisition tests, keep assigned non-visitors in the denominator.')
para('For inventory, the measurable objective is lower forecast error for completed units. Expiry costs require stock and waste records. Keep cancelled attempts as a separate signal of customer intent.')
note('The brief’s 25.6% historical cancellation benchmark is a stress test. It gives scale to the problem but does not estimate the effect of an intervention.')
page('03   Dataset understanding','Seven files, three analytical grains','Count orders once, visits once and product quantities at line level. Aggregating items before joining them to headers prevents large baskets from inflating GMV.')
table(['Source','Rows','Fields','Unique key','Purpose'],[[r.table,f'{r.rows:,}',r.cols,r.key,purpose] for r,purpose in zip(data('audit').itertuples(),['Order outcome','Line demand','Visit attribution','Checkout timing','Registration','SKU category','Payment label'])],[1.33,.7,.52,1.6,1.1])
h('How the keys actually join')
para('Users connect to visits, events and orders through user_id. Events and orders use sessions_id. Orders connect to lines through transactions_id. Each line has its own transaction_items_id and product_id. Payment labels use payment_method_id. There is at most one recorded order per session ID.')
para('The raw files use the suffix _qcommerce. The item and payment filenames are transactions_item and payment_method. Spaces in product name, product qty, product price and product amount become underscores for SQL. The supplied status is spelled “canceled”.')
h('Types and coverage')
para('Identifiers, amounts, unit counts and age are integers. Categories are text. The four timestamp strings explicitly end in UTC and parse without failures. The schema export lists every original field, type, range, distinct count and missing percentage.')
para('Registrations start 29 November 2019. Visits, events and orders begin 1 December 2019 and run through 31 December 2022. Keep the partial 2019 history for previous outcomes and lifetime value. Use January 2020 onward for annual comparisons and forecasting.')
note('All seven primary keys are unique and populated. No exact duplicate rows were found. Missing parent sessions remain the main relationship failure.')
page('04   Data quality','One in five orders lacks a recorded visit','A left join preserves the order ledger. Traffic analysis uses the separate visit ledger so missing source information remains visible.')
table(['Issue','Affected / base','Share','Treatment'],[
['Missing order session','7,898 / 37,741','20.93%','Retain as unattributed'],
['Missing event session','35,589 / 132,777','26.80%','Keep event, flag link'],
['No medium','15,286 / 123,248','12.40%','Instagram source only'],
['No campaign name','104,483 / 123,248','84.77%','Use source and medium'],
['No lines and zero GMV','4 / 37,741','0.011%','Keep counts, flag units'],
['Header differs from lines','20 / 37,741','0.053%','Reconcile original receipts'],
['Cancel without order','49 / 11,543','0.42%','Do not create an order']],[1.39,1.05,.65,1.52])
h('Missing links are selective')
para('Of 26,247 completions across all dates, 5,962 have no matching visit. In 2022 unlinked orders cancelled at 36.2% versus 40.4% for linked orders. Dividing every completion by measured visits gives 18.1% instead of the observable 14.6%. Neither recovers the true conversion of missing sessions.')
h('What reconciles')
para('Line price × quantity always matches the recorded line amount. The 20 header discrepancies offset in aggregate, but 2022 completed line sales are IDR 70,000 below header GMV. Cancelled lines are IDR 70,000 above their headers. Do not redistribute those differences across products.')
para('No linked visit has a conflicting customer or occurs after its recorded event or order. All other tested parent keys resolve. Only Facebook CPC has campaign names, and the sole name is Facebook. No campaign-level comparisons are possible.')
note('Reconcile order IDs and session IDs at ingestion. Monitor missingness by channel where known, device, event type and week. Keep the 24 order exceptions available for source review.')
page('05   Cleaning and features','Rebuild what was known at checkout','Use order timestamps for business reporting and checkout timestamps for risk scoring. Their difference matters whenever a user has overlapping sessions.')
table(['Event','Total','Completed','Cancelled','No order'],[[r.event,f'{r[1]:,}',f'{r[2]:,}',f'{r[3]:,}',f'{r[4]:,}'] for r in data('event_status')[['event','completed','canceled','no_order']].assign(total=lambda d:d.completed+d.canceled+d.no_order)[['event','total','completed','canceled','no_order']].itertuples(index=False)],[1.3,1,1,1,1])
h('Prevent the outcome from entering the prediction')
para('Each transaction has a matching checkout event 5 to 39 minutes before its timestamp. All 11,494 matched cancel events occur exactly at the transaction timestamp. They directly reveal the label. The model excludes all event types as inputs and uses checkout time only as the cutoff.')
para('For each checkout, find the last outcome strictly earlier for that user. Count previous attempts, completions and cancellations. Compute prior cancellation share, the last cancellation indicator, elapsed days since the last outcome, tenure and a smoothed monthly order rate of 30 × prior orders / (30 + tenure days).')
para('With no prior outcome, counts and cancellation share are zero and elapsed days are coded −1. Keep transaction value, line counts, quantity and payment method for retrospective analysis only. The files do not establish when a final cart or payment selection became visible.')
h('Keep plausible extremes and document missingness')
para('Ages run from 15 to 65. Unit prices range from IDR 3,500 to 100,000. Quantities span 1–10 per line. The IQR rule flags 78 header totals and 25,299 quantities because single units dominate. Removing these would change the basket question. All are retained.')
note('The source must confirm that past transaction timestamps represent finalised outcomes. Use the live status-availability timestamp for production scoring.')
page('06   Exploratory analysis','Growth depended on a single quarter','All 24 annual reference figures reconcile at the precision in the brief. The quarterly pattern shows why annual averages alone would give the wrong operating plan.')
table(['Year','Visits','Active','Signups','Orders','Completed','Cancelled','AOV (IDR)','Units/order'],[['2020','21,289','3,988','4,045','6,667','5,610','1,057','123,961','4.22'],['2021','42,604','8,125','4,200','13,280','9,879','3,401','128,712','4.23'],['2022','59,216','10,856','2,775','17,753','10,721','7,032','114,293','3.82']],[.65,.85,.8,.85,.85,1.1,1.05,1,1.05],8.4)
chart('trend')
h('Where GMV went')
para('Use GMV = transactions × completion rate × completed AOV. Starting with 2021, substitute each 2022 factor in turn. Extra orders add IDR 428.3m at the old rate and AOV. Lower completion subtracts IDR 319.9m. Smaller completed tickets subtract another IDR 154.6m. The net drop is IDR 46.2m. Attribution depends on substitution order.')
para('Q1 GMV rose from IDR 555.2m to 696.6m. Across Q2–Q4 combined it fell from IDR 716.3m to 528.7m, down 26.2%. March had 3,076 orders and April only 880. A similar break occurred in 2021. Check campaign calendars and tracking changes before extrapolating this pattern.')
note('Q4 2022 cancellation improved to 36.5% from 46.1% in Q2, yet Q4 AOV was only IDR 97,087. Review GMV and completed units beside the cancellation rate.')
page('06   Product and basket detail','Protect the categories that fund the basket','Rank categories using completed line sales. Separately sum the value and quantity on cancelled orders. A multi-category order counts once in each category it contains.')
cats=data('product_category').query('year==2022').sort_values('gmv',ascending=False)
table(['Category','Sold units','Cancel units','GMV (m)','Cancel (m)','Cancel rate'],[[r.product_category,f'{r.units:,}',f'{r.cancel_units:,}',f'{r.gmv/1e6:.1f}',f'{r.cancel_value/1e6:.1f}',f'{r.cancel_rate:.1%}'] for r in cats.itertuples()],[2.4,.94,1.12,.9,.98,1.05],8.4,20)
para('Amounts in IDR millions. Rates use distinct orders containing the category. Cancelled face value measures attempted purchases and cannot be counted as recoverable GMV.',9,slate)
h('Stock priorities differ by metric')
para('Kebutuhan Pokok generated 29.6% of completed line value and the largest cancelled value. Check its availability and substitutions first. Sayur & Buah led completed volume at 6,597 units. Check receiving frequency and shelf life before increasing fresh stock.')
para('Kebutuhan Pokok A appeared in the most completed orders (963). Kebutuhan Pokok C led sales at IDR 68.23m. Sayur & Buah F led volume with 1,313 units. One ranking would obscure these distinct purchasing decisions.')
h('A bundle worth testing')
para('Kebutuhan Pokok E and Makanan Beku E appeared in 103 completed baskets, 2.94 times their expected co-occurrence under independence. Test a dismissible reorder suggestion after a successful purchase. Measure incremental GMV per exposed user and completion. Pair selection and basket size can inflate lift.')
note('The top pair appears in under 1% of completions. Treat it as a small discovery test and avoid forced bundles or blanket discounts.')
page('07   Customer behaviour','Fewer new users reached a second purchase','Compare customers over the same 90 days, starting either at registration or at first completion. Exclude entrants without 90 days before 1 January 2023.')
chart('retention')
table(['Cohort','Eligible signups','Bought once or more','Bought twice or more','Eligible first buyers','Repeat'],[['2020','4,045','60.8%','27.9%','2,723','53.6%'],['2021','4,200','48.4%','19.0%','3,359','41.9%'],['2022','2,421','35.3%','6.4%','1,857','35.7%']],[.7,1.25,1.6,1.6,1.5,.7],8.1)
h('Two different retention problems')
para('Only 6.4% of eligible 2022 registrants completed two purchases in 90 days. Among those who reached a first purchase in 2022, 35.7% bought again within 90 days. Start onboarding before the first purchase, then test reminders separately among buyers.')
para('Restricting registration to January–September in every year gives repeat rates of 27.6%, 18.5% and 6.5%. Annual buyer retention also fell. Of 2,747 buyers in 2020, 68.8% returned in 2021. Of 5,250 in 2021, 61.1% returned in 2022.')
h('Watch acquisition volume and quality together')
para('Registrations fell 33.9% from 2021. In 2022 they fell from 916 in Q1 to 376 in Q4. Orders from 2022 registrants cancelled at 50.0%, versus 33.1% from 2021 registrants. Cohort age and exposure differ, so track comparable windows before attributing the gap to channel quality.')
note('The 90-day windows use elapsed time. The first recorded purchase can differ from a true first purchase if pre-December 2019 history is missing.')
page('08   Cancellation analysis','Repeat cancellations explain much of the shift','Split the 14.00 percentage point increase from 2021 to 2022 into changes in order mix and changes in cancellation rates within previous-outcome groups.')
table(['Last known outcome','2021 share','2022 share','2021 rate','2022 rate','Within effect'],[['Cancelled','14.4%','25.5%','56.7%','81.9%','+6.45 pp'],['Completed','55.2%','53.5%','19.0%','21.2%','+1.18 pp'],['No prior outcome','30.4%','21.0%','22.9%','35.0%','+2.55 pp']],[1.6,1,1,1,1,1.16])
para('Holding 2021 group rates fixed, the 2022 mix adds 3.82 points. Applying new rates to the new mix adds 10.18 points. The rise after a prior cancellation alone accounts for 6.45 of those points. History is itself affected by past outcomes. This is an accounting decomposition.')
chart('rates')
h('Concentration and practical risk')
para('1,817 of 9,014 ordering users cancelled at least twice in 2022. They accounted for 4,597 cancellations (65.4%). Of these users, 276 placed at least four orders and completed fewer than half. End-of-year counts describe concentration and cannot be used to predict earlier outcomes.')
para('With zero, one, two or three-plus known prior cancellations, order cancellation was 26.1%, 50.6%, 70.1% and 93.1%. A repeat pattern may reflect a persistent service problem, failed payments or repeated attempts to obtain the same goods. The source does not identify intent.')
note('Ask what failed on the preceding attempt. Record whether the customer, merchant, system or delivery operation cancelled and whether a successful retry followed.')
page('08   Basket diagnostics','The basket effect reverses after success','Compare 2022 orders within previous-outcome groups. Product lines are distinct SKUs in these files. Units also count multiple quantities of the same product.')
chart('basket')
table(['Previous outcome','1–2 lines','Cancel rate','3+ lines','Cancel rate','Difference'],[['None','2,593','17.0%','1,129','76.4%','+59.3 pp'],['Cancelled','1,216','71.3%','3,319','85.8%','+14.5 pp'],['Completed','4,161','26.7%','5,335','16.9%','−9.9 pp']],[1.5,1,1,1,1,1])
h('Large baskets are valuable even when risk is elevated')
para('Three-plus lines account for IDR 889.3m of completed GMV and IDR 814.5m of cancelled face value. Their cancellation rate was 47.1%, versus 30.4% for smaller orders. The share of large baskets actually declined. Holding 2021 rates fixed, this mix change would reduce cancellations by 0.26 points.')
para('One-unit orders cancelled 29.2% of the time, compared with 46.9% at seven or more units. Value, units and lines overlap. A basket of IDR 150,000 or more should not automatically trigger a warning.')
h('Investigate operational differences')
para('Credit card orders cancelled at 45.1% versus 35.6% for Virtual Account. QRIS had the most cancellations (2,203). Selatan reached 43.3% versus 31.2% in Timur. Ages 15–24 had 30.6% versus 45.1% at 55–65. Audit error codes and service availability. Payment differences attenuate after adjustment. Avoid age or region restrictions.')
note('Keep the normal path for established repeat buyers. Test stock visibility, item edits and substitution preferences on large first baskets.')
page('09   Hypothesis testing','Separate association from operating value','For each comparison, the null is equal rates and the two-sided alternative is a difference. For five-level factors the alternative is that at least one level differs. Family-wise α = 5%.')
rows=[]
for label,r in zip(['Last cancel vs success','Value ≥ IDR 150k','CPC vs Direct','CPC vs Google','Tenure ≥180 days','Region','Payment method','2022 vs 2021 signup','3+ product lines'],data('tests').itertuples()):
    rows.append([label,f'{r.n:,}',f'{r.effect_pp:+.2f}',f'{r.low:.1f} to {r.high:.1f}' if r.stat=='z' else 'Range only',('z ' if r.stat=='z' else 'χ²(4) ')+f'{r.value:.2f}',f'{r.holm:.1e}' if r.holm else '<1e−300'])
table(['Contrast','N','Effect pp','95% CI','Statistic','Holm p'],rows,[1.96,.7,.84,1.26,1,1],8.4,21)
para('Outcomes are 2022 order cancellation, except CPC uses linked visit conversion and signup uses two completions in 90 days. Previous outcome excludes first attempts. For region and payment the effect is the raw maximum minus minimum. Confidence intervals are marginal, before multiplicity adjustment.',9,slate)
h('Test design and assumptions')
para('Use linear probability contrasts with customer-clustered standard errors, z tests and joint Wald χ² tests with four degrees of freedom. Every main contrast has over 6,600 distinct customers and both outcomes. Dependence within a customer is allowed. Shared campaign or date shocks could make intervals too narrow. Raw p-values are in tests.csv. Numerical zeros indicate underflow.')
h('What survives adjustment')
para('All nine primary contrasts reject equality after Holm correction. Any earlier cancellation among returning customers also raised observed risk by 41.3 points (95% CI 39.4–43.3). These differences cannot identify an intervention effect.')
para('A clustered logistic model controls for prior outcome and counts, basket flags, tenure, age, location, payment, month and channel. Previous cancellation versus completion has odds ratio 7.74 (6.77–8.84). The IDR 150k flag has OR 0.93 (0.85–1.03, p=.178). A common 3+ line OR of 1.67 hides variation.')
note('Allowing interaction, the 3+ line OR after completion is 0.56. The multiplier is 3.99 after cancellation and 29.70 with no history, both p < .001. Odds ratios are not probability ratios.')
page('10   Segmentation','Route customers by need and purchase history','Build mutually exclusive groups at 1 January 2023. Use days since last completion, lifetime completion count and completed GMV, plus a separate 2022 service-risk flag.')
chart('rfm')
table(['First matching rule','Definition','Suggested contact'],[
['Valuable at risk','2+ cancels and top-quartile GMV','Offer individual resolution'],
['Repeat cancellations','Other users with 2+ cancels','Offer retry help, capture reason'],
['Never converted','No completed order','Explain first checkout'],
['Dormant','Last purchase ≥180 days ago','Test opt-in win-back'],
['Lapsing','90–179 days','Suggest a familiar basket'],
['Loyal high value','3+ completions, top quartile','Prioritise service continuity'],
['Loyal regular','Other users with 3+ completions','One-tap reorder'],
['New buyer','Registered in Q4 2022','Guide second purchase'],
['Occasional','Remaining recent buyers','Test replenishment timing']],[1.3,1.85,1.67],8.4,19)
para('Top quartile starts at IDR 435,875 among buyers. The first two groups use 2022 cancellations. Later rules apply only to remaining users. For example, 192 valuable users had repeated cancellations. The 328 loyal high-value users averaged 5.75 lifetime completions and IDR 1.09m in lifetime GMV.')
note('Prefer explicit rules because contact policies depend on service failure and elapsed time. Segment cancellation rates partly follow the definitions. Recompute prospectively before any experiment.')
page('11   Predictive modelling','Rank orders for help at checkout','Target 1 means cancelled. The task predicts outcomes among checkouts that produced a transaction. It does not predict whether a checkout will create an order.')
chart('models')
h('Choose on validation, evaluate once on later orders')
para('Fit on 19,947 orders in 2020–21 (22.3% cancelled). Validate on 11,658 in H1 2022 (40.5%). Reserve 6,095 in H2 (37.9%). Fit preprocessing only on training data. Update history as outcomes arrive. Keep natural prevalence and tune a threshold per model for maximum recall at ≥70% validation precision, a proposed service constraint.')
table(['Test model','Accuracy','Precision','Recall','F1','ROC-AUC','AP','Brier'],[[r.model]+[f'{n:.3f}' for n in [r.accuracy,r.precision,r.recall,r.f1,r.auc,r.ap,r.brier]] for r in data('models').query("period=='test'").itertuples()],[1.4,1,1,.85,.75,1,.75,.8])
para('AP is average precision, the stepwise area under the precision–recall curve. Higher is better except Brier loss. The simple rule flags a previous cancellation. Its binary decisions are used as scores. Model confusion counts and calibration groups are included in the exports.',9,slate)
para('The forest led validation AP at .818 versus .814 for boosting and .734 for logistic regression. Boosting had the best held-out AP and Brier loss. Keep the prespecified forest for the initial shadow trial and compare boosting in a fresh window. The advantage is too small to declare a permanent winner.')
note('Shuffling one field at a time reduced forest AP most for cancellation share, last outcome and previous cancellation count. Related history fields overlap. Importance does not establish causation.')
page('11   Deployment controls','A flag should open a route to assistance','The forest flagged 38.7% of test orders. At that volume a manual review for every flag would require a capacity and cost estimate.')
chart('calibration')
table(['Forest tier','Score range¹','Orders','Cancelled','Observed','Action'],[['Low','Below .1341','1,933','218','11.3%','Normal flow'],['Medium','.1341 to <.2683','1,805','409','22.7%','Passive help link'],['High','.2683 or above','2,357','1,680','71.3%','Optional assistance']],[.89,1.3,.86,.94,.96,1.55])
para('¹ Rounded cutoffs. Medium starts at half the validation threshold. The forest averaged .322 against .379 observed. Recalibrate with a separate recent labelled window before interpreting scores as probabilities.',9,slate)
h('A clear blind spot')
para('Only two of 1,799 no-history test orders were flagged high. All 441 first-attempt cancellations were missed. A separate large-first-basket trial requires an immutable live cart snapshot. Among high flags after a completion, 544 of 1,133 still completed. Never block or impose a fee based on this score.')
h('Production gate')
para('At checkout, log eligibility, feature timestamps, score and outcome availability. Include non-order checkouts when testing the intervention. Compare weekly precision, recall, calibration and GMV by history, region and age group. Pause on broken joins or deterioration. Refresh and retest before reactivation.')
note('At the chosen threshold, 677 flagged orders completed for IDR 101.4m. Use a holdout to learn which orders can be helped without sacrificing these sales.')
page('12   Marketing channels','Facebook CPC has a visit conversion gap','Rank visits by linked completions and GMV. Separately follow users for 90 days from their first recorded visit, allowing a later purchase on any channel.')
chart('traffic')
b=data('channels').query('year==2022').sort_values('conversion',ascending=False)
table(['Channel','Visits','Active users','Completed','Cancelled','GMV (IDR m)'],[[r.channel.replace(' Organic Social',' organic'),f'{r.sessions:,}',f'{r.active:,}',f'{r.linked_completed:,.0f}',f'{r.linked_cancelled:,.0f}',f'{r.linked_gmv/1e6:.1f}'] for r in b.itertuples()],[1.6,.9,1.1,1,1,1.2],8.6,20)
para('Users can appear in multiple channels. Only 10.4% of CPC visits had a recorded order, versus 35.0% for Direct. Conditional on a linked order, CPC cancellation was 37.9% versus 42.9% for Direct. Investigate the path to order creation first.')
h('A different picture by first recorded visit')
para('Of 580 eligible users first seen through CPC in 2022, 45.0% purchased within 90 days versus 26.0% for Direct (439) and 24.6% for Google (370). Two-purchase rates were 6.7%, 7.3% and 7.3%. The CPC–Direct repeat difference was −0.57 points (95% CI −3.74 to +2.61). There is no clear repeat gap.')
note('First observed visit is an imperfect acquisition proxy. Preserve high-converting paths, audit paid landing pages and collect spend, exposure and campaign IDs before reallocating budget.')
page('13   Demand forecasting','A seasonal baseline beats recent volume','Use 36 monthly observations per category. Backtest each month of 2022 from the preceding month-end using horizons of one to three months where actuals exist.')
chart('demand')
table(['Model','Sold MAE','Sold RMSE','Sold WAPE','Cancelled WAPE'],[['Last month','181.3','324.8','60.8%','56.8%'],['Same month last year','81.6','102.7','27.4%','49.1%'],['Exponential smoothing','185.8','321.8','62.4%','58.1%'],['50/50 seasonal + smoothing','126.2','189.8','42.3%','43.1%']],[2.1,.94,1,1.05,1.4])
para('MAE and RMSE are units per category forecast. WAPE divides summed absolute errors by total actual units. Each series contributes 33 overlapping forecast errors, with fewer long-horizon observations. One-month seasonal WAPE was 27.2%. Validation errors also select the model and may be optimistic.')
h('Calendar context and model choice')
para('Q1 completed units rose from 2,185 in 2020 to 18,713 in 2021 and 23,608 in 2022. The 2022 peak came before Ramadan began on 3 April and Idul Fitr on 2 May. The monthly series cannot isolate a holiday effect. Track moving holidays, promotions and service availability separately.')
para('Use seasonal naive for all ten completed series. Forecast cancellations separately by lowest category WAPE. A seasonal ARIMA model would have only two annual cycles at the first origin and a changing Q1 pattern. Defer added parameters until more cycles can be tested.')
para('Calendar sources • Indonesian Ministry of Religious Affairs, “Pemerintah Tetapkan Ramadan Jatuh 3 April 2022” and Keputusan Menteri Agama No. 435/2022. Links in README.',8.5,slate)
note('Forecast fulfilled units for stock planning. Cancelled quantities signal attempted demand and do not justify automatic replenishment.')
page('13   Category forecast','Plan for a Q1 peak, then update weekly','Historical Q1 2023 forecast from the end of 2022. Each panel uses its own unit scale. Shading shows an empirical error range around the completed-unit baseline.')
chart('panels')
para('The broad ranges for Daging Beku and Paket Masak call for smaller releases against confirmed sales. The seasonal model repeats last year’s peak exactly and cannot anticipate campaign changes.',9.5)
page('13   Inventory decisions','Use staggered commitments for volatile lines','The same-month forecast totals 23,608 completed units. Treat that as a planning scenario conditional on a repeat of the prior Q1 pattern.')
fc=data('forecast').query("series=='sold'").pivot(index='category',columns='month',values='forecast')
vol=data('volatility').query("series=='sold'")
metrics=data('forecast').query("series=='sold'").set_index('category')
table(['Category','Jan','Feb','Mar','CV','WAPE','Band ±'],[[r.category,*[f'{v:,.0f}' for v in fc.loc[r.category]],f'{r.cv:.0%}',f'{metrics.loc[r.category].wape.iloc[0]:.1%}',f'{metrics.loc[r.category].p90.iloc[0]:.0f}'] for r in vol.itertuples()]+[['All completed','8,309','7,866','7,433','—','27.4%','—'],['Cancelled attempts','3,321','3,844','3,984','—','—','—']],[2.35,.73,.73,.73,.65,.8,.84],8.5,20)
para('All forecasts are units. CV is the 2022 monthly standard deviation divided by mean completed volume. Band width is the category’s 90th percentile absolute backtest error, pooled over horizons and floored at zero for the lower bound. No coverage guarantee is implied. Errors across categories can move together.',9,slate)
h('Match replenishment to the source of risk')
para('Susu, Roti, dan Olahannya has the highest variability. Daging Beku and Paket Masak combine volatility with forecast error above 35%. Confirm campaign dates, lead times and supplier flexibility first. Snack has high relative error but smaller volumes. Use absolute units when assigning planner time.')
para('Bumbu Dapur and Kebutuhan Pokok have the smallest relative errors. Use scheduled reviews and flag deviations. For Sayur & Buah, prioritise shelf-life checks and daily sell-through. Use these rules to schedule reviews before deciding purchase quantities.')
note('Before ordering, subtract usable stock and confirmed inbound units from lead-time needs. Determine buffers from service targets, uncertainty and remaining shelf life once those records exist.')
page('14   Business recommendations','Fix measurement and service failures first','The following priorities use observed exposure, reversibility and ability to measure impact. Expected directions are hypotheses to test.')
h('P0   •   Data engineering and customer operations')
para('Recover missing session links and log a terminal reason for every order. Reconcile payment authorisation, item availability, address validation, delivery estimate and actor at cancellation. With 3,242 unlinked orders in 2022, track weekly match rates and test the full journey on each app version. Expect fewer unknown outcomes and more reliable attribution.')
h('P1   •   Product and service')
para('For a previous cancellation, display the last basket, editable address and current availability. Offer payment retry only when a failure is confirmed. Prioritise the 192 valuable customers with multiple cancellations for optional support. Compare completions, GMV and complaint rates with the unassisted flow.')
h('P1   •   First-basket experience')
para('Large first baskets cancelled 76.4% of the time. Show substitutions, delivery timing and the full payable amount early. Make changes reversible. Check whether more eligible users complete and whether units per completion fall. Avoid a mandatory extra step for repeat buyers.')
h('P2   •   CRM and acquisition')
para('First-buyer 90-day repeat fell from 53.1% for Q1 2022 to 21.6% for Q3. Q4 has only 25 fully observed entrants. Test reminders among new buyers and a separate opt-in win-back for the 1,501 lapsing users. Measure repeat purchases, unsubscribe rates and GMV per assigned user.')
para('Preserve Direct and Google access and audit CPC message-to-landing consistency. Direct includes visits with no paid lever to adjust. Compare incremental completed purchases per assigned audience member. Capture advertising spend and margins before claiming efficiency gains.')
h('P2   •   Supply planning')
para('Use monthly seasonal forecasts and weekly exception reviews. Start with the three most volatile categories. Track bias, WAPE, availability and waste once measured. Keep cancelled quantities out of the purchase file.')
note('Each intervention needs an owner and a control group. Route service failures to the relevant team before treating them as a marketing or customer problem.')
page('15   Controlled experiments','Test whether support creates completions','Randomise eligible people 1:1 with persistent assignment. Stratify by week and prior status where possible. Run separate cohorts or mutually exclusive experiments.')
table(['Test','Control → target¹','Per arm','Primary outcome per assigned person'],[['A   Assistance','29% → 34%','1,353','First eligible checkout completed in 24h'],['B   First basket','24% → 31%','637','First eligible checkout completed in 24h'],['C   Retention','36% → 42%','1,036','Second completed order within 90 days'],['D   CPC','6.5% → 8.5%','2,711','Completed purchase within 7 days']],[1.14,1.17,.7,2.66],8.4)
para('¹ Planning assumptions informed by historical proxies. Two independent proportions, arcsine effect size, two-sided α=.05, 80% power, equal arms. Re-estimate baselines on the actual eligible population before launch. Increase sample sizes for attrition, clustering or family-wide testing.',9,slate)
h('A   •   Reduce repeat failure without adding a barrier')
para('Compare optional checkout help with the existing screen for high scores. Guard abandonment, latency, complaints and GMV. At 2,094 distinct flagged users in six months, 2,706 participants could take about eight months at similar flow, longer with exclusions. Shadow-test eligibility first.')
h('B   •   Make complex first orders easier to finish')
para('Randomise first-time users with 3+ live lines to a stock and substitution summary or standard checkout. Monitor completed units, AOV and edits. At 1,129 historical orders per year, 1,274 users could take over a year. Reassess feasibility before committing.')
h('C   •   Help first buyers reorder')
para('Randomise at first completion to a day-14 opt-in reorder reminder if still eligible or routine messages only. Include early repeaters in both arms. Track unsubscribes, complaints and GMV. Allow recruitment plus 90 days of follow-up.')
h('D   •   Test paid targeting incrementally')
para('Split a common eligible audience before ad delivery. Compare revised targeting with current targeting at equal budgets. Include unexposed users. Guard spend, reach, frequency and GMV. Run at least four weeks plus seven days and until powered. Visit conversion is an uncertain proxy here.')
note('Pre-register one primary measure per trial. Scale only if its 95% lower lift bound exceeds zero and completed GMV and orders pass agreed non-inferiority limits. Do not stop early for a favourable result.')
page('16   Expected business impact','Translate the historical target into orders','Hold 2022 recorded attempts fixed at 17,753. In this calculation each prevented cancellation becomes one completed order. No extra demand, lost orders or repeated retries are assumed.')
table(['Illustration','Fewer cancels','Completions','Cancel rate','GMV at fixed AOV¹'],[[label,f'{k:,}',f'{10721+k:,}',f'{(7032-k)/17753:.3%}',f'{(10721+k)*1225336000/10721/1e6:,.1f}m'] for label,k in [('2022 baseline',0),('One point²',178),('Five points²',888),('At most 25.6%',2488)]],[1.5,1.3,1.23,1.14,1.65])
para('¹ IDR millions using 2022 completed AOV throughout. This arithmetic does not predict incremental revenue. ² Rounded to a whole number of orders.',9,slate)
h('The scale of the gap')
para('At 25.6% or less, at most 4,544 orders can cancel. That requires at least 2,488 additional completions, equivalent to 35.4% of all 2022 cancellations. If the only intervention addressed the 3,716 cancellations following another cancellation, it would have to convert roughly two thirds of them.')
para('The highest-risk users are not necessarily the easiest to help. The recorded IDR 963.8m in cancelled order value may include duplicated purchase intent, unavailable products or retries. Do not treat it as a revenue pipeline.')
h('How to estimate realised value')
para('In each trial, compare total completed merchandise value per randomised user, counting zeros. Multiply the difference by the eligible population only after testing representativeness. Estimate uncertainty by resampling users. Deduct discounts, service costs, fulfilment costs and margin effects once available.')
note('A falling cancellation rate can mask a shrinking denominator. Require a stable or improving level of completed transactions and GMV before scaling any intervention.')
page('17   Limitations and data needs','Resolve the uncertainty behind the score','The exports establish associations among recorded outcomes. The next collection priorities are the facts needed to identify a failure mechanism and estimate incremental business value.')
table(['Unresolved question','Evidence needed','Decision unlocked'],[
['Who cancelled and why?','Actor, reason, retry lineage','Appropriate recovery path'],
['Was the order feasible?','Stock, substitutions, ETA, fees','Cart and delivery changes'],
['Was payment attempted?','Gateway response and retry time','Payment recovery'],
['Which visits are missing?','Tracking ID, app version, device','Channel comparability'],
['When was history final?','Status transitions, ingestion time','Leakage-safe scoring'],
['Was media incremental?','Exposure, spend, control audience','Paid allocation'],
['Was a sale profitable?','Margin, discounts, service costs','Intervention economics'],
['What actually expired?','Lot dates, on-hand, disposal, cost','Waste and purchase limits']],[1.42,1.62,1.4],8.2)
h('Time and selection')
para('UTC is explicit in the files. The region labels do not establish time zones. Rebuild local trading days before scheduling operations. December 2019 is partial business history. A populated month does not certify complete logging. Late December 2022 orders and events may be censored.')
para('Model evaluation follows users forward in time. This reflects repeat shoppers but does not establish performance on new populations. A new app version, campaign or eligibility flow can invalidate thresholds. A first observed session is especially unreliable when session IDs are missing.')
h('Statistical and forecasting uncertainty')
para('Large sample sizes make even small group differences detectable. Shared time shocks, unmeasured availability and changing promotions can confound the results. The risk model learns the recorded outcome, not the response to treatment. The seasonal forecast is based on a short and unusually uneven history.')
note('Use pseudonymous IDs only for approved analysis. Limit access to customer exports. Report aggregated performance externally and recheck subgroup outcomes before rollout.')
page('18   Strategic recommendations','Start with a measured service recovery trial','Approve a staged programme with a clear stopping rule. This is a historical 2023 planning exercise. Re-establish current rates before applying these decisions to a live business.')
h('First two weeks   /   Establish the baseline')
para('Data Engineering should reconcile order and event IDs, validate the 24 item exceptions and log cancellation reasons. Product should add a timestamped cart snapshot and track every eligible checkout through completion, including attempts without an order.')
h('Weeks three to six   /   Run in shadow mode')
para('Data Science should compare the forest, boosting and previous-cancel rule on fresh outcomes. Confirm how many customers could be served and how often correct orders would be disturbed. Supply should update the seasonal baseline with weekly actuals and flag perishable categories.')
h('After validation   /   Launch and learn')
para('Begin with optional help after a failed attempt. Freeze eligibility before assignment. Run the large-first-basket test separately where feasible. Protect normal checkout for returning buyers. Defer channel reallocations until exposure and cost measurement are in place.')
table(['Review cadence','Owner','Decision metric'],[
['Daily','Product operations','Completion, abandonment, failure reason'],
['Weekly','Data Science','Precision, recall, calibration and capacity'],
['Weekly','Supply','Unit bias, WAPE, stock-outs and waste'],
['Monthly','Growth','Completed GMV per user and repeat cohorts'],
['At trial close','General manager','Incremental orders and GMV with guardrails']],[1.04,1.21,2.65],8.4)
h('Where to verify the analysis')
para('The project archive contains the Python notebook and scripts, SQL views, all analytical tables and figures. Start with reconciliation, quality, bridge_previous, tests, models, forecast and power. The forecast file separates completed and cancelled quantities by category and month.',9.5,slate)
note('Fund measurement and optional assistance first. Expand only when the experiment shows more completed purchases without sacrificing GMV.')
print(num,round(y));c.save()
