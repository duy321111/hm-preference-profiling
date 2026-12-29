import sys

from pyspark.sql import functions as F

from data_paths import BRONZE, RAW
from pipeline_metadata import PipelineMetadata
from spark_session import create_spark


spark = create_spark("hm-ingest-csv")

OUTPUT = sys.argv[1] if len(sys.argv) > 1 else BRONZE
METADATA_DIR = sys.argv[2] if len(sys.argv) > 2 else "/output/metadata"
INPUT = sys.argv[3].rstrip("/") if len(sys.argv) > 3 else RAW

metadata = PipelineMetadata(
    pipeline_name="hm-ingest-csv",
    metadata_dir=METADATA_DIR
)

source_paths = {
    "articles": f"{INPUT}/articles.csv",
    "customers": f"{INPUT}/customers.csv",
    "transactions": f"{INPUT}/transactions_train.csv",
}


def read_raw_csv(path, multiline=False):
    """Giữ các cột là STRING để không làm mất số 0 đầu mã."""
    return (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .option("escape", '"')
        .option("multiLine", multiline)
        .option("mode", "FAILFAST")
        .csv(path)
    )


try:
    # Hai bảng danh mục: giữ nguyên giá trị dạng chuỗi ở bước ingest.
    # articles có cột mô tả, nên hỗ trợ nội dung được quote nhiều dòng.
    articles = read_raw_csv(source_paths["articles"], multiline=True)
    customers = read_raw_csv(source_paths["customers"])

    # Bảng giao dịch: khai báo schema rõ ràng.
    transaction_schema = """
        t_dat DATE,
        customer_id STRING,
        article_id STRING,
        price DOUBLE,
        sales_channel_id INT
    """

    transactions = (
        spark.read
        .schema(transaction_schema)
        .option("header", True)
        .option("enforceSchema", False)
        .option("dateFormat", "yyyy-MM-dd")
        .option("mode", "FAILFAST")
        .csv(source_paths["transactions"])
        .withColumn("year", F.year("t_dat"))
        .withColumn("month", F.month("t_dat"))
    )

    datasets = {
        "articles": articles,
        "customers": customers,
        "transactions": transactions,
    }

    for name, df in datasets.items():
        path = f"{OUTPUT}/{name}"
        print(f"\nĐang ghi {name} → {path}")
        df.printSchema()

        writer = df.write.mode("errorifexists")

        if name == "transactions":
            writer = writer.partitionBy("year", "month")

        writer.parquet(path)
        input_rows = df.count()
        output_rows = spark.read.parquet(path).count()

        metadata.add_table_metrics(
            table_name=name,
            source_path=source_paths[name],
            target_path=path,
            input_rows=input_rows,
            output_rows=output_rows
        )

        metadata.add_quality_check(
            table_name=name,
            check_name="row_count_preserved",
            expected=input_rows,
            observed=output_rows,
            status="PASS" if input_rows == output_rows else "FAIL"
        )

        if input_rows != output_rows:
            raise ValueError(f"Row count mismatch: {name}")
        print(f"Đã ghi xong {name}")

    # Đọc lại dữ liệu đã lưu để kiểm tra và đăng ký bảng tạm.
    for name in datasets:
        saved = spark.read.parquet(f"{OUTPUT}/{name}")
        saved.createOrReplaceTempView(name)

    spark.sql("""
        SELECT 'articles' AS table_name, COUNT(*) AS row_count
        FROM articles
        UNION ALL
        SELECT 'customers', COUNT(*) FROM customers
        UNION ALL
        SELECT 'transactions', COUNT(*) FROM transactions
    """).show()

    spark.sql("""
        SELECT
            MIN(t_dat) AS first_date,
            MAX(t_dat) AS last_date,
            COUNT(*) AS transaction_count,
            SUM(CASE WHEN t_dat IS NULL THEN 1 ELSE 0 END)
                AS missing_date_rows
        FROM transactions
    """).show()

    print(f"Ingest hoàn tất: {OUTPUT}")
    metadata.finish("SUCCESS")

except Exception as e:
    metadata.finish("FAILED", str(e))
    raise

finally:
    spark.stop()
