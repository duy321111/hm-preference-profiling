"""Publication figures from full-population aggregates; no customer rows exported.

Box: Q1/Q2/Q3, whiskers P5/P95, no plotted outliers. Histograms retain the
entire observed range. All counts and quantiles are exact DuckDB aggregates.
"""
import csv
import json
import math
import tempfile
from pathlib import Path
from duy_nbt_cp3_config import RUN_DIR,CUTOFFS,COMPARISONS,FIGURE_SUBDIR

import duckdb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, FuncFormatter
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = RUN_DIR
FIGS = ROOT/'docs/figures'/FIGURE_SUBDIR
DOCS = ROOT/'docs'
GROUPS = ['0','1-2','3-5','6-10','11+']
COLORS = ['#21658c','#d37b32','#398573','#8d62a5','#bd5760']
CORE = [('purchase_days_30d','Ngày mua trong 30 ngày','ngày mua'),
        ('purchase_days_90d','Ngày mua trong 90 ngày','ngày mua'),
        ('purchase_days_365d','Ngày mua trong 365 ngày','ngày mua'),
        ('purchase_days_all','Tổng ngày mua quan sát','ngày mua'),
        ('median_gap_days','Nhịp mua trung vị','ngày'),
        ('gap_cv','Độ biến động khoảng mua — CV','không đơn vị'),
        ('last_gap_days','Khoảng giữa hai ngày mua cuối','ngày')]
CALENDARS = [('weekday',7,'Thứ',['Hai','Ba','Tư','Năm','Sáu','Bảy','CN']),
             ('month',12,'Tháng',[str(i) for i in range(1,13)]),
             ('quarter',4,'Quý',['Q1','Q2','Q3','Q4'])]
CALCOLS = [(f'purchase_days_{cal}_{i:02d}_365d',f'{title} {labels[i-1]}',cal)
           for cal,size,title,labels in CALENDARS for i in range(1,size+1)]
BOX_NOTE = ('Hộp = P25–P75; vạch giữa = P50; râu = P5–P95. Không vẽ các điểm ngoài râu; '
            'P99/Max trong CSV/JSON giữ thông tin phần đuôi. n = số khách có giá trị hợp lệ.')


def fmt(value):
    if value is None: return '—'
    if isinstance(value,(int,np.integer)): return f'{value:,}'
    return f'{value:,.3f}'.rstrip('0').rstrip('.')


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
        'axes.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,
        'axes.edgecolor':'#b7c2cc','axes.labelcolor':'#243b50','text.color':'#183247',
        'xtick.color':'#41566b','ytick.color':'#41566b','figure.facecolor':'white',
        'axes.facecolor':'white','savefig.facecolor':'white','svg.fonttype':'none'})


def finish(fig,name,title,note):
    fig.suptitle(title,fontsize=17,fontweight='bold',x=.025,ha='left',y=.995)
    import textwrap
    fig.text(.025,.012,'\n'.join(textwrap.wrap(note,155)),fontsize=9,color='#526679',va='bottom')
    fig.tight_layout(rect=[.01,.075,.99,.945],h_pad=3,w_pad=2)
    fig.savefig(FIGS/(name+'.png'),dpi=160,bbox_inches='tight')
    fig.savefig(FIGS/(name+'.svg'),bbox_inches='tight')
    svg=FIGS/(name+'.svg')
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text(encoding='utf-8').splitlines())+'\n',encoding='utf-8')
    plt.close(fig)
    print('FIGURE_DONE',name,flush=True)


def box(ax,items,unit,colors=None,log=False):
    valid=[(i,label,s) for i,(label,s) in enumerate(items) if s['n']]
    stats=[dict(label=label,med=s['p50'],q1=s['p25'],q3=s['p75'],
                whislo=s['p05'],whishi=s['p95']) for _,label,s in valid]
    if stats:
        drawn=ax.bxp(stats,positions=[i for i,_,_ in valid],orientation='horizontal',
                     showfliers=False,patch_artist=True,widths=.6,
                     medianprops={'color':'#172d3f','linewidth':1.8})
        for patch,(i,_,_) in zip(drawn['boxes'],valid):
            patch.set_facecolor((colors or COLORS)[i%len(colors or COLORS)])
            patch.set_alpha(.68)
    ax.set_yticks(range(len(items)),[f'{label}  ·  n={s["n"]:,}' for label,s in items],fontsize=9)
    ax.set_ylim(len(items)-.5,-.5)
    for i,(_,s) in enumerate(items):
        if not s['n']: ax.text(.02,i,'Không đủ lịch sử',va='center',transform=ax.get_yaxis_transform(),color='#7a8794')
    if log:
        ax.set_xscale('symlog',linthresh=.1 if unit=='không đơn vị' else 1)
    upper=max((s['p95'] for _,s in items if s['n']),default=1) or 1
    ax.set_xlim(0,upper*1.08)
    if log:
        ticks=([0,.05,.1,.25,.5,1,2,5,10] if unit=='không đơn vị'
               else [0,1,2,5,10,20,50,100,200,400,800])
        ticks=[v for v in ticks if v<=upper*1.08]
        ax.set_xticks(ticks,[fmt(v) for v in ticks],fontsize=9)
    ax.set_xlabel(unit+(' · thang symlog' if log else ''))
    ax.grid(axis='x',alpha=.2)
    ax.set_axisbelow(True)


