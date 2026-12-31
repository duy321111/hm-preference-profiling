"""Checks period boundaries, alternating-day eligibility and paired baselines."""

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pyspark.sql import SparkSession
from evaluate_nbt import attrition, compare_profiles, make_features, period_days, select_features


class TestNbtEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = (SparkSession.builder.master("local[2]").appName("test-nbt-evaluation")
                     .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2").getOrCreate())
        cls.spark.sparkContext.setLogLevel("ERROR")
        cls.addClassCleanup(cls.spark.stop)

    def test_periods_dedup_and_alternating_gaps(self):
        rows = []
        for start in (date(2018, 10, 1), date(2019, 10, 7)):
            rows.extend(("a", start + timedelta(days=i)) for i in range(6))
        rows.extend([("a", date(2018, 10, 1)), ("drop", date(2019, 1, 1)),
                     ("gap", date(2019, 8, 1)), ("future", date(2020, 7, 29)),
                     ("before", date(2018, 9, 19)), ("boundary", date(2018, 9, 20)),
                     ("boundary", date(2019, 7, 28)), ("boundary", date(2019, 9, 20)),
                     ("boundary", date(2020, 7, 28))])
        tx = self.spark.createDataFrame(rows, "customer_id string, t_dat date")
        days = period_days(tx)
        self.assertEqual(days.where("customer_id IN ('gap', 'future', 'before')").count(), 0)
        self.assertEqual(days.where("customer_id = 'boundary'").count(), 4)
        features = make_features(days).cache()
        self.addCleanup(features.unpersist)
        actual = {(r.period, r.split): r for r in features.where("customer_id='a'").collect()}
        for period in ("p1", "p2"):
            self.assertEqual(actual[period, "all"].purchase_days, 6)
            self.assertEqual(actual[period, "all"].median_gap_days, 1)
            for split in ("odd", "even"):
                self.assertEqual(actual[period, split].purchase_days, 3)
                self.assertEqual(actual[period, split].median_gap_days, 2)
                self.assertEqual(actual[period, split].preferred_quarter, 4)
        self.assertEqual(select_features(features, "p1", "even").count(), 1)
        summary = attrition(features)
        self.assertEqual(summary["period1_buyers"], 3)
        self.assertEqual(summary["no_purchase_period2"], 1)
        self.assertEqual(summary["eligible_both_3days"], 1)
        self.assertEqual(summary["eligible_both_6days"], 1)

    def test_baselines_use_source_only_and_same_paired_rows(self):
        schema = ("customer_id string, preferred_weekday int, preferred_quarter int, "
                  "median_gap_days double, preferred_weekday_share double, preferred_quarter_share double")
        source = self.spark.createDataFrame([
            ("a", 1, 1, 2.0, 0.5, 1.0), ("b", 2, 2, 4.0, 1.0, 1.0),
            ("c", 2, 2, 6.0, 0.5, 0.5), ("source_only", 2, 2, 8.0, 1.0, 1.0),
        ], schema)
        target = self.spark.createDataFrame([
            ("a", 1, 1, 4.0, 0.5, 1.0), ("b", 1, 2, 4.0, 1.0, 1.0),
            ("c", 2, 1, 10.0, 0.5, 0.5), ("target_only", 1, 1, 2.0, 1.0, 1.0),
        ], schema)
        cohort = self.spark.createDataFrame([("a",), ("b",), ("c",)], "customer_id string")
        result = compare_profiles(source, target, cohort)
        self.assertEqual(result["customers"], 3)
        self.assertEqual(result["baseline_labels"]["preferred_weekday"], 2)
        self.assertEqual(result["baseline_median_gap_days"], 5.0)
        self.assertEqual(result["preferred_weekday_same"], 2)
        self.assertEqual(result["preferred_weekday_baseline_same"], 1)
        self.assertAlmostEqual(result["preferred_weekday_lift_pp"], 100 / 3)
        self.assertEqual(result["median_gap_days_mae"], 2.0)
        self.assertEqual(result["median_gap_days_paired"], 3)
        self.assertAlmostEqual(result["median_gap_days_baseline_mae"], 7 / 3)

    def test_calendar_quarter_boundaries_in_period_features(self):
        cases = [("mar", date(2020, 3, 31), 1), ("apr", date(2020, 4, 1), 2),
                 ("jun", date(2020, 6, 30), 2), ("jul", date(2020, 7, 1), 3),
                 ("sep", date(2019, 9, 30), 3), ("oct", date(2019, 10, 1), 4),
                 ("dec", date(2018, 12, 31), 4), ("jan", date(2019, 1, 1), 1)]
        tx = self.spark.createDataFrame([(key, day) for key, day, _ in cases], "customer_id string, t_dat date")
        actual = {r.customer_id: r for r in make_features(period_days(tx)).where("split='all'").collect()}
        for key, _, expected in cases:
            self.assertEqual(actual[key].preferred_quarter, expected)
            self.assertEqual(actual[key].preferred_quarter_share, 1.0)


if __name__ == "__main__":
    unittest.main()
