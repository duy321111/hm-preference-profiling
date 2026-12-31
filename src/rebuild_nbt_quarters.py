"""Recompute calendar quarters from Silver; preserve unrelated CP2/CP3 fields."""

import argparse
import json
import math
from pathlib import Path

from pyspark import StorageLevel
from pyspark.sql import Window, functions as F

from evaluate_nbt import PERIODS, distribution, evaluate, period_days
from duy_nbt_profile import describe_profile, validate_profile
from spark_session import create_spark


def quarter_preferences(days, groups=(), cache_counts=False):
    """Input is unique customer/date purchase days already bounded by caller."""
    groups = list(groups)
    keys = groups + ["customer_id"]
    counts = days.withColumn("quarter", F.quarter("t_dat")).groupBy(*keys, "quarter").count()
    if cache_counts:
        counts = counts.persist(StorageLevel.DISK_ONLY)
    population = counts.groupBy(*groups, "quarter").agg(F.sum("count").alias("population_days"))
    ranked = counts.join(F.broadcast(population), groups + ["quarter"])
    order = Window.partitionBy(*keys).orderBy(F.desc("count"), F.desc("population_days"), F.asc("quarter"))
    total = Window.partitionBy(*keys)
    return ranked.withColumn("total_days", F.sum("count").over(total)).withColumn(
        "rank", F.row_number().over(order)
    ).where("rank = 1").select(*keys, F.col("quarter").alias("preferred_quarter"),
                              (F.col("count") / F.col("total_days")).alias("preferred_quarter_share"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="/output/silver")
    parser.add_argument("--cp2-source", default="/output/profile_nbt_20200728")
    parser.add_argument("--cp3-source", default="/output/nbt_cp3_20200728/features")
    parser.add_argument("--output", required=True, help="New staging directory; no source data is overwritten")
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        parser.error("Output already exists; choose a fresh staging directory")
    old_report = json.loads((Path(args.cp3_source).parent / "report.json").read_text(encoding="utf-8"))
    spark = create_spark("hm-rebuild-nbt-calendar-quarters")
    try:
        customers = spark.read.parquet(f"{args.input}/customers")
        old_cp2 = spark.read.parquet(args.cp2_source)
        old_cp3 = spark.read.parquet(args.cp3_source)
        if "preferred_season" not in old_cp2.columns or "preferred_season" not in old_cp3.columns:
            raise ValueError("This migration expects the old season schema")
        print("Preparing distinct purchase days through 2020-07-28...", flush=True)
        days = (spark.read.parquet(f"{args.input}/transactions").select("customer_id", "t_dat")
                .where(F.col("t_dat") <= F.lit("2020-07-28").cast("date"))
                .dropDuplicates(["customer_id", "t_dat"]).persist(StorageLevel.DISK_ONLY))
        print(f"Distinct purchase days: {days.count()}", flush=True)
        recent = days.where(F.col("t_dat") >= F.date_sub(F.lit("2020-07-28").cast("date"), 364))
        quarters = quarter_preferences(recent, cache_counts=True)
        cp2 = old_cp2.drop("preferred_season", "preferred_season_share").join(quarters, "customer_id", "left").cache()
        validation = validate_profile(cp2, customers, 1371980, 52577)
        print(f"CP2 calendar-quarter validation: {validation}", flush=True)
        cp2.coalesce(16).write.mode("errorifexists").parquet(str(output / "cp2"))
        validate_profile(spark.read.parquet(str(output / "cp2")), customers, 1371980, 52577)
        cp2_report = {"input": args.input, "output": "/output/profile_nbt_20200728", "cutoff": "2020-07-28",
                      "spark_version": spark.version, "calendar_basis": "calendar_quarter",
                      "validation": validation, **describe_profile(cp2)}
        with (output / "cp2_report.json").open("x", encoding="utf-8") as stream:
            json.dump(cp2_report, stream, ensure_ascii=False, indent=2, default=str)
        cp2.unpersist()
        print("CP2 written; recomputing full/odd/even quarter labels...", flush=True)
        bounded = period_days(days)
        full = bounded.withColumn("split", F.lit("all"))
        halves = bounded.withColumn("split", F.when(F.col("day_number") % 2 == 1, "odd").otherwise("even"))
        quarters = quarter_preferences(full.unionByName(halves), ["period", "split"], cache_counts=True)
        cp3 = old_cp3.drop("preferred_season", "preferred_season_share").join(
            quarters, ["period", "split", "customer_id"], "left"
        ).persist(StorageLevel.DISK_ONLY)
        if cp3.where("preferred_quarter IS NULL OR preferred_quarter_share IS NULL OR preferred_quarter_share <= 0 OR preferred_quarter_share > 1").limit(1).count():
            raise ValueError("Incomplete quarter labels in period features")
        if cp3.count() != old_cp3.count():
            raise ValueError("Period feature row count changed")
        cp3.coalesce(24).write.mode("errorifexists").parquet(str(output / "features"))
        print("Quarter features written; recomputing all CP3 comparisons...", flush=True)
        result = evaluate(cp3)
        if result["attrition"] != old_report["attrition"]:
            raise ValueError("Unrelated attrition counts changed")
        for name, metrics in result["comparisons"].items():
            previous = old_report["comparisons"][name]
            for key in ("customers", "preferred_weekday_same", "preferred_weekday_baseline_same", "median_gap_days_paired", "median_gap_days_mae"):
                if not math.isclose(metrics[key], previous[key], rel_tol=1e-10, abs_tol=1e-9):
                    raise ValueError(f"Unrelated metric changed: {name}.{key}")
        result.update({"periods": PERIODS, "input": args.input, "cp2": "/output/profile_nbt_20200728",
                       "spark_version": spark.version, "calendar_basis": "calendar_quarter",
                       "unchanged_feature_checks_passed": True,
                       "distribution": distribution(spark.read.parquet(str(output / "cp2")))})
        with (output / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2, default=str)
        print("NBT_QUARTER_REBUILD_COMPLETED", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
