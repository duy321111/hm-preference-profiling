"""Independent DuckDB recomputation of all approved CP2 fields from Silver."""
import json
import tempfile
from pathlib import Path
import duckdb
from duy_nbt_cp3_config import RUN_DIR

ROOT = Path(__file__).resolve().parents[1]
OUT = RUN_DIR
OUT.mkdir(exist_ok=True)
con = duckdb.connect()
con.execute("SET memory_limit='512MB'")
con.execute("SET threads=1")
con.execute('SET enable_external_file_cache=false')
spill=Path(tempfile.mkdtemp(prefix='vsf_cp2_audit_'))
con.execute(f"SET temp_directory='{spill.as_posix()}'")

def parquet(path):
    return f"read_parquet('{(ROOT/path).as_posix()}/*.parquet')"

con.execute(f"CREATE VIEW customers AS SELECT customer_id FROM {parquet('spark_output/silver/customers')}")
con.execute(f"CREATE VIEW actual AS SELECT * FROM {parquet('spark_output/profile_nbt_34_20200728')}")
con.execute(f"""CREATE TABLE days AS
 SELECT customer_id, t_dat, date_diff('day', lag(t_dat) over(partition by customer_id order by t_dat),t_dat) gap
 FROM (SELECT DISTINCT customer_id, cast(t_dat as date) t_dat
 FROM {parquet('spark_output/silver/transactions')} WHERE cast(t_dat as date)<=DATE '2020-07-28')""")
aggregates = ["count(*) purchase_days_all", "min(t_dat) first_purchase_date", "max(t_dat) last_purchase_date",
              "CASE WHEN count(*)>=3 THEN median(gap) END median_gap_days",
              "CASE WHEN count(*)>=3 THEN stddev_pop(gap)/avg(gap) END gap_cv",
              "arg_max(gap,t_dat) last_gap_days"]
counts = []
for n in [30, 90, 365]:
    name = f"purchase_days_{n}d"
    counts.append(name)
    aggregates.append(f"count(*) FILTER(WHERE t_dat>=DATE '2020-07-28'-{n-1}) {name}")
for label, size, expr in [("weekday",7,"isodow(t_dat)"),("month",12,"month(t_dat)"),("quarter",4,"quarter(t_dat)")]:
    for v in range(1,size+1):
        name = f"purchase_days_{label}_{v:02d}_365d"
        counts.append(name)
        aggregates.append(f"count(*) FILTER(WHERE t_dat>=DATE '2020-07-28'-364 AND {expr}={v}) {name}")
con.execute("CREATE TABLE computed AS SELECT customer_id,"+",".join(aggregates)+" FROM days GROUP BY customer_id")
columns = [r[0] for r in con.execute("DESCRIBE actual").fetchall()]
selects = ["c.customer_id", "DATE '2020-07-28' cutoff_date"]
for name in columns:
    if name in ['customer_id','cutoff_date']:
        continue
    selects.append(f"coalesce(p.{name},0) {name}" if name in counts+['purchase_days_all'] else f"p.{name}")
con.execute("CREATE VIEW expected AS SELECT "+",".join(selects)+" FROM customers c LEFT JOIN computed p USING(customer_id)")
checks = []
for name in columns:
    if name == 'customer_id':
        continue
    mismatch = f"a.{name} IS DISTINCT FROM e.{name}"
    if name == 'gap_cv':
        mismatch = f"(a.{name} IS NULL)<>(e.{name} IS NULL) OR abs(a.{name}-e.{name})>1e-10*greatest(1,abs(a.{name}),abs(e.{name}))"
    checks.append(f"count(*) FILTER(WHERE {mismatch}) {name}")
cursor = con.execute("SELECT "+",".join(checks)+" FROM actual a FULL JOIN expected e USING(customer_id)")
result = {"engine": "DuckDB "+duckdb.__version__, "cutoff":"2020-07-28", "cv_tolerance":1e-10,
          "mismatches": dict(zip([d[0] for d in cursor.description],cursor.fetchone()))}
result['counts'] = dict(zip(['source_customers','actual_rows','actual_unique_customers','missing_customers','unknown_customers'],
    con.execute("""SELECT (SELECT count(*) FROM customers),(SELECT count(*) FROM actual),
    (SELECT count(distinct customer_id) FROM actual),
    (SELECT count(*) FROM customers ANTI JOIN actual USING(customer_id)),
    (SELECT count(*) FROM actual ANTI JOIN customers USING(customer_id))""").fetchone()))
result['max_cv_absolute_difference'] = con.execute("SELECT max(abs(a.gap_cv-e.gap_cv)) FROM actual a JOIN expected e USING(customer_id)").fetchone()[0]
(OUT/'independent_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2),flush=True)
