"""Independent exact-day and refreshed-window invariants on all 16 pairs."""
import json
import tempfile
from datetime import date,timedelta
from pathlib import Path
import duckdb
from duy_nbt_cp3_config import RUN_DIR,CUTOFFS,BASELINES,COMPARISONS,SOURCE_START,FINAL_CUTOFF


def main():
    metrics=json.loads((RUN_DIR/'metrics.json').read_text(encoding='utf-8'))
    assert metrics['cutoffs']==CUTOFFS and metrics['baselines']==BASELINES
    assert metrics['source']['max_date']<=str(FINAL_CUTOFF)
    con=duckdb.connect()
    con.execute("SET memory_limit='512MB'")
    con.execute('SET threads=1')
    con.execute(f"SET temp_directory='{Path(tempfile.mkdtemp(prefix='vsf_cp3_check_')).as_posix()}'")
    output={'schema_version':metrics['schema_version'],'pairs':[]}
    for key,horizon in COMPARISONS:
        assert [p['start'] for p in metrics[key]]==BASELINES
        for pair in metrics[key]:
            start,end=pair['start'],pair['end']
            assert (date.fromisoformat(end)-date.fromisoformat(start)).days==horizon
            assert end<=str(FINAL_CUTOFF)
            assert (date.fromisoformat(start)-SOURCE_START).days+1>=365
            a=(RUN_DIR/'sql_snapshots'/(start+'.parquet')).as_posix()
            b=(RUN_DIR/'sql_snapshots'/(end+'.parquet')).as_posix()
            cursor=con.execute(f"""SELECT count(*) customers,
                count(*) FILTER(WHERE b.purchase_days_{horizon}d <> b.purchase_days_all-a.purchase_days_all) window_refresh_violations,
                count(*) FILTER(WHERE a.cutoff_date<>DATE '{start}' OR b.cutoff_date<>DATE '{end}') cutoff_violations,
                count(*) FILTER(WHERE b.purchase_days_all<a.purchase_days_all) history_count_violations,
                count(*) FILTER(WHERE b.purchase_days_all=a.purchase_days_all AND (
                    a.median_gap_days IS DISTINCT FROM b.median_gap_days OR
                    (a.gap_cv IS NULL)<>(b.gap_cv IS NULL) OR abs(a.gap_cv-b.gap_cv)>1e-10)) unchanged_history_violations
                FROM read_parquet('{a}') a JOIN read_parquet('{b}') b USING(customer_id)""")
            row=dict(zip([c[0] for c in cursor.description],cursor.fetchone()))
            assert row['customers']==1371980
            assert all(v==0 for k,v in row.items() if k.endswith('_violations')),row
            output['pairs'].append(dict(start=start,end=end,horizon_days=horizon,**row))
    output['passed']=True
    (RUN_DIR/'exact_day_validation.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    con.close()
    print('EXACT_DAY_VALIDATION_PASSED: 16 pairs; refreshed-window identity and unchanged-history checks on full population')


if __name__=='__main__':main()
