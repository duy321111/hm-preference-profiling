"""Synthetic boundary, cold-start, gap and future-leakage checks."""

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pyspark.sql import SparkSession
from profile_nbt import build_profile, describe_profile, validate_profile


class TestTimingProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = (SparkSession.builder.master("local[2]").appName("test-nbt")
                     .config("spark.ui.enabled", "false")
                     .config("spark.sql.shuffle.partitions", "2").getOrCreate())
        cls.spark.sparkContext.setLogLevel("ERROR")
        cls.addClassCleanup(cls.spark.stop)

    def test_counts_gaps_boundaries_and_no_future(self):
        cutoff = date(2020, 7, 28)
        customers = self.spark.createDataFrame([(x,) for x in ["active", "two", "old", "cold", "future"]], "customer_id string")
        active = [("active", cutoff - timedelta(days=n)) for n in [0, 0, 2, 10, 179, 180, 364, 365]]
        rows = active + [("two", cutoff), ("two", cutoff - timedelta(days=4)),
                         ("old", cutoff - timedelta(days=400)), ("future", cutoff + timedelta(days=1))]
        tx = self.spark.createDataFrame(rows, "customer_id string, t_dat date")
        profile = build_profile(customers, tx).cache()
        self.addCleanup(profile.unpersist)
        self.assertEqual(validate_profile(profile, customers, 5, 2)["cold_customers"], 2)
        actual = {r.customer_id: r.asDict() for r in profile.collect()}
        self.assertEqual([actual["active"][k] for k in ["purchase_days_all", "purchase_days_365d", "purchase_days_180d"]], [7, 6, 4])
        self.assertEqual(actual["active"]["median_gap_days"], 5.0)
        self.assertEqual(actual["active"]["days_since_last"], 0)
        self.assertIsNone(actual["two"]["median_gap_days"])
        self.assertIsNone(actual["old"]["preferred_quarter"])
        self.assertEqual(actual["cold"]["purchase_days_all"], 0)
        self.assertIsNone(actual["future"]["last_purchase_date"])
        report = describe_profile(profile)
        self.assertEqual(report["customers"], 5)
        self.assertEqual(report["inactive_365d"], 1)
        self.assertEqual(report["median_gap_days_non_null"], 1)
        self.assertEqual(report["median_gap_days_p10_p50_p90"], [5.0, 5.0, 5.0])
        without_future = build_profile(customers, tx.where("customer_id != 'future'"))
        self.assertEqual(profile.exceptAll(without_future).count(), 0)
        self.assertEqual(without_future.exceptAll(profile).count(), 0)

    def test_modes_tie_break_and_duplicate_items(self):
        customers = self.spark.createDataFrame([("a",), ("b",)], "customer_id string")
        tx = self.spark.createDataFrame([
            ("a", date(2020, 7, 27)), ("a", date(2020, 7, 28)),
            ("b", date(2020, 7, 28)), ("b", date(2020, 7, 28)),
        ], "customer_id string, t_dat date")
        actual = {r.customer_id: r for r in build_profile(customers, tx).collect()}
        self.assertEqual(actual["a"].preferred_weekday, 2)
        self.assertEqual(actual["a"].preferred_weekday_share, 0.5)
        self.assertEqual(actual["a"].preferred_quarter, 3)
        self.assertEqual(actual["a"].preferred_quarter_share, 1.0)
        self.assertEqual(actual["b"].purchase_days_all, 1)

    def test_calendar_quarters_all_months_and_population_tie_break(self):
        from rebuild_nbt_quarters import quarter_preferences
        rows = [(f"m{m:02d}", date(2020, m, 15)) for m in range(1, 13)]
        rows += [("tie", date(2020, 3, 31)), ("tie", date(2020, 4, 1)),
                 ("extra", date(2020, 4, 2))]
        customers = self.spark.createDataFrame([(key,) for key in sorted({key for key, _ in rows})], "customer_id string")
        tx = self.spark.createDataFrame(rows, "customer_id string, t_dat date")
        result = {r.customer_id: r for r in build_profile(customers, tx, "2020-12-31").collect()}
        for month in range(1, 13):
            self.assertEqual(result[f"m{month:02d}"].preferred_quarter, (month - 1) // 3 + 1)
        self.assertEqual(result["tie"].preferred_quarter, 2)
        self.assertEqual(result["tie"].preferred_quarter_share, 0.5)
        migrated = {r.customer_id: r for r in quarter_preferences(tx).collect()}
        for key, row in result.items():
            self.assertEqual(migrated[key].preferred_quarter, row.preferred_quarter)
            self.assertEqual(migrated[key].preferred_quarter_share, row.preferred_quarter_share)


if __name__ == "__main__":
    unittest.main()
