"""Kiểm tra ba bảng Bronze trước khi làm sạch dữ liệu H&M."""

import sys

from data_paths import BRONZE
from spark_session import create_spark
from pipeline_metadata import PipelineMetadata

def validate(spark, base: str, metadata=None) -> None:
    """Báo cáo các chỉ số và dừng job nếu dữ liệu vi phạm quy tắc bắt buộc."""
    for table in ("articles", "customers", "transactions"):
        spark.read.parquet(f"{base}/{table}").createOrReplaceTempView(table)

    errors = []

    def report(table, metrics, *error_fields):
        print(
            table,
            " ".join(f"{key}={value}" for key, value in metrics.items()),
            flush=True
        )

        for field, value in metrics.items():

            if field == "total_rows":
                expected = "> 0"
                status = "PASS" if value > 0 else "FAIL"

            elif field in error_fields:
                expected = 0
                status = "PASS" if value == 0 else "FAIL"

            elif field == "missing_age":
                expected = "nullable"
                status = "WARN" if value > 0 else "PASS"

            else:
                expected = None
                status = "INFO"

            if metadata is not None:
                metadata.add_quality_check(
                    table_name=table,
                    check_name=field,
                    expected=expected,
                    observed=value,
                    status=status
                )

            if status == "FAIL":
                errors.append(f"{table}.{field}={value}")

    # Không tính ID trống vào số khóa khác nhau hoặc số bản ghi trùng.
    for table, key in (("articles", "article_id"), ("customers", "customer_id")):
        keys = spark.sql(fr"""
            WITH ids AS (
                SELECT CASE WHEN {key} RLIKE r'\S' THEN {key} END AS valid_id
                FROM {table}
            )
            SELECT COUNT(*) AS total_rows,
                   COUNT(DISTINCT valid_id) AS unique_ids,
                   COUNT(*) - COUNT(valid_id) AS missing_ids,
                   COUNT(valid_id) - COUNT(DISTINCT valid_id) AS duplicate_ids
            FROM ids
        """).first().asDict()
        report(table, keys, "missing_ids", "duplicate_ids")

    # Kiểm tra ngày, khóa, giá và kênh trong một lần quét bảng giao dịch.
    transactions = spark.sql(r"""
        SELECT COUNT(*) AS total_rows,
               COUNT_IF(t_dat IS NULL) AS missing_date,
               COUNT_IF(customer_id IS NULL OR customer_id RLIKE r'^\s*$') AS missing_customer_id,
               COUNT_IF(article_id IS NULL OR article_id RLIKE r'^\s*$') AS missing_article_id,
               MIN(price) AS min_price,
               MAX(price) AS max_price,
               COUNT_IF(price IS NULL) AS missing_price,
               COUNT_IF(price <= 0) AS nonpositive_price,
               COUNT_IF(ISNAN(price)) AS nan_price,
               COUNT_IF(ABS(price) = CAST('Infinity' AS DOUBLE)) AS infinite_price,
               COUNT_IF(sales_channel_id = 1) AS channel_1,
               COUNT_IF(sales_channel_id = 2) AS channel_2,
               COUNT_IF(sales_channel_id IS NULL OR sales_channel_id NOT IN (1, 2)) AS invalid_channel
        FROM transactions
    """).first().asDict()
    report(
        "transactions", transactions,
        "missing_date", "missing_customer_id", "missing_article_id",
        "missing_price", "nonpositive_price", "nan_price", "infinite_price", "invalid_channel",
    )

    # Silver lưu tuổi kiểu INT. Tránh âm thầm cắt phần thập phân khi ép kiểu.
    ages = spark.sql(r"""
        WITH typed AS (
            SELECT age IS NULL OR age RLIKE r'^\s*$' AS missing,
                   TRY_CAST(age AS DOUBLE) AS age_num
            FROM customers
        )
        SELECT MIN(age_num) AS min_age,
               MAX(age_num) AS max_age,
               COUNT_IF(missing) AS missing_age,
               COUNT_IF(NOT missing AND TRY_CAST(age_num AS INT) IS NULL) AS invalid_age_format,
               COUNT_IF(age_num <> TRY_CAST(age_num AS INT)) AS noninteger_age
        FROM typed
    """).first().asDict()
    report("customers", ages, "invalid_age_format", "noninteger_age")
    if ages["missing_age"]:
        print(f"WARNING customers.missing_age={ages['missing_age']} (age_missing ở Silver)", flush=True)

    if errors:
        raise ValueError("VALIDATION_FAILED: " + ", ".join(errors))
    print("VALIDATION_COMPLETED", flush=True)


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else BRONZE

    metadata_dir = (
        sys.argv[2] if len(sys.argv) > 2
        else "/output/metadata"
    )

    metadata = PipelineMetadata(
        pipeline_name="hm-validate-input",
        metadata_dir=metadata_dir
    )

    spark = None

    try:
        spark = create_spark("hm-validate-input")

        validate(spark, base, metadata)

        metadata.finish("SUCCESS")

    except Exception as e:
        metadata.finish("FAILED", str(e))
        raise

    finally:
        if spark is not None:
            spark.stop()
if __name__ == "__main__":
    main()