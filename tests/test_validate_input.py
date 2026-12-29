"""Kiểm tra bước validate với ba bảng Parquet tạm trong Spark local."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

from pyspark.sql import SparkSession

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from validate_input import validate


class TestValidateInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = (
            SparkSession.builder.master("local[2]")
            .appName("hm-test-validate-input")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .getOrCreate()
        )
        cls.addClassCleanup(cls.spark.stop)
        cls.spark.sparkContext.setLogLevel("ERROR")

    def write_tables(self, articles, customers, transactions):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tables = [
            ("articles", "article_id STRING", articles),
            ("customers", "customer_id STRING, age STRING", customers),
            (
                "transactions",
                "t_dat DATE, customer_id STRING, article_id STRING, price DOUBLE, sales_channel_id INT",
                transactions,
            ),
        ]
        for name, schema, rows in tables:
            frame = self.spark.createDataFrame(rows, schema)
            frame.coalesce(1).write.parquet(f"{temp.name}/{name}")
        return temp.name

    def test_missing_age_only_warns(self):
        base = self.write_tables(
            [("001",)],
            [("c1", None), ("c2", "25.0")],
            [(date(2020, 1, 1), "c1", "001", 0.1, 1)],
        )
        with redirect_stdout(io.StringIO()) as report:
            validate(self.spark, base)
        self.assertIn("WARNING customers.missing_age=1", report.getvalue())
        self.assertIn("VALIDATION_COMPLETED", report.getvalue())

    def test_invalid_rows_fail(self):
        day = date(2020, 1, 1)
        base = self.write_tables(
            [("001",), ("001",)],
            [("c1", "18.5"), ("c2", "NaN")],
            [
                (day, "c1", "001", 0.0, 3),
                (None, " ", "001", float("inf"), None),
                (day, "c2", None, float("nan"), 2),
                (day, "c2", "001", None, 1),
            ],
        )
        with self.assertRaises(ValueError) as result:
            validate(self.spark, base)
        for issue in (
            "articles.duplicate_ids=1",
            "customers.noninteger_age=1",
            "customers.invalid_age_format=1",
            "transactions.missing_date=1",
            "transactions.missing_customer_id=1",
            "transactions.missing_article_id=1",
            "transactions.nonpositive_price=1",
            "transactions.infinite_price=1",
            "transactions.nan_price=1",
            "transactions.missing_price=1",
            "transactions.invalid_channel=2",
        ):
            self.assertIn(issue, str(result.exception))

    def test_empty_tables_fail(self):
        base = self.write_tables([], [], [])
        with self.assertRaises(ValueError) as result:
            validate(self.spark, base)
        for table in ("customers", "articles", "transactions"):
            self.assertIn(f"{table}.total_rows=0", str(result.exception))


if __name__ == "__main__":
    unittest.main()