def main():
    FIGS.mkdir(exist_ok=True,parents=True)
    style()
    con=duckdb.connect()
    con.execute("SET memory_limit='768MB'")
    con.execute('SET threads=2')
    con.execute('SET enable_external_file_cache=false')
    spill=Path(tempfile.mkdtemp(prefix='vsf_cp3_plots_'))
    con.execute(f"SET temp_directory='{spill.as_posix()}'")
    con.execute(f"CREATE VIEW base AS SELECT * FROM read_parquet('{(ROOT/'spark_output/profile_nbt_34_20200728/*.parquet').as_posix()}')")
    metrics=json.loads((DATA/'metrics.json').read_text(encoding='utf-8'))
    n=con.execute('SELECT count(*) FROM base').fetchone()[0]
    export={'schema_version':metrics['schema_version'],'cutoffs':CUTOFFS,
            'baseline_cutoff':'2020-07-28','population':n,'box_definition':BOX_NOTE,
            'baseline':{},'histograms':{},'dates':{},'calendar':{},'baseline_groups':{},
            'snapshots':{},'changes':{},'figures':[]}

    def summary(relation,names,condition='true',group=None):
        aggs=['count(*) population']
        for name in names:
            aggs += [f'count({name}) {name}__n',f'count(*) FILTER(WHERE {name}=0) {name}__zero',
                     f'min({name}) {name}__min',f'max({name}) {name}__max',
                     f'avg({name}) {name}__mean',f'stddev_pop({name}) {name}__std',
                     f'quantile_cont({name},[0.05,0.25,0.5,0.75,0.9,0.95,0.99]) {name}__qs']
        query='SELECT '+((group+',') if group else '')+','.join(aggs)+f' FROM {relation} WHERE {condition}'
        if group: query+=' GROUP BY '+group
        cursor=con.execute(query)
        rows=[dict(zip([d[0] for d in cursor.description],r)) for r in cursor.fetchall()]
        result={}
        for row in rows:
            stats={}
            for name in names:
                qs=row[name+'__qs'] or [None]*7
                stats[name]={key:row[name+'__'+key] for key in ['n','zero','min','max','mean','std']}
                stats[name]['population']=row['population']
                stats[name]['null']=row['population']-stats[name]['n']
                stats[name].update(dict(zip(['p05','p25','p50','p75','p90','p95','p99'],qs)))
            if group: result[row[group]]=stats
            else: result=stats
        return result

    all_numeric=[c for c,_,_ in CORE]+[c for c,_,_ in CALCOLS]
    export['baseline']=summary('base',all_numeric)
    base=export['baseline']
    # Readable grouped bars, including the full tail in the final bucket.
    def hist(ax,name,label,unit):
        s=base[name]
        if name.startswith('purchase_days_'):
            labels=['0','1','2','3–5','6–10','11–20','21+']
            clauses=[f'WHEN {name}=0 THEN 0',f'WHEN {name}=1 THEN 1',f'WHEN {name}=2 THEN 2',
                     f'WHEN {name}<=5 THEN 3',f'WHEN {name}<=10 THEN 4',f'WHEN {name}<=20 THEN 5']
        else:
            thresholds=([.25,.5,.75,1,1.25,1.5,2] if name=='gap_cv' else [7,14,30,60,90,180,365])
            bounds=[0]+thresholds
            labels=[f'{fmt(a)}–<{fmt(b)}' for a,b in zip(bounds,bounds[1:])]+[fmt(thresholds[-1])+'+']
            clauses=[f'WHEN {name}<{threshold} THEN {i}' for i,threshold in enumerate(thresholds)]
        bins=len(labels)
        bucket='CASE '+' '.join(clauses)+f' ELSE {bins-1} END'
        rows=con.execute(f'SELECT {bucket} AS bin,count(*) n FROM base WHERE {name} IS NOT NULL GROUP BY bin ORDER BY bin').fetchall()
        values=np.zeros(bins)
        for b,c in rows: values[b]=c
        ax.bar(range(bins),values/s['n']*100,color=COLORS[0],edgecolor='white',linewidth=.3)
        ax.set_xticks(range(bins),labels,rotation=30 if name in ['median_gap_days','gap_cv','last_gap_days'] else 0,ha='right' if name in ['median_gap_days','gap_cv','last_gap_days'] else 'center',fontsize=9)
        ax.yaxis.set_major_formatter(PercentFormatter(100))
        ax.set_ylabel('% khách có giá trị')
        ax.set_xlabel('Nhóm giá trị · '+unit)
        ax.set_title(label+'\n'+f'n={s["n"]:,} · NULL={s["null"]/n:.1%} · bằng 0={s["zero"]/n:.1%}',loc='left')
        ax.text(.98,.95,f'P50={fmt(s["p50"])}\nP90={fmt(s["p90"])}\nP99={fmt(s["p99"])}\nMax={fmt(s["max"])}',
                ha='right',va='top',transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',edgecolor='#d8e0e7',alpha=.92))
        ax.grid(axis='y',alpha=.15)
        export['histograms'][name]={'bin_labels':labels,'counts':values.astype(int).tolist(),'denominator':s['n']}

    fig,axes=plt.subplots(2,2,figsize=(14,9))
    for ax,(name,label,unit) in zip(axes.flat,CORE[:4]): hist(ax,name,label,unit)
    finish(fig,'02_purchase_counts','Profile gốc · số ngày mua phân bố ra sao?',
           'Ngày chốt 28/7/2020. Toàn bộ khách, kể cả giá trị 0. Mỗi cột là một nhóm số ngày mua; nhóm 21+ giữ tất cả khách ở phần đuôi. Không dùng trục log.')
    fig,axes=plt.subplots(1,3,figsize=(17,6))
    for ax,(name,label,unit) in zip(axes,CORE[4:]): hist(ax,name,label,unit)
    finish(fig,'03_purchase_gaps','Profile gốc · phân bố nhịp mua và khoảng cách mua',
           'Chỉ histogram loại NULL khỏi mẫu số; tỷ lệ NULL và bằng 0 trong tiêu đề tính trên toàn bộ khách. Nhịp/CV cần ≥3 ngày mua; last_gap cần ≥2. Giữ toàn miền, không cắt đuôi.')

    date_rows=[]
    fig,axes=plt.subplots(1,2,figsize=(15,6))
    for ax,name,title in zip(axes,['first_purchase_date','last_purchase_date'],['Ngày mua đầu quan sát','Ngày mua cuối quan sát']):
        rows=con.execute(f"SELECT strftime({name},'%Y-%m') AS month_label,count(*) n FROM base WHERE {name} IS NOT NULL GROUP BY month_label ORDER BY month_label").fetchall()
        export['dates'][name]={'months':[r[0] for r in rows],'counts':[r[1] for r in rows]}
        valid=sum(r[1] for r in rows)
        ax.bar(range(len(rows)),[100*r[1]/valid for r in rows],color=COLORS[0 if name.startswith('first') else 2])
        ax.set_xticks(range(0,len(rows),2),[r[0] for r in rows][::2],rotation=45,ha='right')
        ax.yaxis.set_major_formatter(PercentFormatter(100))
        ax.set_ylabel('% khách có ngày mua')
        ax.set_title(f'{title}\nn={valid:,} · NULL={n-valid:,}',loc='left')
        ax.grid(axis='y',alpha=.18)
        date_rows.append((name,valid,n-valid))
    finish(fig,'04_purchase_dates','Profile gốc · lịch sử mua bắt đầu và kết thúc khi nào?',
           'Gộp theo tháng để đọc phân bố ngày. Tháng 9/2018 và tháng 7/2020 không được quan sát trọn tháng. Ngày đầu quan sát không chắc là lần mua đầu trong đời khách.')

    # Explicitly expose zeros as well as NULLs before any reliability claims.
    fig,ax=plt.subplots(figsize=(14,7))
    labels=[label for _,label,_ in CORE]+['Ngày mua đầu','Ngày mua cuối']
    rows=[base[name] for name,_,_ in CORE]+[dict(n=v,null=z,zero=0) for _,v,z in date_rows]
    zero=np.array([r['zero']/n*100 for r in rows]); null=np.array([r['null']/n*100 for r in rows])
    positive=100-zero-null
    y=np.arange(len(rows))
    ax.barh(y,positive,color=COLORS[0],label='Có giá trị, khác 0')
    ax.barh(y,zero,left=positive,color='#d8a251',label='Bằng 0 — vẫn là giá trị hợp lệ')
    ax.barh(y,null,left=positive+zero,color='#cbd3dc',label='NULL — chưa đủ lịch sử / chưa mua')
    ax.set_yticks(y,labels); ax.invert_yaxis(); ax.set_xlim(0,100)
    ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.set_xlabel('% trên toàn bộ 1.371.980 khách')
    for i,r in enumerate(rows): ax.text(101,i,f'có giá trị: {r["n"]:,}',va='center',fontsize=9)
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=3,frameon=False,fontsize=9)
    finish(fig,'01_coverage_zero_null','Đọc profile trước khi kiểm chứng · có dữ liệu hay chưa?',
           'Profile 34 cột tại 28/7/2020. Hai cột định danh dùng để kiểm tra khóa, không có ý nghĩa vẽ phân bố. 23 cột đếm lịch không NULL; phần lớn có thể bằng 0, xem heatmap riêng.')

    # All 23 calendar-count distributions, with one common denominator per row.
    bucket="CASE WHEN {c}<=4 THEN cast({c} as varchar) WHEN {c}<=9 THEN '5–9' WHEN {c}<=19 THEN '10–19' ELSE '20+' END"
    bucket_names=['0','1','2','3','4','5–9','10–19','20+']
    matrix=[]
    for name,label,cal in CALCOLS:
        rows=con.execute(f'SELECT {bucket.format(c=name)} bucket,count(*) n FROM base GROUP BY bucket').fetchall()
        counts=dict(rows)
        matrix.append([100*counts.get(b,0)/n for b in bucket_names])
        export['calendar'][name]={'buckets':bucket_names,'counts':[counts.get(b,0) for b in bucket_names]}
    fig,ax=plt.subplots(figsize=(13,12))
    image=ax.imshow(matrix,cmap='Blues',vmin=0,vmax=100,aspect='auto')
    ax.set_yticks(range(23),[label for _,label,_ in CALCOLS])
    ax.set_xticks(range(8),bucket_names); ax.set_xlabel('Số ngày mua của khách trong nhóm lịch, cửa sổ 365 ngày')
    for i,row in enumerate(matrix):
        for j,v in enumerate(row): ax.text(j,i,f'{v:.1f}%',ha='center',va='center',fontsize=9,color='white' if v>50 else '#243b50')
    for p in [6.5,18.5]: ax.axhline(p,color='#a2adba',linewidth=2)
    fig.colorbar(image,ax=ax,pad=.025,label='% khách; mỗi hàng cộng thành 100%')
    finish(fig,'05_calendar_count_heatmap','Profile gốc · phân bố đầy đủ của 23 cột đếm lịch',
           'Mỗi hàng dùng toàn bộ 1.371.980 khách. Giá trị 0 không bị loại. Các cột đều đếm ngày mua khác nhau, không đếm số món hoặc số giao dịch.')

    active=con.execute('SELECT count(*) FROM base WHERE purchase_days_365d>0').fetchone()[0]
    active_stats=summary('base',[name for name,_,_ in CALCOLS],'purchase_days_365d>0')
    export['calendar_active_boxes']=active_stats
    fig,ax=plt.subplots(figsize=(13,12))
    box(ax,[(label,active_stats[name]) for name,label,_ in CALCOLS],'ngày mua',
        colors=[COLORS[0]]*7+[COLORS[2]]*12+[COLORS[1]]*4,log=False)
    for p in [6.5,18.5]: ax.axhline(p,color='#d5dce4',linewidth=1.3)
    finish(fig,'06_calendar_boxes','Profile gốc · box plot số ngày mua theo lịch',
           f'Chỉ khách có mua trong 365 ngày: n={active:,}; vẫn giữ số đếm 0 ở từng thứ/tháng/quý. '+BOX_NOTE)

    rates={}
    fig,axes=plt.subplots(1,3,figsize=(17,6))
    for ax,(cal,size,title,labels) in zip(axes,CALENDARS):
        names=[f'purchase_days_{cal}_{i:02d}_365d' for i in range(1,size+1)]
        values=[]
        for name in names:
            weighted,individual=con.execute(f'SELECT sum({name})::double/sum(purchase_days_365d),avg({name}::double/purchase_days_365d) FROM base WHERE purchase_days_365d>0').fetchone()
            rates[name]={'pooled_purchase_day_share':weighted,'mean_customer_share':individual}
            values.append((weighted*100,individual*100))
        positions=np.arange(size)
        ax.bar(positions-.18,[v[0] for v in values],.36,color=COLORS[0],label='Gộp mọi ngày mua')
        ax.bar(positions+.18,[v[1] for v in values],.36,color=COLORS[2],label='TB tỷ trọng mỗi khách')
        ax.set_xticks(positions,labels); ax.set_xlabel(title); ax.yaxis.set_major_formatter(PercentFormatter(100))
        ax.set_ylabel('Tỷ trọng ngày mua'); ax.grid(axis='y',alpha=.15)
        ax.set_title(title+' · cửa sổ 365 ngày',loc='left')
    axes[0].legend(frameon=False,fontsize=9)
    export['calendar_rates']=rates
    finish(fig,'07_calendar_shares','Profile gốc · tổng thể mua vào lúc nào trong lịch?',
           f'n={active:,} khách có mua gần đây. Cột xanh đậm cho khách mua nhiều trọng số lớn hơn; xanh lá cho mỗi khách trọng số bằng nhau. Chưa điều chỉnh số ngày quan sát từng nhóm lịch; chưa suy ra sở thích.')

    group_expr="CASE WHEN purchase_days_all=0 THEN '0' WHEN purchase_days_all<=2 THEN '1-2' WHEN purchase_days_all<=5 THEN '3-5' WHEN purchase_days_all<=10 THEN '6-10' ELSE '11+' END"
    con.execute('CREATE VIEW grouped_base AS SELECT *, '+group_expr+' history_group FROM base')
    gap_names=[name for name,_,_ in CORE[4:]]
    export['baseline_groups']=summary('grouped_base',gap_names,group='history_group')
    fig,axes=plt.subplots(1,3,figsize=(17,6.5))
    for ax,(name,label,unit) in zip(axes,CORE[4:]):
        box(ax,[(g+' ngày mua',export['baseline_groups'][g][name]) for g in GROUPS[1:]],unit,
            colors=[COLORS[GROUPS.index(g)] for g in GROUPS[1:]],log=False)
        ax.set_title(label,loc='left')
    finish(fig,'08_gaps_by_history','Profile gốc · ít và nhiều lịch sử khác nhau như thế nào?',
           'Nhóm theo tổng số ngày mua quan sát đến 28/7/2020. Đây là phân bố giá trị thuộc tính, chưa phải sai số hay độ tin cậy. '+BOX_NOTE)

    # Exact distribution at each snapshot, not merely population-level P50/P90.
    for cutoff in metrics['cutoffs']:
        path=DATA/'sql_snapshots'/(cutoff+'.parquet')
        con.execute(f"CREATE OR REPLACE VIEW current_profile AS SELECT * FROM read_parquet('{path.as_posix()}')")
        export['snapshots'][cutoff]=summary('current_profile',gap_names)
    fig,ax=plt.subplots(figsize=(13,6))
    for field,label,color in [('median_gap_days_non_null','Có nhịp mua / CV',COLORS[0]),
                              ('last_gap_days_non_null','Có last_gap',COLORS[2]),('zero_recent','Có phân bố lịch',COLORS[1])]:
        values=[metrics['coverage'][d][field] for d in metrics['cutoffs']]
        if field=='zero_recent': values=[n-v for v in values]
        ax.plot(range(len(CUTOFFS)),np.array(values)/n*100,marker='o',color=color,label=label,linewidth=2)
        ax.text(len(CUTOFFS)-.9,values[-1]/n*100,f'{values[-1]/n:.1%}',va='center',color=color)
    ax.set_xticks(range(len(CUTOFFS)),CUTOFFS,rotation=40,ha='right')
    ax.set_ylim(0,100); ax.set_xlim(-.2,len(CUTOFFS)); ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_ylabel('% trên cùng danh sách 1.371.980 khách'); ax.legend(frameon=False,loc='lower right'); ax.grid(alpha=.18)
    finish(fig,'09_coverage_over_time','Qua thời gian · bao nhiêu khách đủ dữ liệu?',
           'Mỗi điểm dùng toàn bộ danh sách khách cố định. Khách chưa có lịch sử tại ngày chốt vẫn được giữ; danh sách khách có thể chứa người chỉ xuất hiện trong giao dịch về sau.')
    fig,axes=plt.subplots(1,3,figsize=(18,9))
    for ax,(name,label,unit) in zip(axes,CORE[4:]):
        box(ax,[(d,export['snapshots'][d][name]) for d in metrics['cutoffs']],unit,log=False)
        ax.set_title(label,loc='left')
    finish(fig,'10_snapshot_gap_boxes','Qua thời gian · phân bố thuộc tính ở từng ngày chốt',
           'Mỗi hộp là toàn bộ khách tính được thuộc tính tại mốc đó; tập có giá trị có thể thay đổi. Đây chưa phải chênh lệch trên cùng khách. '+BOX_NOTE)

    # Full-population changes, conditioned on an actual new purchase day.
    change_names=['median_gap_days_abs_change','gap_cv_abs_change','last_gap_days_abs_change',
                  'weekday_tv','month_tv','quarter_tv']
    con.execute('CREATE OR REPLACE VIEW empty_profile AS SELECT * FROM base LIMIT 0')
    for kind,horizon in COMPARISONS:
        export['changes'][kind]=[]
        for index,pair in enumerate(metrics[kind]):
            start,end=pair['start'],pair['end']
            selects=[group_expr.replace('purchase_days_all','a.purchase_days_all')+' history_group']
            for name in gap_names:
                expr=f'abs(b.{name}-a.{name})'
                if name=='gap_cv': expr=f'CASE WHEN {expr}<=1e-10 THEN 0 ELSE {expr} END'
                selects.append(f'{expr} {name}_abs_change')
            for cal,size,_,_ in CALENDARS:
                terms=[f'abs(a.purchase_days_{cal}_{v:02d}_365d::double/a.purchase_days_365d-b.purchase_days_{cal}_{v:02d}_365d::double/b.purchase_days_365d)' for v in range(1,size+1)]
                selects.append(f"CASE WHEN a.purchase_days_365d>0 AND b.purchase_days_365d>0 THEN ({'+'.join(terms)})/2 END {cal}_tv")
            path_a=(DATA/'sql_snapshots'/(start+'.parquet')).as_posix()
            path_b=(DATA/'sql_snapshots'/(end+'.parquet')).as_posix()
            con.execute(f"CREATE OR REPLACE VIEW changes AS SELECT {','.join(selects)} FROM read_parquet('{path_a}') a JOIN read_parquet('{path_b}') b USING(customer_id) WHERE b.purchase_days_all>a.purchase_days_all")
            stats=summary('changes',change_names)
            entry={'start':start,'end':end,'overall_new_purchase':stats}
            if index==len(metrics[kind])-1:
                entry['by_history']=summary('changes',change_names,group='history_group')
                for row in pair['by_history_activity']:
                    if row['activity']!='new_purchase': continue
                    for name in change_names:
                        actual=entry['by_history'][row['history_group']][name]
                        assert actual['n']==row[name+'_eligible']
                        qs=row[name+'_p50_p90']
                        if qs:
                            assert abs(actual['p50']-qs[0])<1e-9
                            assert abs(actual['p90']-qs[1])<1e-9
            export['changes'][kind].append(entry)
        title=str(horizon)+' ngày'
        entries=export['changes'][kind]
        fig,axes=plt.subplots(1,3,figsize=(18,9))
        for ax,(name,label,unit) in zip(axes,CORE[4:]):
            key=name+'_abs_change'
            box(ax,[(e['start']+' → '+e['end'],e['overall_new_purchase'][key]) for e in entries],unit,log=False)
            ax.set_title('Thay đổi tuyệt đối · '+label,loc='left')
        finish(fig,'11_change_gaps_'+kind,f'So cách {title} · phân bố thay đổi nhịp mua',
               'Chỉ cùng khách có phát sinh ngày mua mới; mỗi thuộc tính chỉ dùng khách có giá trị ở cả hai mốc. '+BOX_NOTE)
        fig,axes=plt.subplots(1,3,figsize=(18,9))
        for ax,cal,title_cal,_ in [(axes[0],'weekday','Theo thứ',None),(axes[1],'month','Theo tháng',None),(axes[2],'quarter','Theo quý',None)]:
            box(ax,[(e['start']+' → '+e['end'],e['overall_new_purchase'][cal+'_tv']) for e in entries],'TV từ 0 đến 1')
            ax.set_xlim(-.015,1.015); ax.set_title(title_cal,loc='left')
        finish(fig,'12_change_calendar_'+kind,f'So cách {title} · phân bố mức dịch chuyển lịch mua',
               'Chỉ khách có mua thêm và có ngày mua trong 365 ngày ở cả hai mốc. TV=0: giống nhau; TV=1: không chồng lấn. Cửa sổ có phần dữ liệu chung. '+BOX_NOTE)
        print('CHANGE_BOXES_DONE',kind,flush=True)

    fig,axes=plt.subplots(2,3,figsize=(18,12))
    for row,(kind,_) in enumerate(COMPARISONS):
        e=export['changes'][kind][-1]
        for ax,key,title,unit in zip(axes[row],['median_gap_days_abs_change','gap_cv_abs_change','weekday_tv'],
                                      ['Δ nhịp mua','Δ CV','TV phân bố thứ'],['ngày','không đơn vị','TV từ 0 đến 1']):
            groups=GROUPS[1:] if key=='weekday_tv' else GROUPS[2:]
            box(ax,[(g+' ngày mua',e['by_history'][g][key]) for g in groups],unit,
                colors=[COLORS[GROUPS.index(g)] for g in groups],log=False)
            ax.set_title(f'{e["start"]} → {e["end"]}\n{title}',loc='left')
            if key=='weekday_tv': ax.set_xlim(-.015,1.015)
    finish(fig,'13_change_by_history','Đọc độ ổn định · tách khách ít và nhiều lịch sử',
           'Chỉ khách có mua thêm. Hai hàng dùng cùng mốc đầu 29/4/2020; tập mua thêm sau 30 và 90 ngày có thể khác. Các nhóm là mô tả, không phải ngưỡng chứng nhận đáng tin. '+BOX_NOTE)

    # CSV with exact baseline quantiles, including the otherwise invisible tails.
    csv_rows=[dict(column=name,label=label,unit=unit,**base[name]) for name,label,unit in CORE]
    csv_rows += [dict(column=name,label=label,unit='ngày mua',**base[name]) for name,label,_ in CALCOLS]
    with (DOCS/'nbt_cp3_34_distributions.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(csv_rows[0]));writer.writeheader();writer.writerows(csv_rows)
    box_rows=[]
    for group,stats in export['baseline_groups'].items():
        box_rows += [dict(scope='baseline_history',cutoff='2020-07-28',start='',end='',history_group=group,column=name,**s) for name,s in stats.items()]
    for cutoff,stats in export['snapshots'].items():
        box_rows += [dict(scope='snapshot',cutoff=cutoff,start='',end='',history_group='ALL',column=name,**s) for name,s in stats.items()]
    for kind,entries in export['changes'].items():
        for e in entries:
            for group,stats in dict(ALL=e['overall_new_purchase'],**e.get('by_history',{})).items():
                box_rows += [dict(scope=kind+'_new_purchase',cutoff='',start=e['start'],end=e['end'],history_group=group,column=name,**s) for name,s in stats.items()]
    with (DOCS/'nbt_cp3_34_boxplots.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(box_rows[0]));writer.writeheader();writer.writerows(box_rows)

    def image(name,title,caption):
        export['figures'].append(name)
        return f'### {title}\n\n![{title}](figures/{FIGURE_SUBDIR}/{name}.png)\n\n{caption}\n'
    baseline_intro=(f'## CP2 — Phân bố profile đã tạo\n\n'
        f'Bộ **34 cột**, **{n:,} khách**, ngày chốt **28/7/2020**. Phần này mô tả profile CP2 thực tế; '
        'phần CP3 sau đó dùng 11 snapshot từ 02/10/2019 đến 28/7/2020, mỗi bước đúng 30 ngày. '
        'Hai cột định danh kiểm tra khóa; hai cột ngày có biểu đồ thời gian; 30 cột số được thể hiện trong histogram, heatmap và box plot.\n\n'
        '**Cách đọc hình:** các trục đều dùng thang thường; biểu đồ cột chia nhóm giá trị, nhóm cuối giữ cả phần đuôi. '
        'Trong box plot, hộp chứa 50% khách ở giữa và vạch giữa là trung vị. '+BOX_NOTE+' '
        'Không coi hai phân bố giống nhau là bằng chứng đủ về thói quen.\n\n')
    baseline_intro += image('01_coverage_zero_null','Có giá trị, bằng 0 và thiếu dữ liệu',
        'Đọc tỷ lệ NULL trước khi xem nhịp mua: không đủ lịch sử khác với nhịp mua bằng 0. Số đếm bằng 0 là giá trị hợp lệ.')
    baseline_intro += image('02_purchase_counts','Phân bố mức mua',
        f'Bốn cửa sổ được vẽ riêng, giữ cả khách chưa mua. {base["purchase_days_30d"]["zero"]/n:.1%} khách có 0 ngày mua trong 30 ngày, '
        f'{base["purchase_days_90d"]["zero"]/n:.1%} có 0 ngày mua trong 90 ngày. P99 và Max cho thấy đuôi dài.')
    baseline_intro += image('03_purchase_gaps','Phân bố nhịp mua, CV và khoảng mua mới nhất',
        f'Nhịp mua có giá trị ở {base["median_gap_days"]["n"]:,} khách ({base["median_gap_days"]["n"]/n:.1%}); '
        f'trong nhóm này P50={fmt(base["median_gap_days"]["p50"])} ngày, P90={fmt(base["median_gap_days"]["p90"])} ngày. '
        'Histogram chỉ dùng giá trị không NULL. CV không có đơn vị; hai khoảng cách còn lại tính bằng ngày.')
    baseline_intro += image('04_purchase_dates','Phân bố ngày mua đầu và cuối',
        'Ngày đầu là lần đầu quan sát trong bộ dữ liệu. Các tháng ở ranh giới dữ liệu không trọn vẹn, nên không diễn giải độ cao cột thành mùa vụ.')
    baseline_intro += image('05_calendar_count_heatmap','Phân bố toàn bộ 23 cột lịch',
        'Mỗi hàng cộng thành 100% khách. Heatmap giúp thấy trực tiếp mỗi thuộc tính có bao nhiêu số 0, bao nhiêu khách có lịch sử dày hơn. '
        'Ô làm tròn thành 0.0% vẫn có thể chứa một số ít khách; số đếm chính xác được lưu trong JSON.')
    baseline_intro += image('06_calendar_boxes','Box plot 23 cột lịch',
        'Chỉ giữ khách có ít nhất một ngày mua trong cửa sổ 365 ngày, nhưng vẫn giữ số 0 ở từng nhóm lịch. Hộp co về 0 là đặc điểm thật của phân bố thưa.')
    baseline_intro += image('07_calendar_shares','Phân bố lịch tổng thể và trung bình mỗi khách',
        'Hai cách gộp có trọng số khác nhau. Tỷ trọng chưa điều chỉnh cơ hội quan sát lịch, nên chưa gọi là sở thích.')
    baseline_intro += image('08_gaps_by_history','Box plot thuộc tính theo lượng lịch sử',
        'So hình dạng phân bố giữa các nhóm trước khi xem độ ổn định. Nhóm 1–2 ngày mua không có median_gap/CV theo định nghĩa CP2.')
    sections={'baseline':baseline_intro,
        'coverage':image('09_coverage_over_time','Độ phủ qua các ngày chốt','Tỷ lệ có thuộc tính thay đổi cùng lượng lịch sử; bảng bên dưới cung cấp số khách chính xác.'),
        'time':image('10_snapshot_gap_boxes','Phân bố thuộc tính qua 11 snapshot','Đây là phân bố tại từng mốc, tập đủ điều kiện có thể thay đổi. Các biểu đồ tiếp theo mới đo chênh lệch trên cùng khách.'),
        'days_30':image('11_change_gaps_days_30','Box plot thay đổi sau đúng 30 ngày','Tách khách có mua thêm để tránh phần lớn giá trị 0 ở khách không mua thêm che khuất biến động.')+
                  image('12_change_calendar_days_30','Box plot thay đổi phân bố lịch sau đúng 30 ngày','TV biểu diễn mức dịch chuyển toàn bộ phân bố, không chỉ nhãn đứng đầu. Mỗi hộp ghi số khách đủ điều kiện.'),
        'days_90':image('11_change_gaps_days_90','Box plot thay đổi sau đúng 90 ngày','Cùng định nghĩa CP2, ngày chốt cách nhau đúng 90 ngày. Không tính nhịp chỉ từ giao dịch nằm trong một quý.')+
                    image('12_change_calendar_days_90','Box plot thay đổi phân bố lịch sau đúng 90 ngày','Các cửa sổ 365 ngày vẫn chồng lấn; đây là mức cập nhật profile, chưa chứng minh thói quen hằng năm.'),
        'groups':image('13_change_by_history','Box plot biến động theo lượng lịch sử','So riêng các nhóm có mua thêm và đủ lịch sử. Hai hàng cùng mốc đầu 29/4/2020, nhưng tập khách có mua thêm trong 30 và 90 ngày có thể khác nhau.')}
    for key,_ in COMPARISONS:
        sections[key]+=('\n**Đổi mẫu số khi đọc bảng:** các box plot bên trên chỉ xét khách có mua thêm; '
                        'bảng tổng hợp bên dưới gộp cả khách có và không mua thêm. Vì vậy P50 của bảng có thể bằng 0 dù hộp của nhóm mua thêm dịch chuyển rõ.\n\n')
    (DOCS/'nbt_cp3_34_visual_sections.json').write_text(json.dumps(sections,ensure_ascii=False,indent=2),encoding='utf-8')
    (DOCS/'nbt_cp3_34_plot_stats.json').write_text(json.dumps(export,ensure_ascii=False,indent=2),encoding='utf-8')
    con.close()
    print('CP3_FIGURES_COMPLETED',len(export['figures']),flush=True)


if __name__=='__main__':
    main()
