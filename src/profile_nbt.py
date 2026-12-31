"""Build one timing profile per customer using history available at a cutoff."""

import argparse
import json
from datetime import date
from pathlib import Path

from pyspark.sql import Window, functions as F
from pyspark import StorageLevel

from data_paths import SILVER
from spark_session import create_spark
from profile_nbt_details import add_timing_details, validate_timing_details, PROFILE_COLUMNS


def build_legacy_profile(customers, transactions, cutoff="2020-07-28"):
    """365/180 day windows include cutoff and the preceding 364/179 days.

    Median gaps use all observed purchase days, with at least three days.
    Calendar-quarter/weekday modes use 365 days. Ties: population day frequency,
    then numeric label (Monday=1; Q1=Jan-Mar, Q2=Apr-Jun, Q3=Jul-Sep, Q4=Oct-Dec).
    """
    cutoff = date.fromisoformat(str(cutoff))
    end = F.lit(cutoff)
    universe = customers.select("customer_id")
    if universe.where(F.col("customer_id").isNull()).limit(1).count():
        raise ValueError("Customer IDs must be non-null")
    if universe.groupBy("customer_id").count().where("count > 1").limit(1).count():
        raise ValueError("Customer IDs must be unique")

    history = transactions.select("customer_id", F.to_date("t_dat").alias("t_dat"))
    if history.where(F.col("customer_id").isNull() | F.col("t_dat").isNull()).limit(1).count():
        raise ValueError("Transaction customer/date must be valid and non-null")
    days = history.where(F.col("t_dat") <= end).dropDuplicates(["customer_id", "t_dat"])
    if days.join(universe, "customer_id", "left_anti").limit(1).count():
        raise ValueError("Transactions reference customers outside the customer table")

    days = days.withColumn("gap", F.datediff(
        "t_dat", F.lag("t_dat").over(Window.partitionBy("customer_id").orderBy("t_dat"))
    ))
    counts = days.groupBy("customer_id").agg(
        F.count("*").alias("purchase_days_all"),
        F.sum(F.when(F.col("t_dat") >= F.date_sub(end, 364), 1).otherwise(0)).alias("purchase_days_365d"),
        F.sum(F.when(F.col("t_dat") >= F.date_sub(end, 179), 1).otherwise(0)).alias("purchase_days_180d"),
        F.max("t_dat").alias("last_purchase_date"),
        F.expr("percentile(gap, 0.5)").alias("median_gap_days"),
    ).withColumn("median_gap_days", F.when(F.col("purchase_days_all") >= 3, F.col("median_gap_days")))
    recent = days.where(F.col("t_dat") >= F.date_sub(end, 364)).withColumn(
        "weekday", F.pmod(F.dayofweek("t_dat") + F.lit(5), F.lit(7)) + F.lit(1)
    ).withColumn(
        "quarter", F.quarter("t_dat")
    )

    def mode(label):
        individual = recent.groupBy("customer_id", label).count().withColumnRenamed("count", "n")
        population = recent.groupBy(label).count().withColumnRenamed("count", "population_n")
        rank = Window.partitionBy("customer_id").orderBy(F.desc("n"), F.desc("population_n"), F.asc(label))
        return individual.join(population, label).withColumn("rank", F.row_number().over(rank)).where("rank = 1").select(
            "customer_id", F.col(label).alias(f"preferred_{label}"), F.col("n").alias(f"_{label}_days")
        )

    result = universe.join(counts, "customer_id", "left")
    for label in ("weekday", "quarter"):
        result = result.join(mode(label), "customer_id", "left").withColumn(
            f"preferred_{label}_share", F.col(f"_{label}_days") / F.col("purchase_days_365d")
        ).drop(f"_{label}_days")
    result = result.fillna(0, subset=["purchase_days_all", "purchase_days_365d", "purchase_days_180d"]).withColumn(
        "days_since_last", F.datediff(end, "last_purchase_date")
    ).withColumn("cutoff_date", end)
    return result


