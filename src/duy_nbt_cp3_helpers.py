"""CP3: rebuild approved CP2 snapshots, test future isolation, measure drift.

All customers are retained; only aggregate metrics leave spark_output.
Existing successful snapshots can be reused to resume a run.
The optional main retains the calendar v1 run; exact 30/90-day v2 uses
scripts/duy_nbt_calculate_cp3_sql.py. Shared comparison helpers support both runs.
"""
import argparse
import json
from datetime import date
from pathlib import Path

from pyspark import StorageLevel
from pyspark.sql import functions as F

from duy_nbt_profile import build_profile, validate_profile
from duy_nbt_details import CALENDARS, PROFILE_COLUMNS
from spark_session import create_spark


def compare_values(left, right):
    """Null-safe equality; CV also has an explicit floating-point tolerance."""
    joined = left.alias("a").join(right.alias("b"), "customer_id", "full")
    exprs = []
    for name in PROFILE_COLUMNS:
        if name == "customer_id":
            continue
        a, b = F.col("a."+name), F.col("b."+name)
        equal = a.eqNullSafe(b)
        if name == "gap_cv":
            equal = equal | (a.isNotNull() & b.isNotNull() &
                             (F.abs(a-b) <= 1e-10 * F.greatest(F.lit(1.0), F.abs(a), F.abs(b))))
        exprs.append(F.sum(F.when(~equal, 1).otherwise(0)).alias(name))
    result = joined.agg(*exprs).first().asDict()
    result["missing_customer_rows"] = joined.where(
        F.col("a.customer_id").isNull() | F.col("b.customer_id").isNull()).count()
    return result


def coverage(profile):
    exprs = [F.count("*").alias("customers")]
    for name in PROFILE_COLUMNS:
        exprs.append(F.count(name).alias(name+"_non_null"))
    for condition, label in [("purchase_days_all=0", "cold"),
                             ("purchase_days_all between 1 and 2", "history_1_2"),
                             ("purchase_days_all between 3 and 5", "history_3_5"),
                             ("purchase_days_all between 6 and 10", "history_6_10"),
                             ("purchase_days_all>10", "history_11_plus"),
                             ("purchase_days_365d=0", "zero_recent")]:
        exprs.append(F.sum(F.when(F.expr(condition), 1).otherwise(0)).alias(label))
    return profile.agg(*exprs).first().asDict()


def drift(a, b, start, end):
    joined = a.alias("a").join(b.alias("b"), "customer_id")
    x, y = F.col("a.purchase_days_all"), F.col("b.purchase_days_all")
    frame = joined.select(
        F.when(x == 0, "0").when(x <= 2, "1-2").when(x <= 5, "3-5")
        .when(x <= 10, "6-10").otherwise("11+").alias("history_group"),
        F.when(y > x, "new_purchase").otherwise("no_new_purchase").alias("activity"),
        *[F.abs(F.col("b."+n)-F.col("a."+n)).alias(n+"_abs_change")
          for n in ["purchase_days_30d", "purchase_days_90d", "purchase_days_365d",
                    "purchase_days_all", "median_gap_days", "gap_cv", "last_gap_days"]],
        *[F.when((F.col("a.purchase_days_365d") > 0) & (F.col("b.purchase_days_365d") > 0),
                 sum(F.abs(F.col(f"a.purchase_days_{label}_{v:02d}_365d") / F.col("a.purchase_days_365d") -
                           F.col(f"b.purchase_days_{label}_{v:02d}_365d") / F.col("b.purchase_days_365d"))
                     for v in range(1, size+1)) / 2).alias(label+"_tv")
          for label, size in CALENDARS],
        # Expected structural behavior, independent of a stable/unstable label.
        F.when((y < x) |
               ((x > 0) & ~F.col("a.first_purchase_date").eqNullSafe(F.col("b.first_purchase_date"))) |
               ((y == x) & (~F.col("a.last_purchase_date").eqNullSafe(F.col("b.last_purchase_date")) |
                             ~F.col("a.last_gap_days").eqNullSafe(F.col("b.last_gap_days")))), 1)
        .otherwise(0).alias("structural_violation"))
    metrics = [n for n in frame.columns if n.endswith(("_abs_change", "_tv"))]

    def summarize(groups):
        exprs = [F.count("*").alias("customers"),
                 F.sum("structural_violation").alias("structural_violations")]
        for n in metrics:
            exprs += [F.count(n).alias(n+"_eligible"),
                      F.expr(f"percentile_approx({n}, array(0.5,0.9),10000)").alias(n+"_p50_p90"),
                      F.sum(F.when(F.col(n) == 0, 1).otherwise(0)).alias(n+"_zero")]
        return [r.asDict() for r in frame.groupBy(*groups).agg(*exprs).collect()]

    frame = frame.persist(StorageLevel.DISK_ONLY)
    result = {"start": start, "end": end,
              "elapsed_days": (date.fromisoformat(end)-date.fromisoformat(start)).days,
              "overall": summarize([])[0], "by_history_activity": summarize(["history_group", "activity"])}
    frame.unpersist()
    return result
