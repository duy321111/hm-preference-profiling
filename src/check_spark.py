"""Script kiểm tra nhanh PySpark hoạt động ổn định trên Windows (local mode)."""

import os
import sys

# Ép PySpark dùng đúng Python của môi trường hiện tại (tránh lỗi alias python3 trên Windows)
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:
    spark = (
        SparkSession.builder.master("local[*]")
        .appName("vsf-spark-check")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    # Tạo nhanh một DataFrame nhỏ mô phỏng giao dịch để test join/groupBy
    sample_tx = spark.createDataFrame(
        [
            ("c1", "a1", 0.05, 2),
            ("c1", "a2", 0.03, 1),
            ("c2", "a1", 0.05, 2),
        ],
        ["customer_id", "article_id", "price", "sales_channel_id"],
    )

    summary = sample_tx.groupBy("customer_id").agg(
        F.count("*").alias("tx_count"),
        F.round(F.avg("price"), 4).alias("avg_price"),
    )

    print(f"PySpark version: {spark.version}")
    summary.show()

    spark.stop()


if __name__ == "__main__":
    main()
