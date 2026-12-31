"""Cross-check the production Spark builder against independent SQL on 10k customers."""
import json
import argparse
from pathlib import Path
from pyspark.sql import functions as F
from duy_nbt_profile import build_profile, validate_profile
from duy_nbt_cp3_helpers import compare_values
from spark_session import create_spark


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root',default='/output/cp3_34_30_90_v2')
    args=parser.parse_args()
    root=Path(args.run_root)
    sample=root/'spark_sample'
    manifest=json.loads((sample/'manifest.json').read_text(encoding='utf-8'))
    spark=create_spark('cp3-fixed-sample','ERROR')
    report={'customers':10000,'selection':'first 10000 ordered by md5(customer_id)',
            'builder':'duy_nbt_profile.build_profile','schema_version':manifest['schema_version'],
            'cutoffs':{},'leakage':{},'injected_future':{}}
    try:
        customers=spark.read.parquet(str(sample/'customers.parquet')).cache()
        transactions=spark.read.parquet(str(sample/'transactions.parquet')).cache()
        for cutoff in manifest['cutoffs']:
            profile=build_profile(customers,transactions,cutoff).cache()
            validate_profile(profile,customers,10000)
            expected=spark.read.parquet(str(sample/(cutoff+'.parquet')))
            report['cutoffs'][cutoff]=compare_values(profile,expected)
            if cutoff!=manifest['cutoffs'][-1]:
                truncated=build_profile(customers,transactions.where(F.col('t_dat')<=F.lit(cutoff)),cutoff)
                report['leakage'][cutoff]=compare_values(profile,truncated)
            if cutoff==manifest['injection_cutoff']:
                future=customers.select('customer_id',F.lit(manifest['injection_date']).cast('date').alias('t_dat'))
                injected=build_profile(customers,transactions.unionByName(future),cutoff)
                report['injected_future']=compare_values(profile,injected)
            profile.unpersist()
            (root/'spark_sample_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print('SPARK_SAMPLE_DONE',cutoff,flush=True)
        print('SPARK_SAMPLE_COMPLETED',flush=True)
    finally:
        spark.stop()


if __name__=='__main__':
    main()
