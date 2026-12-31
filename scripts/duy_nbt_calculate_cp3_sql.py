"""Full-population snapshot statistics in DuckDB; export a fixed Spark audit sample."""
import json
import tempfile
from datetime import date,timedelta
from pathlib import Path
import duckdb
from duy_nbt_cp3_config import (RUN_DIR,CUTOFFS,BASELINES,COMPARISONS,AUDIT_CUTOFFS,
                        INJECTION_CUTOFF,INJECTION_DATE,FINAL_CUTOFF,SOURCE_START)

ROOT = Path(__file__).resolve().parents[1]
OUT = RUN_DIR
CALENDARS = [('weekday',7,'isodow(t_dat)'),('month',12,'month(t_dat)'),('quarter',4,'quarter(t_dat)')]
NUMBERS = ['purchase_days_30d','purchase_days_90d','purchase_days_365d','purchase_days_all',
           'median_gap_days','gap_cv','last_gap_days']


def main():
    OUT.mkdir(exist_ok=True)
    con=duckdb.connect()
    con.execute("SET memory_limit='768MB'")
    con.execute('SET threads=2')
    con.execute('SET enable_external_file_cache=false')
    spill=Path(tempfile.mkdtemp(prefix='vsf_cp3_'))
    con.execute(f"SET temp_directory='{spill.as_posix()}'")
    con.execute("SET max_temp_directory_size='8GB'")
    con.execute('SET preserve_insertion_order=false')
    snapshots=OUT/'sql_snapshots'
    snapshots.mkdir(exist_ok=True)
    def parquet(path):
        return f"read_parquet('{(ROOT/path).as_posix()}/*.parquet')"
    con.execute(f"CREATE TABLE customers AS SELECT customer_id FROM {parquet('spark_output/silver/customers')}")
    con.execute(f"CREATE TABLE days AS SELECT DISTINCT customer_id,cast(t_dat as date) t_dat FROM {parquet('spark_output/silver/transactions')} WHERE cast(t_dat as date)<=DATE '{FINAL_CUTOFF}'")
    source=con.execute('SELECT min(t_dat),max(t_dat),count(*) FROM days').fetchone()
    assert source[0]==SOURCE_START and source[1]<=FINAL_CUTOFF
    report={'schema_version':'cp3_34_30_90_v2','engine':'DuckDB '+duckdb.__version__,
            'source':dict(zip(['min_date','max_date','unique_purchase_days'],source)),
            'cutoffs':CUTOFFS,'baselines':BASELINES,'final_cutoff':str(FINAL_CUTOFF),
            'schedule_rule':'30-day grid backwards from final cutoff; complete 365-day source coverage; identical baselines for 30/90-day horizons',
            'coverage':{},'validation':{},'leakage':{},'days_30':[],'days_90':[],
            'quantiles':'exact quantile_cont','cv_comparison_tolerance':1e-10}
    def save():
        (OUT/'metrics.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')

    def build(cutoff, relation='days', universe='customers'):
        count_names=['purchase_days_all']+[f'purchase_days_{n}d' for n in [30,90,365]]
        aggs=['count(*) purchase_days_all','min(t_dat) first_purchase_date','max(t_dat) last_purchase_date',
              'CASE WHEN count(*)>=3 THEN median(gap) END median_gap_days',
              'CASE WHEN count(*)>=3 THEN stddev_pop(gap)/avg(gap) END gap_cv','arg_max(gap,t_dat) last_gap_days']
        for n in [30,90,365]:
            aggs.append(f"count(*) FILTER(WHERE t_dat>=DATE '{cutoff}'-{n-1}) purchase_days_{n}d")
        for label,size,expr in CALENDARS:
            for v in range(1,size+1):
                name=f'purchase_days_{label}_{v:02d}_365d'
                count_names.append(name)
                aggs.append(f"count(*) FILTER(WHERE t_dat>=DATE '{cutoff}'-364 AND {expr}={v}) {name}")
        selects=['c.customer_id',f"DATE '{cutoff}' cutoff_date"]
        selects += [f'coalesce(p.{n},0) {n}' for n in count_names[:4]]
        selects += ['p.last_purchase_date','p.first_purchase_date','p.median_gap_days','p.gap_cv','p.last_gap_days']
        selects += [f'coalesce(p.{n},0) {n}' for n in count_names[4:]]
        return f"""WITH history AS (SELECT customer_id,t_dat,date_diff('day',
        lag(t_dat) over(partition by customer_id order by t_dat),t_dat) gap
        FROM (SELECT DISTINCT customer_id,t_dat FROM {relation} WHERE t_dat<=DATE '{cutoff}')),
        p AS (SELECT customer_id,{','.join(aggs)} FROM history GROUP BY customer_id)
        SELECT {','.join(selects)} FROM {universe} c LEFT JOIN p USING(customer_id)"""

    def mismatches(a,b):
        cols=[r[0] for r in con.execute(f'DESCRIBE {a}').fetchall()]
        expressions=[]
        for n in cols:
            if n=='customer_id': continue
            diff=f'a.{n} IS DISTINCT FROM b.{n}'
            if n=='gap_cv':
                diff=f'(a.{n} IS NULL)<>(b.{n} IS NULL) OR abs(a.{n}-b.{n})>1e-10*greatest(1,abs(a.{n}),abs(b.{n}))'
            expressions.append(f'count(*) FILTER(WHERE {diff}) {n}')
        cursor=con.execute(f"SELECT {','.join(expressions)},count(*) FILTER(WHERE a.customer_id IS NULL OR b.customer_id IS NULL) missing_customer_rows FROM {a} a FULL JOIN {b} b USING(customer_id)")
        return dict(zip([d[0] for d in cursor.description],cursor.fetchone()))

    for i,cutoff in enumerate(CUTOFFS):
        name=f'p{i}'
        snapshot=snapshots/(cutoff+'.parquet')
        if not snapshot.exists():
            con.execute(f"COPY ({build(cutoff)}) TO '{snapshot.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{snapshot.as_posix()}')")
        columns=[r[0] for r in con.execute(f'DESCRIBE {name}').fetchall()]
        exprs=['count(*) customers']+[f'count({n}) {n}_non_null' for n in columns]
        exprs += [f'count(*) FILTER(WHERE {condition}) {label}' for condition,label in
                  [('purchase_days_all=0','cold'),('purchase_days_all between 1 and 2','history_1_2'),
                   ('purchase_days_all between 3 and 5','history_3_5'),('purchase_days_all between 6 and 10','history_6_10'),
                   ('purchase_days_all>10','history_11_plus'),('purchase_days_365d=0','zero_recent')]]
        cursor=con.execute(f"SELECT {','.join(exprs)} FROM {name}")
        report['coverage'][cutoff]=dict(zip([d[0] for d in cursor.description],cursor.fetchone()))
        conditions=['customer_id IS NULL','cutoff_date IS NULL','purchase_days_30d<0',
                    'purchase_days_30d>purchase_days_90d','purchase_days_90d>purchase_days_365d',
                    'purchase_days_365d>purchase_days_all','first_purchase_date>last_purchase_date',
                    'last_purchase_date>cutoff_date',
                    '(purchase_days_all=0)<>(first_purchase_date IS NULL)',
                    '(purchase_days_all=0)<>(last_purchase_date IS NULL)']
        for n,minimum in [('median_gap_days',3),('gap_cv',3),('last_gap_days',2)]:
            conditions += [f'(purchase_days_all<{minimum})<>({n} IS NULL)',f'{n}<0']
            if n!='gap_cv': conditions.append(f'{n}=0')
        for label,size,_ in CALENDARS:
            names=[f'purchase_days_{label}_{v:02d}_365d' for v in range(1,size+1)]
            conditions += [f"({'+'.join(names)})<>purchase_days_365d"]+[f'{n} IS NULL OR {n}<0' for n in names]
        for q in range(1,5):
            months='+'.join(f'purchase_days_month_{m:02d}_365d' for m in range(3*q-2,3*q+1))
            conditions.append(f'purchase_days_quarter_{q:02d}_365d<>({months})')
        invalid=con.execute(f"SELECT count(*) FROM {name} WHERE "+' OR '.join(f'({c})' for c in conditions)).fetchone()[0]
        n,unique=con.execute(f'SELECT count(*),count(distinct customer_id) FROM {name}').fetchone()
        report['validation'][cutoff]={'customers':n,'duplicate_rows':n-unique,'invalid_rows':invalid,'assertions_passed':invalid==0 and n==unique}
        if cutoff in AUDIT_CUTOFFS[:-1]:
            con.execute(f"CREATE OR REPLACE VIEW truncated AS SELECT * FROM days WHERE t_dat<=DATE '{cutoff}'")
            con.execute('CREATE TABLE check_profile AS '+build(cutoff,'truncated'))
            report['leakage'][cutoff]=mismatches(name,'check_profile')
            con.execute('DROP TABLE check_profile')
        save()
        print('SQL_SNAPSHOT_DONE',cutoff,flush=True)

    con.execute('CREATE TABLE final_rebuilt AS '+build('2020-07-28'))
    con.execute(f"CREATE VIEW saved_cp2 AS SELECT * FROM {parquet('spark_output/profile_nbt_34_20200728')}")
    report['saved_cp2_vs_rebuilt']=mismatches('saved_cp2','final_rebuilt')
    con.execute(f"CREATE VIEW injected AS SELECT * FROM days UNION ALL SELECT customer_id,DATE '{INJECTION_DATE}' t_dat FROM customers")
    con.execute('CREATE TABLE check_injected AS '+build(INJECTION_CUTOFF,'injected'))
    report['injected_future']=mismatches('p'+str(CUTOFFS.index(INJECTION_CUTOFF)),'check_injected')
    report['injection']={'cutoff':INJECTION_CUTOFF,'future_date':INJECTION_DATE}
    con.execute('DROP TABLE final_rebuilt')
    con.execute('DROP TABLE check_injected')
    save()

    for label,horizon in COMPARISONS:
        for start in BASELINES:
            end=(date.fromisoformat(start)+timedelta(days=horizon)).isoformat()
            i=CUTOFFS.index(end)
            j=CUTOFFS.index(start)
            assert (date.fromisoformat(end)-date.fromisoformat(start)).days==horizon
            selects=["CASE WHEN a.purchase_days_all=0 THEN '0' WHEN a.purchase_days_all<=2 THEN '1-2' WHEN a.purchase_days_all<=5 THEN '3-5' WHEN a.purchase_days_all<=10 THEN '6-10' ELSE '11+' END history_group",
                     "CASE WHEN b.purchase_days_all>a.purchase_days_all THEN 'new_purchase' ELSE 'no_new_purchase' END activity"]
            metric_names=[]
            for n in NUMBERS:
                metric_names.append(n+'_abs_change')
                diff=f'abs(b.{n}-a.{n})'
                if n=='gap_cv': diff=f'CASE WHEN {diff}<=1e-10 THEN 0 ELSE {diff} END'
                selects.append(f'{diff} {n}_abs_change')
            for cal,size,_ in CALENDARS:
                metric_names.append(cal+'_tv')
                terms=[f'abs(a.purchase_days_{cal}_{v:02d}_365d/a.purchase_days_365d-b.purchase_days_{cal}_{v:02d}_365d/b.purchase_days_365d)' for v in range(1,size+1)]
                selects.append(f"CASE WHEN a.purchase_days_365d>0 AND b.purchase_days_365d>0 THEN ({'+'.join(terms)})/2 END {cal}_tv")
            selects.append("CASE WHEN b.purchase_days_all<a.purchase_days_all OR (a.purchase_days_all>0 AND a.first_purchase_date IS DISTINCT FROM b.first_purchase_date) OR (a.purchase_days_all=b.purchase_days_all AND (a.last_purchase_date IS DISTINCT FROM b.last_purchase_date OR a.last_gap_days IS DISTINCT FROM b.last_gap_days)) THEN 1 ELSE 0 END structural_violation")
            con.execute(f"CREATE OR REPLACE TABLE differences AS SELECT {','.join(selects)} FROM p{j} a JOIN p{i} b USING(customer_id)")
            aggs=['count(*) customers','sum(structural_violation) structural_violations']
            for n in metric_names:
                aggs += [f'count({n}) {n}_eligible',f'quantile_cont({n},[0.5,0.9]) {n}_p50_p90',f'count(*) FILTER(WHERE {n}=0) {n}_zero']
            cursor=con.execute(f"SELECT history_group,activity,grouping(history_group) overall,{','.join(aggs)} FROM differences GROUP BY GROUPING SETS ((),(history_group,activity))")
            rows=[dict(zip([d[0] for d in cursor.description],r)) for r in cursor.fetchall()]
            overall=None
            groups=[]
            for row in rows:
                if row.pop('overall'):
                    row.pop('history_group'); row.pop('activity'); overall=row
                else: groups.append(row)
            assert overall['customers']==1371980
            assert sum(g['customers'] for g in groups)==overall['customers']
            report[label].append({'start':start,'end':end,'elapsed_days':horizon,
                                  'overall':overall,'by_history_activity':groups})
            save()
            print('SQL_DRIFT_DONE',label,start,end,flush=True)

    sample=OUT/'spark_sample'
    sample.mkdir(exist_ok=True)
    con.execute('CREATE TABLE sample_customers AS SELECT customer_id FROM customers ORDER BY md5(customer_id) LIMIT 10000')
    con.execute('CREATE TABLE sample_days AS SELECT d.* FROM days d JOIN sample_customers USING(customer_id)')
    for relation,filename in [('sample_customers','customers'),('sample_days','transactions')]:
        con.execute(f"COPY {relation} TO '{(sample/(filename+'.parquet')).as_posix()}' (FORMAT PARQUET)")
    for cutoff in AUDIT_CUTOFFS:
        con.execute(f"COPY ({build(cutoff,'sample_days','sample_customers')}) TO '{(sample/(cutoff+'.parquet')).as_posix()}' (FORMAT PARQUET)")
    (sample/'manifest.json').write_text(json.dumps({'schema_version':report['schema_version'],
        'cutoffs':AUDIT_CUTOFFS,'injection_cutoff':INJECTION_CUTOFF,'injection_date':INJECTION_DATE}),encoding='utf-8')
    con.close()
    print('CP3_SQL_COMPLETED',flush=True)


if __name__=='__main__':
    main()
