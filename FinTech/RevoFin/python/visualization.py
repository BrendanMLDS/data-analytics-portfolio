"""Render aggregate charts only. Every figure has a decision-oriented caption."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import pandas as pd
import numpy as np
import seaborn as sns
from data_loading import ROOT, load
from data_cleaning import prepare
from exploratory_analysis import read

OUT=ROOT/'outputs/charts'
INK,TEAL,RED,BLUE='#142F48','#00796F','#C34F32','#4075A1'
sns.set_theme(style='whitegrid',rc={'text.color':INK,'axes.labelcolor':INK,'grid.color':'#E4EBEF',
                                    'axes.spines.top':False,'axes.spines.right':False})
def draw(x):
    def finish(name,title,note):
        fig=plt.gcf()
        fig.suptitle(title,x=.04,y=.965,ha='left',fontsize=16,weight='bold')
        fig.text(.04,.035,note,fontsize=10)
        fig.tight_layout(rect=(.025,.08,.98,.93))
        fig.savefig(OUT/(name+'.png'),dpi=140)
        plt.close(fig)

    t=read('sensitivity')
    fig,ax=plt.subplots(figsize=(9,4))
    ax.axvline(0,color=INK,lw=1)
    for i,row in t.iterrows():
        ax.errorbar(row.gap_pp,1-i,xerr=[[row.gap_pp-row.low_pp],[row.high_pp-row.gap_pp]],
                    fmt='o',ms=9,capsize=6,lw=3,color=[RED,TEAL][i])
        ax.text(row.gap_pp,1.18-i,f'{row.gap_pp:+.2f} pp',ha='center',weight='bold')
    ax.set(yticks=[0,1],yticklabels=['Grades A + B','All grades'],ylim=(-.4,1.55),
           xlabel='Car minus credit card • adverse share (percentage points)',xlim=(-1.2,3.6))
    finish('purpose','The car-loan gap shrinks in the two common grades',
           'Bars show 95% intervals. The A + B comparison includes zero. Grade mix matters for policy.')

    g=read('segments').query("dimension=='grade'")
    fig,axes=plt.subplots(1,2,figsize=(9,4.5))
    for ax,key,label,fmt in zip(axes,['adverse_pct','events'],['Adverse share (%)','Adverse loans (count)'],['%.2f','%d']):
        bars=ax.barh(g.label,g[key],color=[BLUE,TEAL,BLUE,RED])
        ax.bar_label(bars,fmt=fmt,padding=4)
        ax.set(xlabel=label,ylabel='Loan grade',xlim=(0,g[key].max()*1.26))
        ax.invert_yaxis()
    finish('grade','Grade B accounts for 523 of 937 adverse loans',
           'Grades D–G have the highest combined share, but just 50 cases. Plan servicing capacity by count.')

    m=read('monthly')
    fig,ax=plt.subplots(figsize=(9,4.2))
    ax.plot(pd.to_datetime(m.month_start),m.loans,color=TEAL,lw=2)
    ax.set(xlabel='Issue month',ylabel='Detailed loans issued',ylim=(0,1000))
    finish('volume','Monthly issuance peaked in March 2016',
           'The detailed extract starts in August 2012. The peak of 894 reflects issuance, not applications.')

    y=read('cohorts')
    fig,ax=plt.subplots(figsize=(9,4.8))
    ax.bar(y.yr,y.closed_pct,color=TEAL,label='Paid or charged off')
    ax.bar(y.yr,100-y.closed_pct,bottom=y.closed_pct,color='#C8D7E3',label='Other statuses')
    ax.legend(ncol=2,loc='upper center',frameon=False)
    ax.set(xlabel='Issue year',ylabel='Share of loans (%)',ylim=(0,120))
    finish('closure','Only 6.3% of 2019 loans have a closed outcome',
           'Closure reaches 93.1% for 2015. Comparing raw adverse shares across years can mislead.')

    c=read('cells')
    fig,ax=plt.subplots(figsize=(9,4.4))
    grid=c.pivot(index='risk_band',columns='yr',values='adverse_pct')
    sns.heatmap(grid,annot=True,fmt='.1f',cmap='YlOrRd',linewidths=2,ax=ax,cbar_kws={'label':'Adverse (%)'})
    ax.set(xlabel='Issue year',ylabel='Loan grade')
    finish('heat','The 2015 cohort warrants a separate review',
           'Cells show percentages for groups of at least 30. Blank cells lack coverage. Follow-up differs by year.')

    fig,ax=plt.subplots(figsize=(9,4.2))
    sns.histplot(x=x.int_rate*100,bins=np.arange(5,33),color=BLUE,ax=ax)
    ax.set(xlabel='Recorded interest rate (%)',ylabel='Loans')
    finish('rates','Nearly half of loans carry rates below 8%',
           'Only 711 loans carry rates of 15% or more. Check grade and purpose mix before reviewing prices.')

    fig,ax=plt.subplots(figsize=(9,4))
    sns.boxplot(data=x,x='funded_amount',y='term',order=['36 months','60 months'],showfliers=False,color=TEAL,ax=ax)
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.set(xlabel='Original funded amount (source units)',ylabel='Term')
    finish('term','Longer loans have a larger median principal',
           'Medians are 11,000 and 20,000. Outlier markers are hidden. All loans contribute to quartiles.')

    fig,ax=plt.subplots(figsize=(9,4.6))
    sns.scatterplot(data=c,x='rate_pct',y='adverse_pct',hue='risk_band',size='loans',
                    palette=[BLUE,TEAL,'#D99920',RED],sizes=(35,250),ax=ax,legend='brief')
    ax.legend_.remove()
    for grade,sub in c.groupby('risk_band'):
        row=sub.loc[sub.loans.idxmax()]
        ax.annotate(grade,(row.rate_pct,row.adverse_pct),xytext=(5,17 if grade=='A' else 7),textcoords='offset points')
    ax.set(xlabel='Mean interest rate (%)',ylabel='Adverse share (%)',ylim=(-4,40))
    finish('pricing','Similar prices can accompany different outcomes',
           'Each dot represents a grade and year with 30+ loans. Larger dots mean more loans. Labels mark large groups.')

if __name__=='__main__':
    draw(prepare(load()))
