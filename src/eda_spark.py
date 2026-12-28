# -*- coding: utf-8 -*-
"""Read-only product and price EDA on H&M Parquet via PySpark."""

import json
import sys
from pyspark.sql import SparkSession


def main():
    BASE = (sys.argv[1] if len(sys.argv) > 1 else "/output/hm_v1").rstrip("/")
    spark = SparkSession.builder.appName("hm-eda-product-price").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try:
        for table in ("articles", "transactions"):
            spark.read.parquet(f"{BASE}/{table}").createOrReplaceTempView(table)

        results = {}

        def run_query(name, sql):
            spark.sparkContext.setJobGroup(name, name)
            rows = [row.asDict(recursive=True) for row in spark.sql(sql).collect()]
            results[name] = rows
            print(name, flush=True)
            print(json.dumps(rows, ensure_ascii=False, default=str, indent=2), flush=True)
            return rows

        print(f"Spark {spark.version} | master={spark.sparkContext.master} | source={BASE}", flush=True)

        summary = run_query("input_summary", """
            SELECT
                (SELECT COUNT(*) FROM articles) AS article_rows,
                (SELECT COUNT(DISTINCT article_id) FROM articles) AS unique_article_ids,
                COUNT(*) AS transaction_rows,
                MIN(t_dat) AS first_date,
                MAX(t_dat) AS last_date
            FROM transactions
        """)[0]

        assert summary["article_rows"] == summary["unique_article_ids"], "Mã sản phẩm trong danh mục bị trùng hoặc thiếu."
        assert summary["transaction_rows"] == 31_788_324, "Kiểm tra lại nguồn vì CP3 dùng toàn bộ dữ liệu."

        price_stats = run_query("price_summary", """
            SELECT COUNT(*) AS total_rows,
                   COUNT(price) AS non_null_prices,
                   MIN(price) AS min_price,
                   MAX(price) AS max_price,
                   COUNT(*) FILTER (WHERE price IS NULL) AS null_price_rows,
                   COUNT(*) FILTER (WHERE price <= 0) AS nonpositive_price_rows,
                   COUNT(*) FILTER (WHERE price > 0 AND price < 1) AS positive_below_one_rows
            FROM transactions
        """)[0]

        scale_check = run_query("price_scale_590", """
            WITH candidate AS (
                SELECT price,
                       price * 590 AS candidate_price,
                       CAST(ROUND(price * 590 * 100) AS BIGINT) AS candidate_cents
                FROM transactions
                WHERE price IS NOT NULL
            )
            SELECT COUNT(*) AS tested_rows,
                   COUNT(*) FILTER (
                       WHERE ABS(price - ROUND(price, 2)) <= 1e-8
                   ) AS original_cent_grid_rows,
                   COUNT(*) FILTER (
                       WHERE ABS(candidate_price - ROUND(candidate_price, 2)) <= 1e-8
                   ) AS scaled_cent_grid_rows,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE ABS(candidate_price - ROUND(candidate_price, 2)) <= 1e-8
                   ) / COUNT(*), 4) AS scaled_cent_grid_pct,
                   MAX(ABS(candidate_price - ROUND(candidate_price, 2))) AS max_rounding_error,
                   ROUND(MIN(candidate_price), 2) AS candidate_min,
                   ROUND(MAX(candidate_price), 2) AS candidate_max,
                   COUNT(*) FILTER (
                       WHERE MOD(candidate_cents, 100) = 99
                   ) AS ending_99_rows,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE MOD(candidate_cents, 100) = 99
                   ) / COUNT(*), 4) AS ending_99_pct
            FROM candidate
        """)[0]

        run_query("price_examples", """
            SELECT DISTINCT price AS source_price,
                   ROUND(price * 590, 2) AS candidate_price_590
            FROM transactions
            ORDER BY source_price DESC
            LIMIT 10
        """);

        assert price_stats["total_rows"] == summary["transaction_rows"]
        assert scale_check["tested_rows"] == price_stats["non_null_prices"]

        # Mỗi mã đã bán có một dòng, dùng lại khi đếm lượt mua của nhóm Unknown.
        spark.sql("""
            CREATE OR REPLACE TEMP VIEW article_price_stats AS
            SELECT article_id,
                   COUNT(*) AS transaction_rows,
                   COUNT(DISTINCT price) AS price_levels,
                   COUNT(DISTINCT CAST(ROUND(price * 590 * 100) AS BIGINT)) AS grid_price_levels,
                   MIN(price) AS min_price,
                   MAX(price) AS max_price
            FROM transactions
            GROUP BY article_id
        """)
        spark.catalog.cacheTable("article_price_stats")

        price_variation = run_query("article_price_variation", """
            SELECT COUNT(*) AS sold_articles,
                   COUNT(*) FILTER (WHERE price_levels >= 2) AS multiple_price_articles,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE price_levels >= 2
                   ) / COUNT(*), 4) AS multiple_price_articles_pct,
                   MAX(price_levels) AS max_price_levels,
                   COUNT(*) FILTER (WHERE grid_price_levels >= 2) AS multiple_price_articles_on_grid,
                   COUNT(*) FILTER (WHERE price_levels <> grid_price_levels) AS articles_with_different_level_counts
            FROM article_price_stats
        """)[0]

        relative_prices = run_query("below_90pct_of_observed_max", """
            WITH scaled AS (
                SELECT t.price < p.max_price * 0.9 AS raw_flag,
                       CAST(ROUND(t.price * 590 * 100) AS BIGINT) AS price_units,
                       CAST(ROUND(p.max_price * 590 * 100) AS BIGINT) AS max_units
                FROM transactions t
                JOIN article_price_stats p USING (article_id)
            ), checked AS (
                SELECT *, 10 * price_units < 9 * max_units AS integer_grid_flag
                FROM scaled
            )
            SELECT COUNT(*) AS total_transactions,
                   COUNT(*) FILTER (WHERE raw_flag) AS below_90pct_raw_rows,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE raw_flag
                   ) / COUNT(*), 4) AS below_90pct_raw_pct,
                   COUNT(*) FILTER (WHERE integer_grid_flag) AS below_90pct_grid_rows,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE integer_grid_flag
                   ) / COUNT(*), 4) AS below_90pct_grid_pct,
                   COUNT(*) FILTER (
                       WHERE NOT (raw_flag <=> integer_grid_flag)
                   ) AS threshold_boundary_difference_rows,
                   COUNT(*) FILTER (WHERE raw_flag AND NOT integer_grid_flag) AS raw_only_rows,
                   COUNT(*) FILTER (WHERE integer_grid_flag AND NOT raw_flag) AS grid_only_rows,
                   COUNT(*) FILTER (
                       WHERE NOT (raw_flag <=> integer_grid_flag)
                         AND price_units * 10 = max_units * 9
                   ) AS different_rows_exactly_on_90pct_boundary
            FROM checked
        """)[0]

        assert relative_prices["total_transactions"] == summary["transaction_rows"]
        assert (relative_prices["threshold_boundary_difference_rows"]
                == relative_prices["different_rows_exactly_on_90pct_boundary"])
        grid_comparison_supported = (
            scale_check["scaled_cent_grid_rows"] == scale_check["tested_rows"]
            and price_stats["null_price_rows"] == 0
        )
        assert grid_comparison_supported, "Cần kiểm tra lại thang giá trước khi so sánh bằng số nguyên."

        channel_variation = run_query("price_variation_within_channel", """
            WITH within_channel AS (
                SELECT sales_channel_id, article_id,
                       COUNT(DISTINCT price) AS price_levels
                FROM transactions
                GROUP BY sales_channel_id, article_id
            )
            SELECT sales_channel_id,
                   COUNT(*) AS sold_article_channel_pairs,
                   COUNT(*) FILTER (
                       WHERE price_levels >= 2
                   ) AS multiple_price_pairs,
                   ROUND(100.0 * COUNT(*) FILTER (
                       WHERE price_levels >= 2
                   ) / COUNT(*), 4) AS multiple_price_pairs_pct
            FROM within_channel
            GROUP BY sales_channel_id
            ORDER BY sales_channel_id
        """)

        run_query("multiple_price_examples", """
            SELECT p.article_id, a.prod_name, p.transaction_rows, p.price_levels,
                   p.min_price, p.max_price,
                   ROUND(p.min_price * 590, 2) AS candidate_min_590,
                   ROUND(p.max_price * 590, 2) AS candidate_max_590
            FROM article_price_stats p
            JOIN articles a USING (article_id)
            WHERE p.price_levels >= 2
            ORDER BY p.transaction_rows DESC, p.article_id
            LIMIT 5
        """);

        # Các lượt bị đếm thừa đều nằm đúng ngưỡng 10%.
        extra = relative_prices["below_90pct_raw_rows"] - relative_prices["below_90pct_grid_rows"]
        assert extra == relative_prices["different_rows_exactly_on_90pct_boundary"]

        # Bảng tạm có một dòng cho mỗi mã Unknown, kể cả mã chưa được mua.
        spark.sql("""
            CREATE OR REPLACE TEMP VIEW unknown_articles AS
            SELECT a.article_id, a.product_code, a.product_type_name,
                   COALESCE(p.transaction_rows, 0) AS items_sold
            FROM articles a
            LEFT JOIN article_price_stats p USING (article_id)
            WHERE a.garment_group_name = 'Unknown'
        """)

        unknown = run_query("unknown_summary", """
            SELECT COUNT(*) AS unknown_articles,
                   ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM articles), 2) AS catalog_pct,
                   COUNT(*) FILTER (WHERE items_sold > 0) AS sold_unknown_articles,
                   COUNT(DISTINCT product_type_name) AS product_types,
                   SUM(items_sold) AS unknown_items,
                   ROUND(100.0 * SUM(items_sold) / (SELECT COUNT(*) FROM transactions), 2) AS sales_pct
            FROM unknown_articles
        """)[0]

        run_query("unknown_top_types", """
            SELECT product_type_name, COUNT(*) AS article_count,
                   SUM(items_sold) AS items,
                   ROUND(100.0 * SUM(items_sold) / (SELECT SUM(items_sold) FROM unknown_articles), 2)
                       AS pct_within_unknown
            FROM unknown_articles
            GROUP BY product_type_name
            ORDER BY items DESC, product_type_name
            LIMIT 5
        """);

        # Chỉ gợi ý khi các biến thể cùng product_code có nhãn trùng nhau.
        spark.sql("""
            CREATE OR REPLACE TEMP VIEW unknown_review AS
            WITH known AS (
                SELECT product_code, product_type_name, garment_group_name
                FROM articles
                WHERE garment_group_name <> 'Unknown'
            ), by_type AS (
                SELECT product_type_name, COUNT(DISTINCT garment_group_name) AS group_count
                FROM known
                GROUP BY product_type_name
            ), by_code AS (
                SELECT product_code, MIN(garment_group_name) AS suggested_group,
                       COUNT(*) AS known_variants
                FROM known
                GROUP BY product_code
                HAVING COUNT(DISTINCT garment_group_name) = 1
            )
            SELECT u.*, t.group_count, c.suggested_group, c.known_variants
            FROM unknown_articles u
            LEFT JOIN by_type t USING (product_type_name)
            LEFT JOIN by_code c USING (product_code)
        """)

        review = run_query("unknown_inference", """
            SELECT COUNT(*) AS reviewed_articles,
                   COUNT(*) FILTER (WHERE group_count > 1) AS ambiguous_by_type,
                   COUNT(*) FILTER (WHERE group_count = 1) AS unique_by_type,
                   COUNT(*) FILTER (WHERE group_count IS NULL) AS no_known_type,
                   MAX(group_count) FILTER (WHERE product_type_name = 'Dress') AS groups_for_dress,
                   COUNT(suggested_group) AS suggested_articles,
                   SUM(items_sold) FILTER (WHERE suggested_group IS NOT NULL) AS suggested_items,
                   COUNT(*) FILTER (WHERE suggested_group IS NULL) AS remaining_articles,
                   SUM(items_sold) FILTER (WHERE suggested_group IS NULL) AS remaining_items
            FROM unknown_review
        """)[0]

        run_query("unknown_suggestion_examples", """
            SELECT article_id, product_code, product_type_name, known_variants, suggested_group
            FROM unknown_review
            WHERE suggested_group IS NOT NULL
            ORDER BY known_variants DESC, article_id
            LIMIT 4
        """);

        assert review["reviewed_articles"] == unknown["unknown_articles"]
        assert review["suggested_items"] + review["remaining_items"] == unknown["unknown_items"]
        print("EDA complete: all assertions passed.", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
