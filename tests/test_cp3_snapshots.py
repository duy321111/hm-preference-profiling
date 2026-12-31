"""Hand-calculated drift, coverage, and adversarial future isolation."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from pyspark.sql import SparkSession, functions as F
from duy_nbt_profile import build_profile
from duy_nbt_cp3_helpers import compare_values, coverage, drift


class TestCP3Snapshots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = (SparkSession.builder.master("local[1]").appName("test-cp3-snapshots")
                     .config("spark.ui.enabled", "false")
                     .config("spark.sql.shuffle.partitions", "2").getOrCreate())
        cls.spark.sparkContext.setLogLevel("ERROR")
        cls.addClassCleanup(cls.spark.stop)

    def test_hand_calculated_drift_and_future_isolation(self):
        customers = self.spark.createDataFrame([("a",),("cold",)], "customer_id string")
        tx = self.spark.createDataFrame([
            ("a",date(2020,1,1)),("a",date(2020,1,11)),("a",date(2020,1,21)),
            ("a",date(2020,2,10)),("cold",date(2020,4,1))], "customer_id string,t_dat date")
        a = build_profile(customers,tx,"2020-01-31").cache()
        b = build_profile(customers,tx,"2020-02-29").cache()
        self.addCleanup(a.unpersist)
        self.addCleanup(b.unpersist)
        c = coverage(a)
        self.assertEqual(c["customers"],2)
        self.assertEqual(c["cold"],1)
        self.assertEqual(c["median_gap_days_non_null"],1)
        result = drift(a,b,"2020-01-31","2020-02-29")
        active = next(r for r in result["by_history_activity"] if r['activity']=='new_purchase')
        self.assertEqual(active['customers'],1)
        self.assertEqual(active['median_gap_days_abs_change_p50_p90'],[0.0,0.0])
        self.assertEqual(active['last_gap_days_abs_change_p50_p90'],[10,10])
        self.assertEqual(active['month_tv_p50_p90'],[0.25,0.25])
        self.assertEqual(active['quarter_tv_p50_p90'],[0.0,0.0])
        self.assertEqual(result['overall']['structural_violations'],0)
        self.assertEqual(result['overall']['weekday_tv_eligible'],1)
        truncated = build_profile(customers,tx.where("t_dat<='2020-01-31'"),"2020-01-31")
        self.assertTrue(all(v==0 for v in compare_values(a,truncated).values()))
        # A future purchase cannot activate a previously cold customer.
        injected_tx = tx.unionByName(customers.select("customer_id",F.lit(date(2020,2,1)).alias("t_dat")))
        injected = build_profile(customers,injected_tx,"2020-01-31")
        self.assertTrue(all(v==0 for v in compare_values(a,injected).values()))
        changed = a.withColumn("purchase_days_30d",F.col("purchase_days_30d")+1)
        self.assertEqual(compare_values(a,changed)["purchase_days_30d"],2)


if __name__ == "__main__":
    unittest.main()