def validate_legacy_profile(profile, customers, expected_customers=None, expected_cold=None):
    """CP2 assertions, including window consistency and cold-start nulls."""
    n = profile.count()
    if n != customers.count() or n != profile.select("customer_id").distinct().count():
        raise ValueError("Profile must contain exactly one row per customer")
    if profile.select("customer_id").join(customers.select("customer_id"), "customer_id", "left_anti").limit(1).count():
        raise ValueError("Profile contains customers outside the customer table")
    if expected_customers is not None and n != expected_customers:
        raise ValueError(f"Expected {expected_customers} customers, got {n}")
    invalid = profile.where("""
        customer_id IS NULL OR cutoff_date IS NULL
        OR purchase_days_all IS NULL OR purchase_days_365d IS NULL OR purchase_days_180d IS NULL
        OR purchase_days_180d > purchase_days_365d OR purchase_days_365d > purchase_days_all
        OR purchase_days_180d < 0 OR last_purchase_date > cutoff_date OR days_since_last < 0
        OR (purchase_days_all < 3 AND median_gap_days IS NOT NULL)
        OR (purchase_days_all >= 3 AND (median_gap_days IS NULL OR median_gap_days <= 0))
        OR (purchase_days_all = 0 AND (last_purchase_date IS NOT NULL OR days_since_last IS NOT NULL))
        OR (purchase_days_all > 0 AND (last_purchase_date IS NULL OR days_since_last IS NULL))
        OR (purchase_days_365d = 0 AND (preferred_weekday IS NOT NULL OR preferred_quarter IS NOT NULL
            OR preferred_weekday_share IS NOT NULL OR preferred_quarter_share IS NOT NULL))
        OR (purchase_days_365d > 0 AND (preferred_weekday IS NULL OR preferred_quarter IS NULL
            OR preferred_weekday_share IS NULL OR preferred_quarter_share IS NULL
            OR preferred_weekday NOT BETWEEN 1 AND 7 OR preferred_quarter NOT BETWEEN 1 AND 4
            OR preferred_weekday_share <= 0 OR preferred_weekday_share > 1
            OR preferred_quarter_share <= 0 OR preferred_quarter_share > 1))
    """).limit(1).count()
    if invalid:
        raise ValueError("Invalid timing profile values")
    cold = profile.where("purchase_days_all = 0").count()
    if expected_cold is not None and cold != expected_cold:
        raise ValueError(f"Expected {expected_cold} cold customers, got {cold}")
    return {"customers": n, "cold_customers": cold}


def build_profile(customers, transactions, cutoff="2020-07-28"):
    """Approved 34-column schema. Unique purchase dates through cutoff only."""
    cutoff = date.fromisoformat(str(cutoff))
    end = F.lit(cutoff)
    universe = customers.select("customer_id")
    if universe.where("customer_id IS NULL").limit(1).count() or universe.groupBy("customer_id").count().where("count > 1").limit(1).count():
        raise ValueError("Customer IDs must be unique and non-null")
    history = transactions.select("customer_id", F.to_date("t_dat").alias("t_dat"))
    if history.where("customer_id IS NULL OR t_dat IS NULL").limit(1).count():
        raise ValueError("Invalid transaction customer/date")
    days = history.where(F.col("t_dat") <= end).dropDuplicates(["customer_id", "t_dat"])
    if days.join(universe, "customer_id", "left_anti").limit(1).count():
        raise ValueError("Unknown customer in history")
    days = days.withColumn("gap", F.datediff("t_dat", F.lag("t_dat").over(
        Window.partitionBy("customer_id").orderBy("t_dat"))))
    counts = days.groupBy("customer_id").agg(
        F.count("*").alias("purchase_days_all"),
        F.sum(F.when(F.col("t_dat") >= F.date_sub(end,364),1).otherwise(0)).alias("purchase_days_365d"),
        F.max("t_dat").alias("last_purchase_date"),
        F.expr("percentile(gap, 0.5)").alias("median_gap_days"),
    )
    base = universe.join(counts,"customer_id","left").fillna(0,subset=["purchase_days_all","purchase_days_365d"])
    base = base.withColumn("median_gap_days",F.when(F.col("purchase_days_all")>=3,F.col("median_gap_days"))).withColumn("cutoff_date",end)
    return add_timing_details(base,days,cutoff).select(*PROFILE_COLUMNS)


