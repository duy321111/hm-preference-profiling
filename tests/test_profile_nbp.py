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

from kiem_tra_on_dinh import kiem_tra_on_dinh
from profile_nbp import build_preferences, build_profile, validate_profile

CUTOFF = date(2020, 7, 28)

COLUMNS = [
    ("customer_id", "string"),
    ("cutoff_date", "date"),
    ("is_cold_start", "boolean"),
    ("purchase_count", "bigint"),
    ("items_purchased", "bigint"),
    ("top3_garment_group", "array<string>"),
    ("top3_garment_group_share", "array<double>"),
    ("top3_colour", "array<string>"),
    ("top3_colour_share", "array<double>"),
]

ARTICLES = """
    ('01', 'Jersey Basic',   'Black'),
    ('02', 'Jersey Basic',   'White'),
    ('03', 'Dresses Ladies', 'Black'),
    ('04', 'Unknown',        'White'),
    ('05', 'Knitwear',       'Red'),
    ('06', 'Shoes',          'Blue')
"""
TRANSACTIONS = """
    ('mixed',   '01', DATE '2020-07-01'),
    ('mixed',   '02', DATE '2020-07-28'),
    ('repeat',  '01', DATE '2020-07-01'),
    ('repeat',  '01', DATE '2020-07-01'),
    ('repeat',  '01', DATE '2020-07-02'),
    ('repeat',  '03', DATE '2020-07-02'),
    ('repeat',  '04', DATE '2020-07-02'),
    ('unknown', '04', DATE '2020-07-03'),
    ('many',    '01', DATE '2020-07-04'),
    ('many',    '03', DATE '2020-07-04'),
    ('many',    '05', DATE '2020-07-04'),
    ('many',    '06', DATE '2020-07-04')
"""
# Sau ngày chốt: nếu lọt vào thì White thành màu bán chạy hơn Black
FUTURE = ", ".join(["('future', '02', DATE '2020-07-29')"] * 9 + [
    f"('future', '02', DATE '2020-08-{day:02d}')" for day in range(1, 10)
])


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

        cls.customers = cls.table(
            "('mixed'), ('repeat'), ('unknown'), ('many'), ('cold'), ('future')", "customer_id"
        )
        cls.articles = cls.table(ARTICLES, "article_id, garment_group_name, colour_group_name")
        columns = "customer_id, article_id, t_dat"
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
                profile, self.customers, self.articles,
                self.transactions if transactions is None else transactions, CUTOFF,
            )

    def test_columns(self):
        self.assertEqual(self.profile.dtypes, COLUMNS)

    def test_counts_items_and_purchases(self):
        row = self.rows["repeat"]
        # Hai chiếc cùng mã trong một ngày là hai món nhưng một lượt
        self.assertEqual((row.items_purchased, row.purchase_count), (5, 4))

    def test_top3_order_and_unknown_share(self):
        row = self.rows["repeat"]
        # Lượt Unknown không được xếp hạng nhưng vẫn nằm trong mẫu số
        self.assertEqual(row.top3_garment_group, ["Jersey Basic", "Dresses Ladies"])
        self.assertEqual(row.top3_garment_group_share, [0.5, 0.25])
        self.assertEqual(row.top3_colour, ["Black", "White"])
        self.assertEqual(row.top3_colour_share, [0.75, 0.25])

    def test_ties(self):
        # Black bán 6 lượt, White bán 3 lượt trên toàn bộ khách
        self.assertEqual(self.rows["mixed"].top3_colour, ["Black", "White"])
        self.assertEqual(self.rows["mixed"].top3_colour_share, [0.5, 0.5])

    def test_keeps_only_three_labels(self):
        row = self.rows["many"]
        # Bốn nhóm cùng 1 lượt: Jersey Basic và Dresses Ladies bán chạy hơn, Knitwear đứng trước Shoes theo chữ cái
        self.assertEqual(row.top3_garment_group, ["Jersey Basic", "Dresses Ladies", "Knitwear"])
        self.assertEqual(row.top3_garment_group_share, [0.25, 0.25, 0.25])
        self.assertEqual(row.top3_colour, ["Black", "Blue", "Red"])
        self.assertEqual(row.top3_colour_share, [0.5, 0.25, 0.25])

    def test_unknown_only_customer(self):
        row = self.rows["unknown"]
        self.assertFalse(row.is_cold_start)
        self.assertEqual(row.purchase_count, 1)
        self.assertIsNone(row.top3_garment_group)
        self.assertIsNone(row.top3_garment_group_share)
        self.assertEqual(row.top3_colour, ["White"])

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
        self.assertEqual((observed["row_count"], observed["cold_customers"]), (6, 2))

    def test_validation_rejects_bad_profiles(self):
        nothing = F.lit(None)
        broken = {
            "row_count=7": self.profile.unionByName(self.profile.where("customer_id = 'cold'")),
            "unique_customers=5": self.profile.where("customer_id <> 'cold'"),
            "cold_with_values=2": self.profile.withColumn("top3_colour", F.array(F.lit("Black"))),
            # Khách có mua mà mất cả hai danh sách: từng dòng vẫn hợp lệ, chỉ số khách có nhãn lộ ra
            "customers_with_colour=0": self.profile.withColumn("top3_colour", nothing.cast("array<string>"))
                                                   .withColumn("top3_colour_share", nothing.cast("array<double>")),
        }
        for issue, profile in broken.items():
            with self.subTest(issue), self.assertRaises(ValueError) as result:
                self.validate(profile)
            self.assertIn(issue, str(result.exception))

    def test_validation_rejects_bad_lists(self):
        # Mỗi trường hợp thay hai danh sách màu của khách 'many', các khách khác giữ nguyên
        broken = {
            "thiếu tỷ trọng": ("array('Black', 'Blue')", "NULL"),
            "thiếu nhãn": ("NULL", "array(0.5D, 0.25D)"),
            "danh sách rỗng": ("array()", "array()"),
            "bốn nhãn": ("array('Black', 'Blue', 'Red', 'White')", "array(0.25D, 0.25D, 0.25D, 0.25D)"),
            "lệch độ dài": ("array('Black', 'Blue')", "array(0.5D)"),
            "trùng nhãn": ("array('Black', 'Black')", "array(0.5D, 0.25D)"),
            "có Unknown": ("array('Black', 'Unknown')", "array(0.5D, 0.25D)"),
            "nhãn trống": ("array('Black', NULL)", "array(0.5D, 0.25D)"),
            "tỷ trọng trống": ("array('Black', 'Blue')", "array(0.5D, NULL)"),
            "tỷ trọng bằng 0": ("array('Black', 'Blue')", "array(0.5D, 0D)"),
            "tỷ trọng quá 1": ("array('Black')", "array(1.5D)"),
            "tỷ trọng tăng dần": ("array('Black', 'Blue')", "array(0.25D, 0.5D)"),
            "tổng quá 1": ("array('Black', 'Blue')", "array(0.75D, 0.5D)"),
        }
        for case, (labels, shares) in broken.items():
            profile = (
                self.profile
                .withColumn("top3_colour", F.expr(
                    f"IF(customer_id = 'many', CAST({labels} AS array<string>), top3_colour)"))
                .withColumn("top3_colour_share", F.expr(
                    f"IF(customer_id = 'many', CAST({shares} AS array<double>), top3_colour_share)"))
            )
            with self.subTest(case), self.assertRaises(ValueError) as result:
                self.validate(profile)
            self.assertIn("invalid_colour=1 (cần 0)", str(result.exception))

    def test_validation_rejects_lost_transactions(self):
        # Món không có trong articles bị rơi khi join, tổng số món phải lộ ra
        lost = self.transactions.unionByName(
            self.table("('mixed', '99', DATE '2020-07-05')", "customer_id, article_id, t_dat")
        )
        with self.assertRaises(ValueError) as result:
            self.validate(build_profile(self.customers, self.articles, lost, CUTOFF), lost)
        self.assertIn("items_purchased=12 (cần 13)", str(result.exception))

    def test_works_with_stability_check(self):
        # Phép 4 dùng chung của nhóm gọi thẳng build_preferences và cần cột danh sách kiểu array<string>
        rows = [
            f"('{customer}', '{article}', DATE '{year}-{month:02d}-15')"
            for customer, articles in (("a", ("01", "05")), ("b", ("01", "06")))
            for year, article in zip((2019, 2020), articles)
            for month in range(1, 6)
        ]
        transactions = self.table(", ".join(rows), "customer_id, article_id, t_dat")
        result = kiem_tra_on_dinh(
            transactions, lambda period: build_preferences(period, self.articles),
            cot_danh_sach=["top3_garment_group", "top3_colour"], dem_theo="luot",
        )
        # Kỳ đầu cả hai khách mua món 01, kỳ sau đổi hẳn sang món khác nên không trùng nhãn nào
        self.assertEqual(
            [(row.cot, row.so_khach, row.giua_hai_ky) for row in result.collect()],
            [("top3_garment_group", 2, 0.0), ("top3_colour", 2, 0.0)],
        )


if __name__ == "__main__":
    unittest.main()
