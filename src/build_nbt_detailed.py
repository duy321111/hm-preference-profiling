"""Build expanded CP2 to a fresh destination and verify legacy columns unchanged."""

import argparse
import json
from pathlib import Path

from pyspark import StorageLevel
from pyspark.sql import functions as F

from profile_nbt import build_profile, validate_profile, describe_profile
from spark_session import create_spark


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='/output/silver')
    parser.add_argument('--previous', default='/output/profile_nbt_detailed_20200728_v5')
    parser.add_argument('--output', required=True)
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    if Path(args.output).exists() or Path(args.report).exists():
        parser.error('Use new output and report paths; existing data is preserved')
    spark = create_spark('hm-nbt-detailed-cp2')
    try:
        customers = spark.read.parquet(args.input+'/customers')
        transactions = spark.read.parquet(args.input+'/transactions')
        old = spark.read.parquet(args.previous)
        cutoff_values = old.select('cutoff_date').distinct().collect()
        if len(cutoff_values) != 1:
            raise ValueError('Expected one cutoff in previous profile')
        cutoff = cutoff_values[0].cutoff_date
        from profile_nbt_details import PROFILE_COLUMNS
        retained = [c for c in PROFILE_COLUMNS if c != 'last_gap_days']
        if set(retained).issubset(old.columns):
            # Reuse previously verified aggregates. Compute only the new gap from Silver.
            dates = transactions.select('customer_id', F.to_date('t_dat').alias('t_dat')).where(F.col('t_dat') <= F.lit(cutoff))
            previous_dates = (dates.groupBy("customer_id").agg(
                F.sort_array(F.collect_set("t_dat"),asc=False).alias("_dates"))
                .select("customer_id",F.element_at("_dates",1).alias("_source_last"),
                        F.when(F.size("_dates")>=2,F.element_at("_dates",2)).alias("_previous_date"))
                .persist(StorageLevel.DISK_ONLY))
            joined = old.select(*retained).join(previous_dates,'customer_id','left')
            if joined.where(~F.col('_source_last').eqNullSafe(F.col('last_purchase_date'))).limit(1).count():
                raise ValueError('Latest dates differ from previous profile')
            profile = joined.withColumn('last_gap_days',F.datediff('last_purchase_date','_previous_date')).select(*PROFILE_COLUMNS)
        else:
            profile = build_profile(customers, transactions, str(cutoff))
        profile = profile.persist(StorageLevel.DISK_ONLY)
        validation = validate_profile(profile, customers, old.count(), old.where('purchase_days_all=0').count())
        legacy_columns = [c for c in old.columns if c in profile.columns]
        legacy = profile.select(*legacy_columns)
        old_retained = old.select(*legacy_columns)
        if old_retained.exceptAll(legacy).limit(1).count() or legacy.exceptAll(old_retained).limit(1).count():
            raise ValueError('Legacy CP2 values changed')
        print('Legacy columns verified unchanged; writing detailed profile', flush=True)
        profile.coalesce(16).write.mode('errorifexists').parquet(args.output)
        saved = spark.read.parquet(args.output)
        validate_profile(saved, customers, validation['customers'], validation['cold_customers'])
        report = {'schema_version':'nbt_cp2_34_v1', 'input':args.input, 'output':args.output,
                  'cutoff':str(cutoff), 'spark_version':spark.version, 'calendar_basis':'calendar_quarter',
                  'columns':profile.columns, 'legacy_columns':legacy_columns,
                  'legacy_values_unchanged':True, 'validation':validation, **describe_profile(saved)}
        with Path(args.report).open('x', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        print('NBT_DETAILED_CP2_COMPLETED', flush=True)
    finally:
        spark.stop()


if __name__ == '__main__':
    main()
