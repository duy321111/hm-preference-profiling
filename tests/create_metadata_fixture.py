import sys
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("metadata-integration-test") \
    .getOrCreate()

BASE = "/output/hm_v1"
OUTPUT = sys.argv[1]

try:
    transactions = spark.read.parquet(
        f"{BASE}/transactions"
    ).limit(100)

    transactions.write.parquet(
        f"{OUTPUT}/transactions"
    )

    transactions = spark.read.parquet(
        f"{OUTPUT}/transactions"
    )

    for table, key in [
        ("customers", "customer_id"),
        ("articles", "article_id")
    ]:
        df = spark.read.parquet(f"{BASE}/{table}")

        sample = df.join(
            transactions.select(key).distinct(),
            on=key,
            how="inner"
        )

        sample.write.parquet(f"{OUTPUT}/{table}")

    print("TEST_FIXTURE_CREATED")

finally:
    spark.stop()