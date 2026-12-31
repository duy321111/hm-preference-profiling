"""Evaluate NBT stability on matched calendar periods using calendar-quarter labels and alternating days."""

import argparse
import json
import math
from pathlib import Path

from pyspark import StorageLevel
from pyspark.sql import Window, functions as F

from data_paths import SILVER
from spark_session import create_spark


PERIODS = {"p1": ("2018-09-20", "2019-07-28"), "p2": ("2019-09-20", "2020-07-28")}
LABELS = ("preferred_weekday", "preferred_quarter")
NUMERIC = ("median_gap_days", "preferred_weekday_share", "preferred_quarter_share")


def period_days(transactions):
    """Unique purchase dates; gap between periods and dates after cutoff excluded."""
    days = transactions.select("customer_id", F.to_date("t_dat").alias("t_dat")).dropDuplicates()
    period = F.when(F.col("t_dat").between(*PERIODS["p1"]), "p1").when(
        F.col("t_dat").between(*PERIODS["p2"]), "p2"
    )
    days = days.withColumn("period", period).where("period IS NOT NULL")
    order = Window.partitionBy("period", "customer_id").orderBy("t_dat")
    return days.withColumn("day_number", F.row_number().over(order))


def make_features(days, cache_counts=False):
    """Each customer/period gets full, odd-date, and even-date profiles.

    Modes use purchase-day counts. Ties use population purchase-day counts
    within that same period/split, then the smallest numeric label.
    """
    selected = days.select("period", "customer_id", "t_dat", "day_number")
    full = selected.withColumn("split", F.lit("all"))
    halves = selected.withColumn("split", F.when(F.col("day_number") % 2 == 1, "odd").otherwise("even"))
    variants = full.unionByName(halves)
    order = Window.partitionBy("period", "split", "customer_id").orderBy("t_dat")
    variants = variants.withColumn("gap", F.datediff("t_dat", F.lag("t_dat").over(order)))
    weekday = (F.pmod(F.dayofweek("t_dat") + 5, F.lit(7)) + 1).cast("int")
    quarter = F.quarter("t_dat")
    buckets = {"weekday": (weekday, range(1, 8)), "quarter": (quarter, range(1, 5))}
    aggs = [F.count("*").alias("purchase_days"), F.expr("percentile(gap, 0.5)").alias("median_gap_days")]
    names = []
    for label, (value, codes) in buckets.items():
        for code in codes:
            name = f"_{label}_{code}"
            names.append(name)
            aggs.append(F.sum(F.when(value == code, 1).otherwise(0)).alias(name))
    counts = variants.groupBy("period", "split", "customer_id").agg(*aggs)
    if cache_counts:
        counts = counts.persist(StorageLevel.DISK_ONLY)
    totals = counts.groupBy("period", "split").agg(*(F.sum(n).alias(f"global{n}") for n in names))
    features = counts.join(F.broadcast(totals), ["period", "split"])
    for label, (_, codes) in buckets.items():
        best = F.array_max(F.array(*[
            F.struct(F.col(f"_{label}_{code}").alias("n"),
                     F.col(f"global_{label}_{code}").alias("population_n"),
                     F.lit(-code).alias("reverse_code"), F.lit(code).alias("code"))
            for code in codes
        ]))
        features = features.withColumn("best", best).withColumn(f"preferred_{label}", F.col("best.code")).withColumn(
            f"preferred_{label}_share", F.col("best.n") / F.col("purchase_days")
        )
    return features.drop("best", *names, *(f"global{n}" for n in names)).withColumn(
        "median_gap_days", F.when(F.col("purchase_days") >= 3, F.col("median_gap_days"))
    )


def select_features(features, period, split="all", minimum=3):
    return features.where((F.col("period") == period) & (F.col("split") == split) &
                          (F.col("purchase_days") >= minimum)).drop("period", "split")


def compare_profiles(source, target, cohort=None):
    """Paired comparisons and source-only population baselines on identical rows."""
    baseline = {}
    for label in LABELS:
        winner = source.groupBy(label).count().orderBy(F.desc("count"), F.asc(label)).first()
        baseline[label] = winner[label] if winner else None
    numeric_baseline = source.agg(F.expr("percentile(median_gap_days, 0.5)").alias("median")).first()["median"]
    if cohort is not None:
        source = source.join(cohort.select("customer_id"), "customer_id", "left_semi")
        target = target.join(cohort.select("customer_id"), "customer_id", "left_semi")
    a, b = source.alias("a"), target.alias("b")
    pairs = a.join(b, "customer_id", "inner")
    metrics = [F.count("*").alias("customers")]
    for label in LABELS:
        personal = F.col(f"a.{label}") == F.col(f"b.{label}")
        constant = F.col(f"b.{label}") == F.lit(baseline[label])
        metrics.extend([
            F.sum(F.when(personal, 1).otherwise(0)).alias(f"{label}_same"),
            F.sum(F.when(constant, 1).otherwise(0)).alias(f"{label}_baseline_same"),
            F.sum(F.when(personal & ~constant, 1).otherwise(0)).alias(f"{label}_personal_only"),
            F.sum(F.when(~personal & constant, 1).otherwise(0)).alias(f"{label}_baseline_only"),
        ])
    for col in NUMERIC:
        delta = F.abs(F.col(f"a.{col}") - F.col(f"b.{col}"))
        metrics.extend([F.count(delta).alias(f"{col}_paired"), F.avg(delta).alias(f"{col}_mae")])
    metrics.append(F.avg(F.abs(F.col("b.median_gap_days") - F.lit(numeric_baseline))).alias("median_gap_days_baseline_mae"))
    metrics.append(F.avg(2 * F.abs(F.col("a.median_gap_days") - F.col("b.median_gap_days")) /
                         (F.col("a.median_gap_days") + F.col("b.median_gap_days"))).alias("median_gap_days_symmetric_relative_difference"))
    result = pairs.agg(*metrics).first().asDict()
    result["baseline_labels"] = baseline
    result["baseline_median_gap_days"] = numeric_baseline
    n = result["customers"]
    for label in LABELS:
        if not n:
            continue
        personal = result[f"{label}_same"] / n
        constant = result[f"{label}_baseline_same"] / n
        delta = personal - constant
        discordant = (result[f"{label}_personal_only"] + result[f"{label}_baseline_only"]) / n
        se = math.sqrt(max(0, discordant - delta * delta) / (n - 1)) if n > 1 else None
        result[f"{label}_agreement"] = personal
        result[f"{label}_baseline_agreement"] = constant
        result[f"{label}_lift_pp"] = 100 * delta
        result[f"{label}_lift_95ci_pp"] = [100 * (delta - 1.96 * se), 100 * (delta + 1.96 * se)] if se is not None else None
    return result


