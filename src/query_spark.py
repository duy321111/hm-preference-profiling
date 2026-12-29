import sys

from data_paths import BRONZE
from spark_session import create_spark

BASE = sys.argv[1] if len(sys.argv) > 1 else BRONZE
spark = create_spark("hm-query-test")

try:
    # Đọc dữ liệu đã ingest, không đọc lại CSV.
    for table in ["articles", "customers", "transactions"]:
        df = spark.read.parquet(f"{BASE}/{table}")
        df.createOrReplaceTempView(table)

    print("\n=== 1. Số dòng từng bảng ===")
    spark.sql("""
        SELECT 'articles' AS table_name, COUNT(*) AS row_count
        FROM articles
        UNION ALL
        SELECT 'customers', COUNT(*) FROM customers
        UNION ALL
        SELECT 'transactions', COUNT(*) FROM transactions
    """).show()

    print("\n=== 2. Khoảng ngày giao dịch ===")
    spark.sql("""
        SELECT
            MIN(t_dat) AS first_date,
            MAX(t_dat) AS last_date,
            COUNT(*) AS transaction_count
        FROM transactions
    """).show()

    print("\n=== 3. Xem thử 5 dòng ===")
    spark.sql("""
        SELECT t_dat, customer_id, article_id, price, sales_channel_id
        FROM transactions
        LIMIT 5
    """).show(truncate=False)

    print("\n=== 4. Năm nhóm hàng bán nhiều nhất ===")
    spark.sql("""
        SELECT
            a.garment_group_name,
            COUNT(*) AS items_sold
        FROM transactions t
        JOIN articles a ON t.article_id = a.article_id
        GROUP BY a.garment_group_name
        ORDER BY items_sold DESC, a.garment_group_name
        LIMIT 5
    """).show(truncate=False)

finally:
    spark.stop()
