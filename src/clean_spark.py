import sys

from pyspark.sql import functions as F

from data_paths import BRONZE, SILVER
from spark_session import create_spark
from pipeline_metadata import PipelineMetadata

spark = create_spark("hm-clean-data")

BASE = sys.argv[1] if len(sys.argv) > 1 else BRONZE
OUTPUT = sys.argv[2] if len(sys.argv) > 2 else SILVER

METADATA_DIR = (
    sys.argv[3]
    if len(sys.argv) > 3
    else "/output/metadata"
)

metadata = PipelineMetadata(
    "clean_spark",
    metadata_dir=METADATA_DIR
)

try:
    customers = spark.read.parquet(f"{BASE}/customers")
    articles = spark.read.parquet(f"{BASE}/articles")
    transactions = spark.read.parquet(f"{BASE}/transactions")

    # 1. Clean Customers
    clean_customers = (
        customers
        .withColumn("age_raw", F.col("age"))
        .withColumn("age", F.expr(
            "TRY_CAST(age AS DOUBLE)"
        ).cast("int"))
        .withColumn("age_missing", F.col("age").isNull())
        .withColumn(
            "fashion_news_frequency",
            F.upper(F.trim("fashion_news_frequency"))
        )
        .withColumn(
            "club_member_status",
            F.upper(F.trim("club_member_status"))
        )
    )

    # 2. Clean Articles
    clean_articles = articles

    for col in [
        "product_type_name",
        "garment_group_name",
        "index_group_name",
        "colour_group_name",
        "department_name"
    ]:
        clean_articles = clean_articles.withColumn(
            f"{col}_normalized",
            F.lower(F.trim(F.col(col)))
        )

    clean_articles = clean_articles.withColumn(
        "is_unknown_garment",
        F.col("garment_group_name_normalized") == "unknown"
    )

    # 3. Clean Transactions
    clean_transactions = transactions.withColumn(
        "sales_channel_name",
        F.when(F.col("sales_channel_id") == 1, "Store")
         .when(F.col("sales_channel_id") == 2, "Online")
    )

    # 4. Save cleaned tables
    datasets = {
        "customers": (customers, clean_customers),
        "articles": (articles, clean_articles),
        "transactions": (transactions, clean_transactions)
    }

    for name, (raw_df, clean_df) in datasets.items():
        raw_count = raw_df.count()

        path = f"{OUTPUT}/{name}"

        clean_df.write.mode("errorifexists").parquet(path)

        saved_count = spark.read.parquet(path).count()

        # Ghi metadata của bảng
        metadata.add_table_metrics(
            table_name=name,
            source_path=f"{BASE}/{name}",
            target_path=path,
            input_rows=raw_count,
            output_rows=saved_count
        )

        # Ghi kết quả Data Quality
        metadata.add_quality_check(
            table_name=name,
            check_name="row_count_preserved",
            expected=raw_count,
            observed=saved_count,
            status="PASS" if raw_count == saved_count else "FAIL"
        )

        if raw_count != saved_count:
            raise ValueError(
                f"{name}: Bronze={raw_count}, Silver={saved_count}"
            )

        print(f"{name}: {raw_count} -> {saved_count}")

    print("CLEANING_COMPLETED")
    metadata.finish("SUCCESS")
except Exception as e:
    metadata.finish("FAILED", str(e))
    raise
finally:
    spark.stop()
