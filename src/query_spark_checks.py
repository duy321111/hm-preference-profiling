"""Read-only Spark checks for the six H&M data-quality / EDA questions.

Run with spark-submit against the standalone cluster. The input is the
Parquet dataset produced by ingest_spark.py, not DuckDB or the raw CSVs.
One transaction row is one recorded item; repeated article IDs are counted.
"""
import json
import sys
from functools import reduce

from pyspark.sql import SparkSession, functions as F

BASE = sys.argv[1] if len(sys.argv) > 1 else "/output/hm_v1"
# Optional question names, e.g. Q5, to re-run only selected checks.
ONLY = set(sys.argv[2:])
spark = SparkSession.builder.appName("hm-six-query-checks").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")


def emit(label, rows):
    print("RESULT_" + label + " " + json.dumps(rows, default=str, ensure_ascii=True), flush=True)


def query(label, sql):
    if ONLY and label.split("_")[0] not in ONLY:
        return []
    spark.sparkContext.setJobGroup(label, label)
    print("START_" + label, flush=True)
    rows = [row.asDict(recursive=True) for row in spark.sql(sql).collect()]
    emit(label, rows)
    return rows


try:
    for table in ("articles", "customers", "transactions"):
        spark.read.parquet(f"{BASE}/{table}").createOrReplaceTempView(table)
    emit("CONTEXT", {"spark_version": spark.version, "master": spark.sparkContext.master, "input": BASE})

    # 1. Counts, inclusive date coverage and exact missing dates.
    query("Q1_COUNTS", """
        SELECT 'articles' AS table_name, COUNT(*) AS row_count FROM articles
        UNION ALL SELECT 'customers', COUNT(*) FROM customers
        UNION ALL SELECT 'transactions', COUNT(*) FROM transactions
    """)
    query("Q1_DATES", """
        SELECT MIN(t_dat) AS first_date, MAX(t_dat) AS last_date,
               COUNT(DISTINCT t_dat) AS days_with_transactions,
               DATEDIFF(MAX(t_dat), MIN(t_dat)) + 1 AS calendar_days,
               DATEDIFF(MAX(t_dat), MIN(t_dat)) + 1
                   - COUNT(DISTINCT t_dat) AS missing_days
        FROM transactions
    """)
    query("Q1_MISSING_DAYS", """
        WITH bounds AS (
            SELECT MIN(t_dat) AS first_date, MAX(t_dat) AS last_date FROM transactions
        ), calendar AS (
            SELECT EXPLODE(SEQUENCE(first_date, last_date, INTERVAL 1 DAY)) AS day FROM bounds
        ), daily AS (SELECT DISTINCT t_dat FROM transactions)
        SELECT c.day AS missing_date
        FROM calendar c LEFT ANTI JOIN daily d ON c.day = d.t_dat
        ORDER BY missing_date
    """)

    # 2. EXISTS does not multiply transactions if a catalog key is duplicated.
    query("Q2_KEYS", """
        WITH checked AS (
            SELECT t.customer_id, t.article_id,
                   NOT EXISTS (
                       SELECT 1 FROM customers c WHERE c.customer_id = t.customer_id
                   ) AS missing_customer,
                   NOT EXISTS (
                       SELECT 1 FROM articles a WHERE a.article_id = t.article_id
                   ) AS missing_article
            FROM transactions t
        )
        SELECT COUNT(*) AS total_transactions,
               COUNT(*) FILTER (WHERE missing_customer) AS invalid_customer_rows,
               COUNT(*) FILTER (WHERE missing_article) AS invalid_article_rows,
               COUNT(*) FILTER (
                   WHERE missing_customer OR missing_article
               ) AS invalid_either_rows
        FROM checked
    """)

    if not ONLY or "Q3" in ONLY:
        # 3a. One aggregate scan per table, not one scan per column.
        # NULL, empty and whitespace-only strings are missing; NONE is a label.
        for table in ("articles", "customers", "transactions"):
            spark.sparkContext.setJobGroup("Q3_MISSING_" + table, "Missing cells: " + table)
            frame = spark.table(table)
            aggregates = [F.count(F.lit(1)).alias("total_rows")]
            for index, column in enumerate(frame.columns):
                cell = F.col(column)
                missing = cell.isNull() | cell.cast("string").rlike(r"^\s*$")
                aggregates.append(
                    F.sum(F.when(missing, 1).otherwise(0)).alias(f"missing_{index}")
                )
            counts = frame.agg(*aggregates).first().asDict()
            total = counts["total_rows"]
            rows = []
            for index, column in enumerate(frame.columns):
                missing_rows = counts[f"missing_{index}"] or 0
                rows.append({
                    "table_name": table, "column_name": column,
                    "total_rows": total, "missing_rows": missing_rows,
                    "missing_pct": round(100.0 * missing_rows / total, 4) if total else None,
                })
            emit("Q3_MISSING_" + table, sorted(rows, key=lambda row: (-row["missing_rows"], row["column_name"])))

        # 3b. Candidate spelling variants in labels/descriptions, NOT key IDs.
        labels = []
        for table in ("articles", "customers"):
            frame = spark.table(table)
            columns = (
                [column for column in frame.columns if column.endswith("_name") or column == "detail_desc"]
                if table == "articles" else ["club_member_status", "fashion_news_frequency"]
            )
            labels.append(
                frame.select(*columns)
                .unpivot([], columns, "column_name", "original_value")
                .withColumn("table_name", F.lit(table))
                .select("table_name", "column_name", "original_value")
            )
        label_rows = reduce(lambda left, right: left.unionByName(right), labels)
        variants = (
            label_rows
            .filter(F.col("original_value").isNotNull() & ~F.col("original_value").rlike(r"^\s*$"))
            .withColumn("normalized_value", F.lower(F.trim(F.regexp_replace("original_value", r"\s+", " "))))
            .groupBy("table_name", "column_name", "normalized_value")
            .agg(
                F.sort_array(F.collect_set("original_value")).alias("original_values"),
                F.countDistinct("original_value").alias("spelling_count"),
                F.count("*").alias("row_count"),
            )
            .filter(F.col("spelling_count") > 1)
            .cache()
        )
        emit("Q3_VARIANT_COLUMNS", [
            row.asDict(recursive=True) for row in variants.groupBy("table_name", "column_name")
            .agg(F.count("*").alias("variant_groups"))
            .orderBy("table_name", "column_name").collect()
        ])
        emit("Q3_CUSTOMER_VARIANTS", [
            row.asDict(recursive=True) for row in variants.filter("table_name = 'customers'")
            .orderBy("column_name", "normalized_value").collect()
        ])
        emit("Q3_ARTICLE_VARIANT_EXAMPLES", [
            row.asDict(recursive=True) for row in variants.filter("table_name = 'articles'")
            .orderBy("column_name", "normalized_value").limit(8).collect()
        ])
        variants.unpersist()

    # 4. Exact median; report both all registered and purchasing customers.
    query("Q4_ITEMS", """
        WITH purchases AS (
            SELECT customer_id, COUNT(*) AS items FROM transactions GROUP BY customer_id
        ), per_customer AS (
            SELECT c.customer_id, COALESCE(p.items, 0) AS items
            FROM customers c LEFT JOIN purchases p ON c.customer_id = p.customer_id
        ), populations AS (
            SELECT population, items FROM per_customer
            LATERAL VIEW EXPLODE(
                CASE WHEN items > 0
                     THEN ARRAY('all_customers', 'purchasing_customers')
                     ELSE ARRAY('all_customers') END
            ) p AS population
        )
        SELECT population, COUNT(*) AS customer_count,
               ROUND(AVG(items), 4) AS mean_items,
               PERCENTILE(items, 0.5) AS median_items,
               MAX(items) AS max_items
        FROM populations GROUP BY population ORDER BY population
    """)

    # 5. Monthly channels. Compare DAILY rates only between complete months.
    # A 30% threshold is an editable screening heuristic, not a causal claim.
    query("Q5_MONTHS", """
        WITH bounds AS (
            SELECT MIN(t_dat) AS first_date, MAX(t_dat) AS last_date FROM transactions
        ), monthly AS (
            SELECT CAST(DATE_TRUNC('month', t_dat) AS DATE) AS month,
                   SUM(CASE WHEN sales_channel_id = 1 THEN 1 ELSE 0 END) AS store_items,
                   SUM(CASE WHEN sales_channel_id = 2 THEN 1 ELSE 0 END) AS online_items,
                   SUM(CASE WHEN sales_channel_id IS NULL OR sales_channel_id NOT IN (1, 2)
                            THEN 1 ELSE 0 END) AS other_channel_items,
                   COUNT(*) AS total_items
            FROM transactions GROUP BY CAST(DATE_TRUNC('month', t_dat) AS DATE)
        ), coverage AS (
            SELECT m.*,
                   DATEDIFF(LEAST(LAST_DAY(month), last_date),
                            GREATEST(month, first_date)) + 1 AS covered_days,
                   month < first_date OR LAST_DAY(month) > last_date AS partial_month
            FROM monthly m CROSS JOIN bounds
        ), rates AS (
            SELECT *, store_items * 1.0 / covered_days AS store_per_day,
                      online_items * 1.0 / covered_days AS online_per_day
            FROM coverage
        ), changes AS (
            SELECT month,
                   LAG(month) OVER (ORDER BY month) AS previous_month,
                   LAG(store_per_day) OVER (ORDER BY month) AS previous_store_rate,
                   LAG(online_per_day) OVER (ORDER BY month) AS previous_online_rate,
                   ROUND(100.0 * (store_per_day /
                       NULLIF(LAG(store_per_day) OVER (ORDER BY month), 0) - 1), 2) AS store_change_pct,
                   ROUND(100.0 * (online_per_day /
                       NULLIF(LAG(online_per_day) OVER (ORDER BY month), 0) - 1), 2) AS online_change_pct
            FROM rates WHERE NOT partial_month
        )
        SELECT r.month, r.store_items, r.online_items, r.other_channel_items,
               r.total_items, r.covered_days, r.partial_month,
               ROUND(100.0 * r.online_items / NULLIF(r.total_items, 0), 2) AS online_pct,
               c.store_change_pct, c.online_change_pct,
               CASE WHEN r.partial_month THEN 'partial_month'
                    WHEN c.previous_month IS NULL THEN 'no_previous_full_month'
                    WHEN (c.previous_store_rate = 0 AND r.store_per_day > 0)
                      OR (c.previous_online_rate = 0 AND r.online_per_day > 0)
                        THEN 'channel_resumed_from_zero'
                    WHEN ABS(c.store_change_pct) > 30 OR ABS(c.online_change_pct) > 30
                        THEN 'review_channel_change'
                    ELSE 'no_threshold_flag' END AS screening_flag
        FROM rates r LEFT JOIN changes c ON r.month = c.month ORDER BY r.month
    """)

    # 6. Sold items, not the number of catalog articles.
    query("Q6_TOP_GROUPS", """
        SELECT a.garment_group_name, COUNT(*) AS items_sold
        FROM transactions t JOIN articles a ON t.article_id = a.article_id
        GROUP BY a.garment_group_name
        ORDER BY items_sold DESC, a.garment_group_name LIMIT 5
    """)
    print("SELECTED_QUERIES_COMPLETED" if ONLY else "ALL_SIX_QUERIES_COMPLETED", flush=True)
finally:
    spark.stop()
