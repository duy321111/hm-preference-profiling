"""Kiểm tra cách dựng hồ sơ NBP bằng khách và món tự đặt ra, không cần dữ liệu H&M."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from profile_nbp import build_profile, validate_profile

CUTOFF = date(2020, 7, 28)

# Năm dòng T-shirt có giá 1, 2, 3, 3, 4 nên mốc là: low đến 2, mid đến 3, còn lại high
ARTICLES = """
    ('01', 'Jersey Basic',   'Ladieswear', 'Black', 'T-shirt'),
    ('02', 'Jersey Basic',   'Ladieswear', 'White', 'T-shirt'),
    ('03', 'Dresses Ladies', 'Divided',    'Black', 'Dress'),
    ('04', 'Unknown',        'Divided',    'White', 'Dress')
"""
TRANSACTIONS = """
    ('mixed',   '01', DATE '2020-07-01', 1.0D),
    ('mixed',   '02', DATE '2020-07-28', 3.0D),
    ('repeat',  '01', DATE '2020-07-01', 3.0D),
    ('repeat',  '01', DATE '2020-07-01', 2.0D),
    ('repeat',  '01', DATE '2020-07-02', 4.0D),
    ('repeat',  '03', DATE '2020-07-02', 5.0D),
    ('repeat',  '04', DATE '2020-07-02', 5.0D),
    ('unknown', '04', DATE '2020-07-03', 5.0D)
"""
# Sau ngày chốt: nếu lọt vào thì White thành màu bán chạy hơn và mốc giá T-shirt tăng vọt
FUTURE = ", ".join(["('future', '02', DATE '2020-07-29', 99.0D)"] * 9)


class TestProfileNbp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = (
            SparkSession.builder.master("local[2]")
            .appName("hm-test-profile-nbp")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .getOrCreate()
        )
        cls.addClassCleanup(cls.spark.stop)
        cls.spark.sparkContext.setLogLevel("ERROR")

        cls.customers = cls.table("('mixed'), ('repeat'), ('unknown'), ('cold'), ('future')", "customer_id")
        cls.articles = cls.table(
            ARTICLES,
            "article_id, garment_group_name, index_group_name, colour_group_name, product_type_name",
        )
        columns = "customer_id, article_id, t_dat, price"
        cls.past = cls.table(TRANSACTIONS, columns)
        cls.transactions = cls.table(f"{TRANSACTIONS}, {FUTURE}", columns)
        cls.profile = build_profile(cls.customers, cls.articles, cls.transactions, CUTOFF).cache()
        cls.rows = {row.customer_id: row for row in cls.profile.collect()}

    @classmethod
    def table(cls, values, columns):
        return cls.spark.sql(f"SELECT * FROM VALUES {values} AS t({columns})")

    def validate(self, profile, transactions=None):
        with redirect_stdout(io.StringIO()):
            return validate_profile(
                profile, self.customers, self.transactions if transactions is None else transactions, CUTOFF
            )

    def test_counts_items_and_purchases(self):
        row = self.rows["repeat"]
        # Hai chiếc cùng mã trong một ngày là hai món nhưng một lượt
        self.assertEqual((row.items_purchased, row.purchase_count), (5, 4))
        # Lượt có hai giá lấy giá thấp nhất: 2.0 là low. 4.0 là high, hai lượt Dress giá 5.0 là low
        self.assertEqual((row.price_band, row.price_band_share, row.price_level), ("low", 0.75, 1.5))

    def test_top3_order_and_unknown_share(self):
        row = self.rows["repeat"]
        # Lượt Unknown không được xếp hạng nhưng vẫn nằm trong mẫu số
        self.assertEqual(row.top3_garment_group, ["Jersey Basic", "Dresses Ladies"])
        self.assertEqual(row.top3_garment_group_share, [0.5, 0.25])
        self.assertEqual((row.preferred_colour, row.colour_share), ("Black", 0.75))
        # Hai nhánh cùng 2 lượt, cả hai cùng bán 4 và 3 lượt trên toàn bộ khách
        self.assertEqual((row.preferred_index_group, row.index_group_share), ("Ladieswear", 0.5))

    def test_ties(self):
        row = self.rows["mixed"]
        # Black bán 4 lượt, White bán 3 lượt trên toàn bộ khách
        self.assertEqual(row.top3_colour, ["Black", "White"])
        self.assertEqual(row.top3_colour_share, [0.5, 0.5])
        self.assertEqual((row.price_band, row.price_band_share, row.price_level), ("mixed", 0.5, 1.5))

    def test_unknown_only_customer(self):
        row = self.rows["unknown"]
        self.assertFalse(row.is_cold_start)
        self.assertEqual(row.purchase_count, 1)
        self.assertIsNone(row.preferred_garment_group)
        self.assertIsNone(row.top3_garment_group)
        self.assertEqual(row.preferred_colour, "White")

    def test_cold_start_and_no_future(self):
        for name in ("cold", "future"):
            row = self.rows[name].asDict()
            self.assertTrue(row["is_cold_start"])
            self.assertEqual((row["purchase_count"], row["items_purchased"]), (0, 0))
            self.assertTrue(all(value is None for value in list(row.values())[5:]))
        without_future = build_profile(self.customers, self.articles, self.past, CUTOFF)
        self.assertEqual({row.customer_id: row for row in without_future.collect()}, self.rows)

    def test_validation_accepts_good_profile(self):
        observed = self.validate(self.profile)
        self.assertEqual((observed["row_count"], observed["cold_customers"]), (5, 2))

    def test_validation_rejects_bad_profiles(self):
        colour = F.col("preferred_colour")
        broken = {
            "row_count=6": self.profile.unionByName(self.profile.where("customer_id = 'cold'")),
            "unique_customers=4": self.profile.where("customer_id <> 'cold'"),
            "invalid_colour=": self.profile.withColumn("preferred_colour", F.when(colour.isNotNull(), "Red")),
            "invalid_price=": self.profile.withColumn("price_level", F.lit(None).cast("double")),
            "cold_with_values=2": self.profile.withColumn("price_level", F.lit(2.0)),
        }
        for issue, profile in broken.items():
            with self.subTest(issue), self.assertRaises(ValueError) as result:
                self.validate(profile)
            self.assertIn(issue, str(result.exception))

    def test_validation_rejects_lost_transactions(self):
        # Món không có trong articles bị rơi khi join, tổng số món phải lộ ra
        lost = self.transactions.unionByName(
            self.table("('mixed', '99', DATE '2020-07-05', 1.0D)", "customer_id, article_id, t_dat, price")
        )
        with self.assertRaises(ValueError) as result:
            self.validate(build_profile(self.customers, self.articles, lost, CUTOFF), lost)
        self.assertIn("items_purchased=8 (cần 9)", str(result.exception))


if __name__ == "__main__":
    unittest.main()