def attrition(features):
    full = features.where("split = 'all'")
    a = full.where("period = 'p1'").select("customer_id", F.col("purchase_days").alias("p1_days"))
    b = full.where("period = 'p2'").select("customer_id", F.col("purchase_days").alias("p2_days"))
    joined = a.join(b, "customer_id", "left")
    rows = joined.agg(F.count("*").alias("period1_buyers"),
                      F.sum(F.when(F.col("p2_days").isNull(), 1).otherwise(0)).alias("no_purchase_period2"),
                      F.sum(F.when((F.col("p1_days") >= 3) & (F.col("p2_days") >= 3), 1).otherwise(0)).alias("eligible_both_3days"),
                      F.sum(F.when((F.col("p1_days") >= 6) & (F.col("p2_days") >= 6), 1).otherwise(0)).alias("eligible_both_6days")).first().asDict()
    rows["no_purchase_period2_share"] = rows["no_purchase_period2"] / rows["period1_buyers"] if rows["period1_buyers"] else None
    return rows


def distribution(profile):
    """CP3 test 5: coverage, quantiles, modal labels, ratio endpoints."""
    numeric = ("purchase_days_all", "purchase_days_365d", "purchase_days_180d", "days_since_last", *NUMERIC)
    aggs = [F.count("*").alias("customers"), F.count("last_purchase_date").alias("last_purchase_date_non_null"),
            F.min("last_purchase_date").alias("first_last_purchase_date"), F.max("last_purchase_date").alias("latest_last_purchase_date")]
    for col in numeric:
        aggs.extend([F.count(col).alias(f"{col}_non_null"),
                     F.expr(f"percentile_approx({col}, array(0.1, 0.5, 0.9), 10000)").alias(f"{col}_p10_p50_p90")])
        if col.endswith("_share"):
            for end in (0, 1):
                aggs.append(F.sum(F.when(F.col(col) == end, 1).otherwise(0)).alias(f"{col}_equal_{end}"))
    result = profile.agg(*aggs).first().asDict()
    result["labels"] = {label: [r.asDict() for r in profile.groupBy(label).count().orderBy(F.col(label).asc_nulls_first()).collect()] for label in LABELS}
    return result


def evaluate(features):
    result = {"attrition": attrition(features), "comparisons": {}}
    first = select_features(features, "p1")
    second = select_features(features, "p2")
    matched = select_features(features, "p1", minimum=6).select("customer_id").join(
        select_features(features, "p2", minimum=6).select("customer_id"), "customer_id"
    ).persist(StorageLevel.DISK_ONLY)
    result["comparisons"]["cross_period_3days"] = compare_profiles(first, second)
    result["comparisons"]["cross_period_matched_6days"] = compare_profiles(first, second, matched)
    for period in PERIODS:
        odd = select_features(features, period, "odd")
        even = select_features(features, period, "even")
        result["comparisons"][f"alternating_{period}"] = compare_profiles(odd, even)
        result["comparisons"][f"alternating_{period}_matched_6days"] = compare_profiles(odd, even, matched)
    matched.unpersist()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=SILVER)
    parser.add_argument("--cp2", default="/output/profile_nbt_20200728")
    parser.add_argument("--output", required=True, help="New directory for private features and aggregate report")
    parser.add_argument("--resume-features", action="store_true", help="Reuse a completed features directory in output")
    args = parser.parse_args()
    output = Path(args.output)
    if (output / "report.json").exists():
        parser.error("Report already exists; choose a new output directory")
    spark = create_spark("hm-evaluate-nbt-cp3")
    try:
        if not args.resume_features:
            print("Building full/odd/even timing features for both periods...", flush=True)
            tx = spark.read.parquet(f"{args.input}/transactions")
            features = make_features(period_days(tx), cache_counts=True)
            features.coalesce(24).write.mode("errorifexists").parquet(str(output / "features"))
        features = spark.read.parquet(str(output / "features")).persist(StorageLevel.DISK_ONLY)
        if "preferred_quarter" not in features.columns:
            raise ValueError("Features use the old season schema; rebuild with calendar quarters")
        print("Period features ready; computing attrition and paired comparisons...", flush=True)
        result = evaluate(features)
        print("Comparisons complete; describing restored CP2 profiles...", flush=True)
        result.update({"periods": PERIODS, "input": args.input, "cp2": args.cp2,
                       "spark_version": spark.version, "calendar_basis": "calendar_quarter",
                       "distribution": distribution(spark.read.parquet(args.cp2))})
        with (output / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2, default=str)
        print(json.dumps(result["attrition"], ensure_ascii=False), flush=True)
        print(f"NBT_CP3_COMPLETED: {output / 'report.json'}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
