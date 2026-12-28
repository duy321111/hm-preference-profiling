import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("hm-ingest-csv")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

INPUT = "/workspace/data"
OUTPUT = sys.argv[1] if len(sys.argv) > 1 else "/output/hm_v1"


def read_raw_csv(filename, multiline=False):
    """Giữ các cột là STRING để không làm mất số 0 đầu mã."""
    return (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .option("escape", '"')
        .option("multiLine", multiline)
        .option("mode", "FAILFAST")
        .csv(f"{INPUT}/{filename}")
    )


try:
    print("Master:", spark.sparkContext.master)

    # Hai bảng danh mục: giữ nguyên giá trị dạng chuỗi ở bước ingest.
    # articles có cột mô tả, nên hỗ trợ nội dung được quote nhiều dòng.
    articles = read_raw_csv("articles.csv", multiline=True)
    customers = read_raw_csv("customers.csv")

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
        .csv(f"{INPUT}/transactions_train.csv")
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

finally:
    spark.stop()