def validate_profile(profile, customers, expected_customers=None, expected_cold=None):
    # Historical CP3 migration still validates the archived 12-column schema.
    if "days_since_last" in profile.columns:
        return validate_legacy_profile(profile,customers,expected_customers,expected_cold)
    if profile.columns != PROFILE_COLUMNS:
        raise ValueError("Expected approved 34-column profile in dictionary order")
    n=profile.count()
    if n!=customers.count() or n!=profile.select("customer_id").distinct().count():
        raise ValueError("Expected one row per customer")
    if profile.select("customer_id").join(customers.select("customer_id"),"customer_id","left_anti").limit(1).count():
        raise ValueError("Unknown profile customer")
    validate_timing_details(profile)
    cold=profile.where("purchase_days_all=0").count()
    if expected_customers is not None and n!=expected_customers:
        raise ValueError("Unexpected customer count")
    if expected_cold is not None and cold!=expected_cold:
        raise ValueError("Unexpected cold customer count")
    return {"customers":n,"cold_customers":cold}


def describe_profile(profile):
    """Aggregate metrics only; no customer identifiers exported."""
    names=[name for name,kind in profile.dtypes if kind not in ("string","date")]
    aggs=[F.count("*").alias("customers"),F.max("last_purchase_date").alias("latest_purchase_date"),
          F.count("last_purchase_date").alias("last_purchase_date_non_null"),
          F.sum(F.when((F.col("purchase_days_all")>0)&(F.col("purchase_days_365d")==0),1).otherwise(0)).alias("inactive_365d"),
          F.sum(F.when(F.col("purchase_days_all").between(1,2),1).otherwise(0)).alias("one_or_two_purchase_days")]
    if "first_purchase_date" in profile.columns:
        aggs.append(F.count("first_purchase_date").alias("first_purchase_date_non_null"))
    for name in names:
        aggs.extend([F.count(name).alias(name+"_non_null"),F.expr(f"percentile_approx({name}, array(0.1,0.5,0.9),10000)").alias(name+"_p10_p50_p90")])
    result=profile.agg(*aggs).first().asDict()
    result["labels"]={}
    for name in ["preferred_weekday","preferred_quarter"]:
        if name in profile.columns:
            result["labels"][name]=[r.asDict() for r in profile.groupBy(name).count().orderBy(F.col(name).asc_nulls_first()).collect()]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=SILVER)
    parser.add_argument("--output", required=True, help="New Parquet directory; existing data is never overwritten")
    parser.add_argument("--cutoff", default="2020-07-28", type=date.fromisoformat)
    parser.add_argument("--expected-customers", type=int)
    parser.add_argument("--expected-cold", type=int)
    parser.add_argument("--report", help="Optional new JSON report path outside the Parquet directory")
    args = parser.parse_args()
    if args.report:
        report_path = Path(args.report).resolve()
        output_path = Path(args.output).resolve()
        if report_path == output_path or output_path in report_path.parents:
            parser.error("Report must be outside the Parquet directory")
        if report_path.exists() or not report_path.parent.is_dir():
            parser.error("Report must be a new file in an existing directory")
    spark = create_spark("hm-profile-nbt")
    try:
        customers = spark.read.parquet(f"{args.input}/customers")
        transactions = spark.read.parquet(f"{args.input}/transactions")
        profile = build_profile(customers, transactions, str(args.cutoff)).persist(StorageLevel.DISK_ONLY)
        print(validate_profile(profile, customers, args.expected_customers, args.expected_cold), flush=True)
        profile.write.mode("errorifexists").parquet(args.output)
        saved = spark.read.parquet(args.output)
        print(validate_profile(saved, customers, args.expected_customers, args.expected_cold), flush=True)
        if args.report:
            report = {"input": args.input, "output": args.output, "cutoff": str(args.cutoff),
                      "schema_version": "nbt_cp2_34_v1", "columns": profile.columns,
                      "spark_version": spark.version, "calendar_basis": "calendar_quarter", **describe_profile(profile)}
            with Path(args.report).open("x", encoding="utf-8") as stream:
                json.dump(report, stream, ensure_ascii=False, indent=2, default=str)
        print(f"PROFILE_NBT_COMPLETED: {args.output}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
